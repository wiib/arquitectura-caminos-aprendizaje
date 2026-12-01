package com.example.llmbenchcollector.inference

import android.util.Log
import com.example.llmbenchcollector.BenchmarkConfig
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.Message
import com.google.ai.edge.litertlm.MessageCallback
import com.google.ai.edge.litertlm.ResponseFormat
import com.google.ai.edge.litertlm.SamplerConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.concurrent.CountDownLatch

/**
 * "Motor de inferencia embebido: la APK integra el runtime de inferencia
 * ... en lugar de depender de una app de terceros, para tener control
 * total sobre la instrumentación" (sección "Protocolo").
 *
 * Dos runtimes, elegidos por la extensión del modelo (BenchmarkConfig.MODEL_FILE_NAME):
 *  - .litertlm → LiteRT-LM (com.google.ai.edge.litertlm), la vía Kotlin
 *    estable de Google para Android (Gemma, Llama, Phi-4, Qwen).
 *  - .gguf → llama.cpp (fork de PrismML) compilado desde app/src/main/cpp,
 *    necesario para Ternary Bonsai 2 2B: sus pesos ternarios (Q2_0, PQ2_0,
 *    PTQ1_0) no existen en LiteRT-LM. Corre en CPU, con la plantilla ChatML
 *    de Qwen3.5 y el razonamiento desactivado (ver [ChatMl]).
 *
 * Mismos límites y mismo formato que el prototipo para que las apps sean
 * comparables: contexto de [CONTEXT_TOKENS], salida de hasta
 * [MAX_OUTPUT_TOKENS] por turno y, desde la v5, salida restringida por la
 * gramática de la estructura del turno ([OutputGrammar]): GBNF en llama.cpp;
 * regex (o JSON Schema si el motor no la acepta) en LiteRT-LM. llama.cpp
 * además procesa el prompt de sistema una sola vez y lo restaura de la caché
 * en cada conversación; LiteRT-LM 0.18 no lo permite.
 *
 * LiteRT-LM se usa con el callback (no el Flow) y se espera onDone/onError
 * antes de cerrar la conversación: cancelar el Flow no detiene la generación
 * nativa, y liberarla mientras sigue escribiendo cierra la app.
 *
 * IMPORTANTE — token count aproximado: `tokensGenerados` se aproxima contando
 * palabras (whitespace-split) de la respuesta completa, igual que antes, para
 * que las corridas sigan siendo comparables entre runtimes y versiones.
 */
class LlmEngineWrapper(private val modelPath: String) {

    companion object {
        const val CONTEXT_TOKENS = 1536
        // v7: cubre el JSON más largo que permite la gramática (4 elementos, calc ≤ 240 y comentario ≤ 500
        // caracteres ≈ 650 tokens), así nunca corta antes que la gramática. v6: 1024 y 512.
        const val MAX_OUTPUT_TOKENS = 768

        /**
         * Muestreo de Ternary Bonsai 2 sin razonamiento, igual que el prototipo: temperatura 0.4 sin presence penalty
         * (la ficha recomienda 0.7 y 1.5; en el banco v7 esto subió el veredicto de 72 % a 83 %, FINDINGS.md F21).
         */
        private const val LLAMA_TEMPERATURE = 0.4f
        private const val LLAMA_TOP_K = 20
        private const val LLAMA_TOP_P = 0.8f
        private const val LLAMA_PRESENCE_PENALTY = 0f

        /**
         * Muestreo recomendado por Google para Gemma. Se fija explícitamente porque el del modelo no admite
         * semilla: con él, el mismo turno daba siempre la misma respuesta (igual que el prototipo).
         */
        private const val GEMMA_TEMPERATURE = 1.0
        private const val GEMMA_TOP_K = 64
        private const val GEMMA_TOP_P = 0.95

        /**
         * Semilla de cada repetición: reproducible, pero cada repetición es una muestra distinta (con una semilla
         * fija las repeticiones eran idénticas). La repetición 1 conserva la semilla anterior (42). Igual que
         * Seeds.forRepetition del prototipo.
         */
        fun semillaDeRepeticion(repeticion: Int): Int = 42 + maxOf(repeticion - 1, 0)
    }

    private val esGguf = modelPath.endsWith(".gguf", ignoreCase = true)
    private var engine: Engine? = null
    private var llama: Long = 0L
    /** Primer formato de restricción que aceptó LiteRT-LM (para no repetir intentos fallidos). */
    private var formatoAceptado: String? = null

    /** Hilos de CPU de llama.cpp tras [cargar]; null en LiteRT-LM (su API no los expone ni permite fijarlos). */
    var hilos: Int? = null
        private set

