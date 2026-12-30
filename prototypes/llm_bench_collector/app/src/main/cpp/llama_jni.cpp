// Puente JNI mínimo hacia llama.cpp para modelos GGUF (Ternary Bonsai 2 2B).
// Idéntico en el prototipo y en LLMBenchCollector: la clase Kotlin destino llega en EDGE_LLAMA_JNI_CLASS.
//
// Garantías que motivan su diseño (la app no debe cerrarse por la inferencia):
//  - Nunca se decodifica más allá de n_ctx: si entrada + salida máxima no caben, se devuelve
//    STATUS_CONTEXT_FULL sin tocar el modelo.
//  - La cancelación es cooperativa (bandera atómica revisada en cada token y en abort_callback durante el
//    prefill): nativeSend siempre retorna antes de que Kotlin libere la sesión.
//  - El texto sale como bytes UTF-8 completos (nunca a mitad de un carácter) y cada referencia local se libera.
//
// Eficiencia (banco v5):
//  - Caché del prompt de sistema: la primera conversación procesa el bloque de sistema y guarda el estado de la
//    secuencia (KV de las capas de atención y estado recurrente de las capas lineales); las siguientes lo restauran
//    en lugar de volver a procesarlo, así el prefill solo procesa el turno.
//  - Caché por ejercicio (v7): además se guarda el estado tras sistema + enunciado de los últimos ejercicios; en un
//    reintento u otra opción del mismo ejercicio solo se procesa el desarrollo del estudiante.
//  - Salida restringida por una gramática GBNF: se muestrea sin gramática y solo si el token no es válido se vuelve
//    a muestrear con la gramática sobre todo el vocabulario (mismo esquema que common/sampling de llama.cpp).
//  - Pools de hilos propios (nativeConfigure): sin ellos ggml crea y destruye los hilos en CADA llama_decode, es decir
//    en cada token. Prefill y generación tienen su propio pool, con su número de hilos, sus núcleos permitidos
//    (máscara de afinidad) y su nivel de espera activa entre cálculos (poll). Los elige la calibración de la app.
//  - Avance rápido de texto forzado (nativeSetFastForward, desactivado por defecto; PLAN-banco-v9-verificador.md F4):
//    cuando la gramática solo admite un texto (las claves y la puntuación del JSON), se tokeniza y se procesa en el
//    mismo llama_decode que el token muestreado, en lugar de una pasada por token. Puede cambiar la salida: el texto
//    forzado se tokeniza de forma canónica y no como lo habría partido el modelo. Usa la API interna de gramáticas de
//    llama.cpp (llama-grammar.h) con una copia que sigue los mismos tokens que el muestreador.
#include <jni.h>
#include <android/log.h>
#include <sched.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <mutex>
#include <string>
#include <vector>

#include "ggml-cpu.h"
#include "llama.h"
#include "llama-grammar.h"  // interna: estado de la gramática para el avance rápido

#define EDGE_TAG "edge_llama"

namespace {

enum Status : jlong {
    STATUS_END_OF_TURN = 0,      // el modelo cerró su turno (token EOG)
    STATUS_MAX_TOKENS = 1,       // se alcanzó el máximo de tokens de salida
    STATUS_CANCELLED = 2,        // nativeCancel (presupuesto de tiempo, cierre de la app)
    STATUS_STOPPED = 3,          // el callback de Kotlin pidió detener (p. ej. tope de palabras)
    STATUS_CONTEXT_FULL = -1,    // la entrada más la salida máxima no caben en n_ctx
    STATUS_DECODE_ERROR = -2,
    STATUS_TOKENIZE_ERROR = -3,
    STATUS_GRAMMAR_ERROR = -4,   // la gramática GBNF no se pudo interpretar
};

/** Estado de la secuencia 0 justo después de procesar un prefijo: texto, tokens y estado serializado. */
struct PrefixState {
    std::string key;
    int32_t n_tokens = 0;
    std::vector<uint8_t> state;
};

// Ejercicios guardados: los reintentos y las otras opciones del mismo ejercicio salen de la caché. Cada estado
// incluye el estado recurrente de las capas lineales de Bonsai (varios MB), por eso son pocos.
constexpr size_t MAX_EXERCISE_CACHE = 2;
// Bloques de sistema guardados: uno por instrucción. En T1-H se alternan la del comentario y la del respaldo T1; con un
// solo espacio cada cambio obligaba a releer la otra (FINDINGS-latencia-calidad-slm.md).
constexpr size_t MAX_SYSTEM_CACHE = 2;

struct Session {
    llama_model * model = nullptr;
    llama_context * ctx = nullptr;
    const llama_vocab * vocab = nullptr;
    llama_sampler * sampler = nullptr;
    int32_t n_vocab = 0;
    int32_t n_ctx = 0;
    int32_t n_batch = 0;
    int32_t n_past = 0;
    std::atomic<bool> cancel{false};
    // Conversación nueva pendiente: el próximo nativeSend vacía el contexto y coloca el bloque de sistema.
    bool fresh = true;
    std::string pending_system;
    // Caché del bloque de sistema y de los últimos ejercicios (sistema + enunciado, ver native_send).
    std::vector<PrefixState> system_cache;    // el más reciente primero, a lo sumo MAX_SYSTEM_CACHE
    std::vector<PrefixState> exercise_cache;  // el más reciente primero, a lo sumo MAX_EXERCISE_CACHE
    std::vector<llama_token_data> candidates;
    // Pools de hilos (nativeConfigure). Sin configurar, ggml usa un pool desechable por cada llama_decode.
    ggml_threadpool * pool = nullptr;        // generación: un token por llama_decode
    ggml_threadpool * pool_batch = nullptr;  // prefill: lotes de hasta n_batch tokens (puede ser el mismo pool)
    uint64_t mask = 0;                       // núcleos de la generación (bit i = CPU i); 0 = los que decida el SO
    uint64_t mask_batch = 0;                 // núcleos del prefill
    bool fast_forward = false;               // nativeSetFastForward: procesar en lote el texto que fija la gramática
};

std::mutex g_error_mutex;
std::string g_last_error;
// Errores que llama.cpp reporta durante la carga: explican el fallo (p. ej. un GGUF de otro formato).
std::string g_load_log;
bool g_capture_load_log = false;

void set_error(const std::string & message) {
    std::lock_guard<std::mutex> lock(g_error_mutex);
    g_last_error = message;
    __android_log_print(ANDROID_LOG_ERROR, EDGE_TAG, "%s", message.c_str());
}

void log_callback(ggml_log_level level, const char * text, void *) {
    if (level == GGML_LOG_LEVEL_ERROR) {
        __android_log_write(ANDROID_LOG_ERROR, EDGE_TAG, text);
        std::lock_guard<std::mutex> lock(g_error_mutex);
        if (g_capture_load_log) g_load_log += text;
    } else if (level == GGML_LOG_LEVEL_WARN) {
        __android_log_write(ANDROID_LOG_WARN, EDGE_TAG, text);
    }
}

void capture_load_log(bool on) {
    std::lock_guard<std::mutex> lock(g_error_mutex);
    if (on) g_load_log.clear();
    g_capture_load_log = on;
}

/** Errores capturados durante la carga, sin prefijos de función y limitados a ~600 caracteres. */
std::string load_log_summary() {
    std::lock_guard<std::mutex> lock(g_error_mutex);
    std::string out;
    size_t start = 0;
    while (start < g_load_log.size()) {
        size_t end = g_load_log.find('\n', start);
        if (end == std::string::npos) end = g_load_log.size();
        std::string line = g_load_log.substr(start, end - start);
        const size_t colon = line.find(": ");
        if (colon != std::string::npos && colon < 40) line = line.substr(colon + 2);
        if (!line.empty()) out += (out.empty() ? "" : "\n") + line;
        start = end + 1;
    }
    return out.size() > 600 ? out.substr(0, 600) + "…" : out;
}

bool abort_callback(void * data) {
    return static_cast<Session *>(data)->cancel.load();
}

int64_t now_us() {
    return std::chrono::duration_cast<std::chrono::microseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}

/** Longitud del prefijo de s que termina en un carácter UTF-8 completo. */
size_t complete_utf8_prefix(const std::string & s) {
    const size_t n = s.size();
    for (size_t back = 1; back <= 4 && back <= n; ++back) {
        const auto c = static_cast<unsigned char>(s[n - back]);
        if ((c & 0xC0) == 0x80) continue;  // byte de continuación: seguir retrocediendo
        const size_t need = (c & 0x80) == 0 ? 1 : (c & 0xE0) == 0xC0 ? 2 : (c & 0xF0) == 0xE0 ? 3 : (c & 0xF8) == 0xF0 ? 4 : 1;
        return back >= need ? n : n - back;
    }
    return n;  // secuencia inválida: se entrega tal cual y Java la reemplaza
}

std::vector<llama_token> tokenize(const Session * s, const std::string & text) {
    const int32_t n = -llama_tokenize(s->vocab, text.data(), (int32_t) text.size(), nullptr, 0, false, true);
    if (n <= 0) return {};
    std::vector<llama_token> tokens(n);
    if (llama_tokenize(s->vocab, text.data(), (int32_t) text.size(), tokens.data(), n, false, true) != n) return {};
    return tokens;
}

std::string token_piece(const Session * s, llama_token token) {
    char buf[256];
    const int32_t n = llama_token_to_piece(s->vocab, token, buf, sizeof(buf), 0, false);
    if (n >= 0) return {buf, static_cast<size_t>(n)};
    std::string big(static_cast<size_t>(-n), '\0');
    const int32_t m = llama_token_to_piece(s->vocab, token, big.data(), (int32_t) big.size(), 0, false);
    big.resize(std::max(0, m));
    return big;
}

/** Decodifica tokens en lotes de n_batch. Devuelve el código de llama_decode (0 = bien, 2 = cancelado). */
int32_t decode_all(Session * s, const std::vector<llama_token> & tokens) {
    for (size_t i = 0; i < tokens.size(); i += static_cast<size_t>(s->n_batch)) {
        const auto n = static_cast<int32_t>(std::min(tokens.size() - i, static_cast<size_t>(s->n_batch)));
        const int32_t rc = llama_decode(s->ctx, llama_batch_get_one(const_cast<llama_token *>(tokens.data()) + i, n));
        if (rc != 0) return rc;
        s->n_past += n;
    }
    return 0;
}

/** Restaura [p] en la secuencia 0 (contexto vacío). Si falla deja el contexto vacío y devuelve false. */
bool restore_prefix(Session * s, const PrefixState & p) {
    if (p.state.empty()) return false;
    if (llama_state_seq_set_data(s->ctx, p.state.data(), p.state.size(), 0) > 0) {
        s->n_past = p.n_tokens;
        return true;
    }
    llama_memory_clear(llama_get_memory(s->ctx), true);
    s->n_past = 0;
    return false;
}

/** Guarda en [p] el estado actual de la secuencia 0 como el prefijo [key]. Devuelve false si no se pudo. */
bool save_prefix(Session * s, PrefixState & p, const std::string & key) {
    p.key = key;
    p.n_tokens = s->n_past;
    p.state.resize(llama_state_seq_get_size(s->ctx, 0));
    const size_t written = llama_state_seq_get_data(s->ctx, p.state.data(), p.state.size(), 0);
    p.state.resize(written);  // vacío = sin caché: la próxima conversación lo recalcula
    return written > 0;
}

/** Muestrea el siguiente token respetando la gramática (si la hay) y lo acepta en ambos muestreadores. */
llama_token sample(Session * s, llama_sampler * grammar) {
    const float * logits = llama_get_logits_ith(s->ctx, -1);
    auto fill = [&]() {
        s->candidates.resize(static_cast<size_t>(s->n_vocab));
        for (llama_token t = 0; t < s->n_vocab; ++t) s->candidates[t] = {t, logits[t], 0.0f};
        return llama_token_data_array{s->candidates.data(), s->candidates.size(), -1, false};
    };
    llama_token_data_array cur = fill();
    llama_sampler_apply(s->sampler, &cur);
    llama_token token = cur.data[cur.selected].id;
    if (grammar) {
        llama_token_data single = {token, 1.0f, 0.0f};
        llama_token_data_array check = {&single, 1, -1, false};
        llama_sampler_apply(grammar, &check);
        if (std::isinf(single.logit)) {  // no válido según la gramática: se vuelve a muestrear con ella
            cur = fill();
            llama_sampler_apply(grammar, &cur);
            llama_sampler_apply(s->sampler, &cur);
            token = cur.data[cur.selected].id;
        }
        llama_sampler_accept(grammar, token);
    }
    llama_sampler_accept(s->sampler, token);
    return token;
}

/**
 * Afinidad del hilo que llama a nativeSend: ggml lo usa como hilo 0 del cálculo, así que también debe quedar en los
 * núcleos elegidos. Al salir restaura la afinidad original (es un hilo del pool de Kotlin que luego hace otras cosas).
 */
struct CallerAffinity {
    cpu_set_t saved{};
    bool ok = sched_getaffinity(0, sizeof(saved), &saved) == 0;