    /** llama_print_system_info tras [cargar] (NEON, DOTPROD… de la compilación nativa); null en LiteRT-LM. */
    var systemInfo: String? = null
        private set

    /** Carga el modelo. Debe llamarse en un hilo de fondo/corrutina (puede tardar varios segundos). */
    suspend fun cargar() = withContext(Dispatchers.IO) {
        if (esGguf) {
            // Antes de tocar LlamaCpp: su init carga la biblioteca y en una CPU sin dotprod la app se cerraría.
            CpuInfo.ggufUnsupportedReason()?.let { throw IllegalStateException(it) }
            val n = if (BenchmarkConfig.LLAMA_N_THREADS > 0) BenchmarkConfig.LLAMA_N_THREADS else CpuInfo.performanceCores()
            val handle = LlamaCpp.nativeLoad(modelPath, CONTEXT_TOKENS, n)
            check(handle != 0L) { LlamaCpp.nativeLastError().ifBlank { "No se pudo cargar $modelPath" } }
            llama = handle
            hilos = n
            systemInfo = LlamaCpp.nativeSystemInfo().trim().also {
                Log.i("llamajni", "$n hilos de ${Runtime.getRuntime().availableProcessors()} núcleos | $it")
            }
        } else {
            val e = Engine(EngineConfig(modelPath = modelPath, backend = Backend.CPU(), maxNumTokens = CONTEXT_TOKENS))
            e.initialize()
            engine = e
        }
    }

    /** Conversación nueva con la semilla [semilla] (ver [semillaDeRepeticion]). */
    fun nuevaConversacion(systemPrompt: String, semilla: Int): Conversacion =
        if (esGguf) {
            check(llama != 0L) { "Motor no inicializado: llama a cargar() primero" }
            LlamaCpp.nativeReset(
                llama, ChatMl.system(systemPrompt).toByteArray(Charsets.UTF_8), LLAMA_TEMPERATURE, LLAMA_TOP_K,
                LLAMA_TOP_P, 0f, LLAMA_PRESENCE_PENALTY, semilla,
            )
            ConversacionLlama(llama)
        } else {
            val e = engine ?: error("Motor no inicializado: llama a cargar() primero")
            ConversacionLiteRt { estructurada ->
                e.createConversation(
                    ConversationConfig(
                        systemInstruction = Contents.of(systemPrompt),
                        samplerConfig = SamplerConfig(
                            topK = GEMMA_TOP_K, topP = GEMMA_TOP_P, temperature = GEMMA_TEMPERATURE, seed = semilla,
                        ),
                        maxOutputToken = MAX_OUTPUT_TOKENS,
                        enableResponseFormat = estructurada,
                    )
                )
            }
        }

    /**
     * Envía un mensaje dentro de una conversación y mide TTFT + tiempo total. [estructura] ("pasos:n" o
     * "preguntas:n") restringe el formato de la salida; null = texto libre (warm-up). Devuelve el texto completo
     * de la respuesta junto con las marcas de tiempo, para que BenchmarkRunner arme el RunRecord.
     * Lanza una excepción si el motor falla (BenchmarkRunner la registra como fila de fallo).
     */
    suspend fun enviarYMedir(conversation: Conversacion, mensaje: String, estructura: String? = null): GeneracionResultado =
        withContext(Dispatchers.IO) {
            val restriccion = estructura?.let { OutputGrammar.forEstructura(Estructura.parse(it)) }
            val inicioNanos = System.nanoTime()
            var primerTokenNanos: Long? = null
            val builder = StringBuilder()

            conversation.enviar(mensaje, restriccion) { fragmento ->
                if (primerTokenNanos == null) primerTokenNanos = System.nanoTime()
                builder.append(fragmento)
            }

            val finNanos = System.nanoTime()
            // Desde la v7 el modelo no escribe el veredicto: se agrega el que se deduce de sus "ok" (OutputGrammar).
            val respuesta = restriccion?.let { OutputGrammar.completeVerdict(it.estructura, builder.toString()) }
                ?: builder.toString()
            val ttftMs = primerTokenNanos?.let { (it - inicioNanos) / 1_000_000 }
            val totalMs = (finNanos - inicioNanos) / 1_000_000
            // Aproximación de tokens generados (ver advertencia en el docstring de la clase).
            val tokensAprox = respuesta.trim().split(Regex("\\s+")).count { it.isNotBlank() }
            val tokensPorSegundo = if (totalMs > 0) tokensAprox / (totalMs / 1000.0) else 0.0

            GeneracionResultado(
                respuesta = respuesta,
                ttftMs = ttftMs,
                totalMs = totalMs,
                tokensGeneradosAprox = tokensAprox,
                tokensPorSegundo = tokensPorSegundo
            )
        }

    fun cerrar() {
        engine?.close()
        engine = null
        if (llama != 0L) {
            LlamaCpp.nativeFree(llama)
            llama = 0L
        }
    }

    /** Conversación de cualquiera de los dos runtimes. [enviar] bloquea hasta que el motor nativo termina. */
    interface Conversacion : AutoCloseable {
        fun enviar(mensaje: String, restriccion: OutputConstraint?, onFragmento: (String) -> Unit)
    }

    private inner class ConversacionLiteRt(private val nueva: (estructurada: Boolean) -> Conversation) : Conversacion {
        private var conversation: Conversation? = null
        private var estructurada = false

        override fun enviar(mensaje: String, restriccion: OutputConstraint?, onFragmento: (String) -> Unit) {
            // Formatos en orden: regex (equivale a la GBNF), JSON Schema y, si el motor rechaza ambos antes de
            // generar, texto libre.
            val formatos = if (restriccion == null) listOf("ninguna" to null) else listOf(
                "regex" to ResponseFormat.regex(restriccion.regex),
                "json_schema" to ResponseFormat.json(restriccion.jsonSchema),
                "ninguna" to null,
            ).dropWhile { formatoAceptado != null && it.first != formatoAceptado }
            var ultimoFallo: Throwable? = null
            for ((nombre, formato) in formatos) {
                val quiereEstructura = formato != null
                if (conversation == null || estructurada != quiereEstructura || ultimoFallo != null) {
                    conversation?.close()
                    conversation = nueva(quiereEstructura)
                    estructurada = quiereEstructura
                }
                var produjo = false
                ultimoFallo = enviarUnaVez(conversation!!, mensaje, formato) { produjo = true; onFragmento(it) }
                if (ultimoFallo == null || produjo) {
                    if (restriccion != null && ultimoFallo == null) formatoAceptado = nombre
                    break
                }
            }
            ultimoFallo?.let { throw it }
        }

        private fun enviarUnaVez(c: Conversation, mensaje: String, formato: ResponseFormat?, onFragmento: (String) -> Unit): Throwable? {
            val terminado = CountDownLatch(1)
            var fallo: Throwable? = null
            val callback = object : MessageCallback {
                override fun onMessage(message: Message) = onFragmento(message.toString())
                override fun onDone() = terminado.countDown()
                override fun onError(throwable: Throwable) {
                    fallo = throwable
                    terminado.countDown()
                }
            }
            if (formato != null) c.sendMessageAsync(mensaje, callback, emptyMap(), responseFormat = formato)
            else c.sendMessageAsync(mensaje, callback)
            terminado.await()
            return fallo
        }

        override fun close() {
            conversation?.close()
        }
    }

    private class ConversacionLlama(private val handle: Long) : Conversacion {
        private var primerTurno = true

        override fun enviar(mensaje: String, restriccion: OutputConstraint?, onFragmento: (String) -> Unit) {
            val texto = if (primerTurno) ChatMl.firstTurn(mensaje) else ChatMl.nextTurn(mensaje)
            // Caché por ejercicio (igual que el prototipo): en el banco casi no se usa porque el mismo ejercicio no se
            // repite seguido; se mantiene para que el puente nativo se use igual en ambas apps.
            val bytesEnunciado = if (primerTurno) ChatMl.exercisePrefixBytes(texto) else 0
            primerTurno = false
            val r = LlamaCpp.nativeSend(
                handle, texto.toByteArray(Charsets.UTF_8), bytesEnunciado, MAX_OUTPUT_TOKENS,
                restriccion?.gbnf?.toByteArray(Charsets.UTF_8),
                LlamaCpp.TokenCallback { bytes -> onFragmento(String(bytes, Charsets.UTF_8)); true },
            )
            when (r[LlamaCpp.R_STATUS]) {
                LlamaCpp.STATUS_CONTEXT_FULL -> throw IllegalStateException(
                    "Contexto lleno: ${r[LlamaCpp.R_PROMPT_TOKENS]} tokens de entrada + $MAX_OUTPUT_TOKENS de salida superan $CONTEXT_TOKENS"
                )
                LlamaCpp.STATUS_DECODE_ERROR -> throw IllegalStateException("llama_decode falló")
                LlamaCpp.STATUS_TOKENIZE_ERROR -> throw IllegalStateException("No se pudo tokenizar el mensaje")
                LlamaCpp.STATUS_GRAMMAR_ERROR -> throw IllegalStateException("La gramática GBNF no es válida")
            }
        }

        override fun close() {} // el contexto se vacía al abrir la siguiente conversación (nativeReset)
    }
}

data class GeneracionResultado(
    val respuesta: String,
    val ttftMs: Long?,
    val totalMs: Long,
    val tokensGeneradosAprox: Int,
    val tokensPorSegundo: Double
)