    /** Restringe el hilo a [bits]; 0 = vuelve a la afinidad original. */
    void apply(uint64_t bits) {
        if (bits == 0) {
            if (ok) sched_setaffinity(0, sizeof(saved), &saved);
            return;
        }
        cpu_set_t set;
        CPU_ZERO(&set);
        for (int i = 0; i < 64; ++i) {
            if ((bits >> i) & 1u) CPU_SET(i, &set);
        }
        sched_setaffinity(0, sizeof(set), &set);
    }

    ~CallerAffinity() { apply(0); }
};

ggml_threadpool * new_pool(int32_t n_threads, uint64_t bits, int32_t poll) {
    ggml_threadpool_params p = ggml_threadpool_params_default(n_threads);
    for (int i = 0; i < 64; ++i) p.cpumask[i] = ((bits >> i) & 1u) != 0;
    p.poll = static_cast<uint32_t>(std::clamp(poll, 0, 100));
    // En pausa: así no fija la afinidad del hilo que lo crea; la del hilo de cálculo la pone CallerAffinity.
    p.paused = true;
    return ggml_threadpool_new(&p);
}

void free_pools(Session * s) {
    if (s->ctx) llama_detach_threadpool(s->ctx);
    if (s->pool_batch && s->pool_batch != s->pool) ggml_threadpool_free(s->pool_batch);
    if (s->pool) ggml_threadpool_free(s->pool);
    s->pool = nullptr;
    s->pool_batch = nullptr;
    s->mask = 0;
    s->mask_batch = 0;
}

jlongArray result(JNIEnv * env, jlong status, jlong n_prompt, jlong n_gen, jlong prefill_us, jlong decode_us,
                  jlong cached_tokens, jlong forced_tokens = 0) {
    const jlong values[7] = {status, n_prompt, n_gen, prefill_us, decode_us, cached_tokens, forced_tokens};
    jlongArray out = env->NewLongArray(7);
    env->SetLongArrayRegion(out, 0, 7, values);
    return out;
}

void append_utf8(std::string & out, uint32_t cp) {
    if (cp < 0x80) {
        out += static_cast<char>(cp);
    } else if (cp < 0x800) {
        out += static_cast<char>(0xC0 | (cp >> 6));
        out += static_cast<char>(0x80 | (cp & 0x3F));
    } else if (cp < 0x10000) {
        out += static_cast<char>(0xE0 | (cp >> 12));
        out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
        out += static_cast<char>(0x80 | (cp & 0x3F));
    } else {
        out += static_cast<char>(0xF0 | (cp >> 18));
        out += static_cast<char>(0x80 | ((cp >> 12) & 0x3F));
        out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
        out += static_cast<char>(0x80 | (cp & 0x3F));
    }
}

/**
 * Texto que la gramática fija desde su estado actual: todas las pilas esperan el mismo carácter literal (sin rangos
 * ni alternativas) y ninguna puede terminar ahí. Se avanza sobre una copia, hasta [max_bytes].
 */
std::string forced_text(const llama_grammar & g, size_t max_bytes = 64) {
    if (g.partial_utf8.n_remain > 0) return {};  // el último token dejó un carácter a medias
    llama_grammar * probe = llama_grammar_clone_impl(g);
    std::string out;
    while (out.size() < max_bytes && !probe->stacks.empty()) {
        uint32_t chr = 0;
        bool forced = true;
        for (const auto & stack : probe->stacks) {
            if (stack.empty()) { forced = false; break; }  // la gramática puede terminar aquí
            const llama_grammar_element * e = stack.back();
            if (e->type != LLAMA_GRETYPE_CHAR || e[1].type == LLAMA_GRETYPE_CHAR_ALT ||
                e[1].type == LLAMA_GRETYPE_CHAR_RNG_UPPER || (chr != 0 && chr != e->value)) {
                forced = false;
                break;
            }
            chr = e->value;
        }
        if (!forced || chr == 0) break;
        llama_grammar_accept(probe, chr);
        append_utf8(out, chr);
    }
    llama_grammar_free_impl(probe);
    return out;
}

/** La gramática ya no admite más texto: todas las pilas terminaron. */
bool grammar_finished(const llama_grammar & g) {
    return !g.stacks.empty() && std::all_of(g.stacks.begin(), g.stacks.end(), [](const auto & st) { return st.empty(); });
}

std::string bytes_to_string(JNIEnv * env, jbyteArray bytes) {
    if (!bytes) return {};
    const jsize len = env->GetArrayLength(bytes);
    std::string text(static_cast<size_t>(len), '\0');
    env->GetByteArrayRegion(bytes, 0, len, reinterpret_cast<jbyte *>(text.data()));
    return text;
}

// ------------------------------------------------------------------------------------------------ JNI

jlong native_load(JNIEnv * env, jclass, jstring jpath, jint n_ctx, jint n_threads) {
    static std::once_flag backend_once;
    std::call_once(backend_once, [] {
        llama_log_set(log_callback, nullptr);
        llama_backend_init();
    });

    const char * path = env->GetStringUTFChars(jpath, nullptr);
    llama_model_params mparams = llama_model_default_params();
    mparams.n_gpu_layers = 0;  // CPU: el fork no trae kernels GPU de Android para estos tipos
    capture_load_log(true);
    llama_model * model = llama_model_load_from_file(path, mparams);
    capture_load_log(false);
    env->ReleaseStringUTFChars(jpath, path);
    if (!model) {
        const std::string detail = load_log_summary();
        set_error("llama.cpp no pudo cargar el GGUF" + (detail.empty() ? std::string(" (¿archivo incompleto o tipo no soportado?)") : ":\n" + detail));
        return 0;
    }

    auto * s = new Session();
    s->model = model;
    s->vocab = llama_model_get_vocab(model);
    s->n_vocab = llama_vocab_n_tokens(s->vocab);
    s->n_ctx = n_ctx;
    s->n_batch = std::min<int32_t>(512, n_ctx);

    llama_context_params cparams = llama_context_default_params();
    cparams.n_ctx = static_cast<uint32_t>(n_ctx);
    cparams.n_batch = static_cast<uint32_t>(s->n_batch);
    cparams.n_ubatch = static_cast<uint32_t>(s->n_batch);
    cparams.n_seq_max = 1;
    cparams.n_threads = n_threads;
    cparams.n_threads_batch = n_threads;
    cparams.no_perf = true;
    cparams.abort_callback = abort_callback;
    cparams.abort_callback_data = s;
    s->ctx = llama_init_from_model(model, cparams);
    if (!s->ctx) {
        set_error("llama_init_from_model falló (memoria insuficiente para el contexto)");
        llama_model_free(model);
        delete s;
        return 0;
    }
    return reinterpret_cast<jlong>(s);
}

/**
 * Reparte la inferencia en la CPU: [n_threads] hilos en los núcleos [mask] para la generación y [n_threads_batch] en
 * [mask_batch] para el prefill (bit i = CPU i; 0 = sin restricción), con espera activa [poll] (0–100) entre cálculos.
 * Se puede llamar entre conversaciones (no toca el contexto ni la caché del prompt de sistema). Devuelve 0 si aplicó.
 */
jint native_configure(JNIEnv *, jclass, jlong handle, jint n_threads, jint n_threads_batch, jlong mask, jlong mask_batch,
                      jint poll) {
    auto * s = reinterpret_cast<Session *>(handle);
    if (n_threads < 1 || n_threads_batch < 1) {
        set_error("nativeConfigure: el número de hilos debe ser al menos 1");
        return -1;
    }
    free_pools(s);
    s->pool = new_pool(n_threads, static_cast<uint64_t>(mask), poll);
    const bool same = n_threads_batch == n_threads && mask_batch == mask;
    s->pool_batch = same ? s->pool : new_pool(n_threads_batch, static_cast<uint64_t>(mask_batch), poll);
    if (!s->pool || !s->pool_batch) {
        free_pools(s);
        set_error("nativeConfigure: no se pudieron crear los hilos");
        return -1;
    }
    llama_attach_threadpool(s->ctx, s->pool, s->pool_batch);
    llama_set_n_threads(s->ctx, n_threads, n_threads_batch);
    s->mask = static_cast<uint64_t>(mask);
    s->mask_batch = static_cast<uint64_t>(mask_batch);
    return 0;
}

/** Nueva conversación: arma el muestreo y deja pendiente el bloque de sistema (se coloca en el próximo envío). */
jint native_reset(JNIEnv * env, jclass, jlong handle, jbyteArray jsystem, jfloat temperature, jint top_k, jfloat top_p,
                  jfloat min_p, jfloat presence_penalty, jint seed) {
    auto * s = reinterpret_cast<Session *>(handle);
    if (s->sampler) llama_sampler_free(s->sampler);
    s->sampler = llama_sampler_chain_init(llama_sampler_chain_default_params());
    if (presence_penalty > 0.0f) {
        llama_sampler_chain_add(s->sampler, llama_sampler_init_penalties(s->n_vocab, 64, 1.0f, 0.0f, presence_penalty));
    }
    if (temperature <= 0.0f) {
        llama_sampler_chain_add(s->sampler, llama_sampler_init_greedy());
    } else {
        if (top_k > 0) llama_sampler_chain_add(s->sampler, llama_sampler_init_top_k(top_k));
        if (top_p < 1.0f) llama_sampler_chain_add(s->sampler, llama_sampler_init_top_p(top_p, 1));
        if (min_p > 0.0f) llama_sampler_chain_add(s->sampler, llama_sampler_init_min_p(min_p, 1));
        llama_sampler_chain_add(s->sampler, llama_sampler_init_temp(temperature));
        llama_sampler_chain_add(s->sampler, llama_sampler_init_dist(static_cast<uint32_t>(seed)));
    }
    s->pending_system = bytes_to_string(env, jsystem);
    s->fresh = true;
    s->cancel = false;
    return 0;
}

/**
 * Agrega [jtext] (ya con la plantilla de chat) al contexto y genera hasta [max_tokens], restringido por [jgrammar]
 * (GBNF; vacío = sin restricción). En el primer envío de una conversación coloca antes el bloque de sistema, desde
 * la caché si es el mismo texto. Los primeros [exercise_bytes] bytes de [jtext] son el enunciado del ejercicio (hasta
 * "Desarrollo del estudiante:"; 0 = sin caché por ejercicio): si el mismo sistema + enunciado se procesó hace poco, se
 * restaura y solo se procesa el desarrollo del estudiante. El enunciado se tokeniza siempre aparte, así los tokens
 * son los mismos con o sin caché. Devuelve [estado, tokens de entrada procesados, tokens generados, prefill µs,
 * decode µs, tokens restaurados de la caché (sistema o sistema + enunciado)].
 */
jlongArray native_send(JNIEnv * env, jclass, jlong handle, jbyteArray jtext, jint exercise_bytes, jint max_tokens,
                       jbyteArray jgrammar, jobject callback) {
    auto * s = reinterpret_cast<Session *>(handle);
    s->cancel = false;
    const std::string text = bytes_to_string(env, jtext);
    const std::string grammar_text = bytes_to_string(env, jgrammar);
    const size_t split = s->fresh ? std::min(static_cast<size_t>(std::max<jint>(exercise_bytes, 0)), text.size()) : 0;
    const std::string exercise = text.substr(0, split);

    const std::vector<llama_token> prompt = tokenize(s, text.substr(split));
    if (prompt.empty()) return result(env, STATUS_TOKENIZE_ERROR, 0, 0, 0, 0, 0);

    llama_sampler * grammar = nullptr;
    if (!grammar_text.empty()) {
        grammar = llama_sampler_init_grammar(s->vocab, grammar_text.c_str(), "root");
        if (!grammar) return result(env, STATUS_GRAMMAR_ERROR, 0, 0, 0, 0, 0);
    }
    struct GrammarGuard { llama_sampler * g; ~GrammarGuard() { if (g) llama_sampler_free(g); } } guard{grammar};
    // Copia de la gramática que acepta los mismos tokens que el muestreador: de ella sale el texto forzado.
    llama_grammar * mirror = (grammar && s->fast_forward)
        ? llama_grammar_init_impl(s->vocab, grammar_text.c_str(), "root", false, nullptr, 0, nullptr, 0)
        : nullptr;
    struct MirrorGuard { llama_grammar * g; ~MirrorGuard() { if (g) llama_grammar_free_impl(g); } } mirror_guard{mirror};

    CallerAffinity affinity;
    affinity.apply(s->mask_batch);

    const int64_t t0 = now_us();
    jlong n_prompt = static_cast<jlong>(prompt.size());
    jlong cached_tokens = 0;

    if (s->fresh) {
        llama_memory_clear(llama_get_memory(s->ctx), true);
        s->n_past = 0;
        const std::string exercise_key = exercise.empty() ? std::string() : s->pending_system + exercise;
        bool have_exercise = false;
        if (!exercise.empty()) {
            auto it = std::find_if(s->exercise_cache.begin(), s->exercise_cache.end(),
                                   [&](const PrefixState & p) { return p.key == exercise_key; });
            if (it != s->exercise_cache.end() && restore_prefix(s, *it)) {
                have_exercise = true;
                cached_tokens = s->n_past;
                std::rotate(s->exercise_cache.begin(), it, it + 1);  // pasa a ser el más reciente
            }
        }
        if (!have_exercise && !s->pending_system.empty()) {
            auto sys = std::find_if(s->system_cache.begin(), s->system_cache.end(),
                                    [&](const PrefixState & p) { return p.key == s->pending_system; });
            if (sys != s->system_cache.end() && restore_prefix(s, *sys)) {
                cached_tokens = s->n_past;
                std::rotate(s->system_cache.begin(), sys, sys + 1);  // pasa a ser el más reciente
            } else {
                const std::vector<llama_token> system = tokenize(s, s->pending_system);
                if (system.empty()) return result(env, STATUS_TOKENIZE_ERROR, 0, 0, 0, 0, 0);
                if (static_cast<jlong>(system.size()) + n_prompt + max_tokens > s->n_ctx) {
                    return result(env, STATUS_CONTEXT_FULL, static_cast<jlong>(system.size()) + n_prompt, 0, 0, 0, 0);
                }
                const int32_t rc = decode_all(s, system);
                if (rc == 2) return result(env, STATUS_CANCELLED, 0, 0, now_us() - t0, 0, 0);
                if (rc != 0) return result(env, STATUS_DECODE_ERROR, 0, 0, now_us() - t0, 0, 0);
                n_prompt += static_cast<jlong>(system.size());
                // Si la misma instrucción estaba guardada pero no se pudo restaurar, se reemplaza esa entrada.
                if (sys != s->system_cache.end()) s->system_cache.erase(sys);
                PrefixState saved;
                if (save_prefix(s, saved, s->pending_system)) {
                    s->system_cache.insert(s->system_cache.begin(), std::move(saved));
                    if (s->system_cache.size() > MAX_SYSTEM_CACHE) s->system_cache.pop_back();
                }
            }
        }
        if (!have_exercise && !exercise.empty()) {
            const std::vector<llama_token> statement = tokenize(s, exercise);
            if (statement.empty()) return result(env, STATUS_TOKENIZE_ERROR, 0, 0, 0, 0, cached_tokens);
            if (s->n_past + static_cast<jlong>(statement.size()) + n_prompt + max_tokens > s->n_ctx) {
                return result(env, STATUS_CONTEXT_FULL, s->n_past + static_cast<jlong>(statement.size()) + n_prompt, 0, 0, 0,
                              cached_tokens);
            }
            const int32_t rc = decode_all(s, statement);
            if (rc == 2) return result(env, STATUS_CANCELLED, n_prompt, 0, now_us() - t0, 0, cached_tokens);
            if (rc != 0) return result(env, STATUS_DECODE_ERROR, n_prompt, 0, now_us() - t0, 0, cached_tokens);
            n_prompt += static_cast<jlong>(statement.size());
            PrefixState saved;
            if (save_prefix(s, saved, exercise_key)) {
                __android_log_print(ANDROID_LOG_INFO, EDGE_TAG, "Caché del ejercicio: %d tokens, %.1f MB",
                                    saved.n_tokens, saved.state.size() / 1048576.0);
                s->exercise_cache.insert(s->exercise_cache.begin(), std::move(saved));
                if (s->exercise_cache.size() > MAX_EXERCISE_CACHE) s->exercise_cache.pop_back();
            }
        }
        s->fresh = false;
    }

    if (s->n_past + static_cast<jlong>(prompt.size()) + max_tokens > s->n_ctx) {
        return result(env, STATUS_CONTEXT_FULL, s->n_past + static_cast<jlong>(prompt.size()), 0, 0, 0, cached_tokens);
    }
    const int32_t rc = decode_all(s, prompt);
    if (rc == 2) return result(env, STATUS_CANCELLED, n_prompt, 0, now_us() - t0, 0, cached_tokens);
    if (rc != 0) return result(env, STATUS_DECODE_ERROR, n_prompt, 0, now_us() - t0, 0, cached_tokens);
    const int64_t t_prefill = now_us();
    affinity.apply(s->mask);

    jclass cb_class = env->GetObjectClass(callback);
    jmethodID on_token = env->GetMethodID(cb_class, "onToken", "([B)Z");
    env->DeleteLocalRef(cb_class);

    std::string pending;
    jlong status = STATUS_MAX_TOKENS;
    jlong n_gen = 0;
    jlong n_forced = 0;
    bool keep_going = true;
    auto emit = [&](size_t count) {
        jbyteArray bytes = env->NewByteArray(static_cast<jsize>(count));
        env->SetByteArrayRegion(bytes, 0, static_cast<jsize>(count), reinterpret_cast<const jbyte *>(pending.data()));
        keep_going = env->CallBooleanMethod(callback, on_token, bytes) == JNI_TRUE;
        env->DeleteLocalRef(bytes);
        if (env->ExceptionCheck()) {  // el callback no debe lanzar; si lo hace, se detiene sin más llamadas JNI
            env->ExceptionClear();
            keep_going = false;
        }
        pending.erase(0, count);
    };

    std::vector<llama_token> batch;
    while (n_gen < max_tokens) {
        if (s->cancel.load()) { status = STATUS_CANCELLED; break; }
        llama_token token = sample(s, grammar);
        if (llama_vocab_is_eog(s->vocab, token)) { status = STATUS_END_OF_TURN; break; }

        batch.assign(1, token);
        if (mirror) {
            llama_grammar_accept_impl(*mirror, token);
            std::vector<llama_token> forced = tokenize(s, forced_text(*mirror));
            forced.resize(std::min<size_t>(forced.size(), static_cast<size_t>(max_tokens - n_gen - 1)));
            for (llama_token t : forced) {
                // Los mismos que acepta sample(): la gramática, el muestreo (penalizaciones) y la copia.
                llama_sampler_accept(grammar, t);
                llama_sampler_accept(s->sampler, t);
                llama_grammar_accept_impl(*mirror, t);
                batch.push_back(t);
            }
            n_forced += static_cast<jlong>(forced.size());
        }
        for (llama_token t : batch) pending += token_piece(s, t);
        const size_t ready = complete_utf8_prefix(pending);
        if (ready > 0) emit(ready);

        const int32_t drc = llama_decode(s->ctx, llama_batch_get_one(batch.data(), static_cast<int32_t>(batch.size())));
        n_gen += static_cast<jlong>(batch.size());
        if (drc == 2) { status = STATUS_CANCELLED; break; }
        if (drc != 0) { status = STATUS_DECODE_ERROR; break; }
        s->n_past += static_cast<int32_t>(batch.size());
        if (!keep_going) { status = STATUS_STOPPED; break; }
        // La gramática terminó: el único token posible es el fin de turno, no hace falta muestrearlo.
        if (mirror && grammar_finished(*mirror)) { status = STATUS_END_OF_TURN; break; }
    }
    if (!pending.empty() && keep_going) emit(pending.size());
    return result(env, status, n_prompt, n_gen, t_prefill - t0, now_us() - t_prefill, cached_tokens, n_forced);
}

/** Activa o desactiva el avance rápido del texto forzado por la gramática para los próximos envíos. */
void native_set_fast_forward(JNIEnv *, jclass, jlong handle, jboolean enabled) {
    reinterpret_cast<Session *>(handle)->fast_forward = enabled == JNI_TRUE;
}

void native_cancel(JNIEnv *, jclass, jlong handle) {
    reinterpret_cast<Session *>(handle)->cancel = true;
}

void native_free(JNIEnv *, jclass, jlong handle) {
    auto * s = reinterpret_cast<Session *>(handle);
    if (s->sampler) llama_sampler_free(s->sampler);
    free_pools(s);
    if (s->ctx) llama_free(s->ctx);
    if (s->model) llama_model_free(s->model);
    delete s;
}

jstring native_last_error(JNIEnv * env, jclass) {
    std::lock_guard<std::mutex> lock(g_error_mutex);
    return env->NewStringUTF(g_last_error.c_str());
}

jstring native_system_info(JNIEnv * env, jclass) {
    return env->NewStringUTF(llama_print_system_info());
}

}  // namespace

extern "C" JNIEXPORT jint JNI_OnLoad(JavaVM * vm, void *) {
    JNIEnv * env = nullptr;
    if (vm->GetEnv(reinterpret_cast<void **>(&env), JNI_VERSION_1_6) != JNI_OK) return JNI_ERR;
    jclass clazz = env->FindClass(EDGE_LLAMA_JNI_CLASS);
    if (!clazz) return JNI_ERR;
    const JNINativeMethod methods[] = {
        {"nativeLoad", "(Ljava/lang/String;II)J", reinterpret_cast<void *>(native_load)},
        {"nativeConfigure", "(JIIJJI)I", reinterpret_cast<void *>(native_configure)},
        {"nativeReset", "(J[BFIFFFI)I", reinterpret_cast<void *>(native_reset)},
        {"nativeSend", "(J[BII[BLjava/lang/Object;)[J", reinterpret_cast<void *>(native_send)},
        {"nativeCancel", "(J)V", reinterpret_cast<void *>(native_cancel)},
        {"nativeFree", "(J)V", reinterpret_cast<void *>(native_free)},
        {"nativeLastError", "()Ljava/lang/String;", reinterpret_cast<void *>(native_last_error)},
        {"nativeSystemInfo", "()Ljava/lang/String;", reinterpret_cast<void *>(native_system_info)},
        {"nativeSetFastForward", "(JZ)V", reinterpret_cast<void *>(native_set_fast_forward)},
    };
    if (env->RegisterNatives(clazz, methods, sizeof(methods) / sizeof(methods[0])) != JNI_OK) return JNI_ERR;
    env->DeleteLocalRef(clazz);
    return JNI_VERSION_1_6;
}
