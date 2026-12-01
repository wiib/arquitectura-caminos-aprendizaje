package ec.edu.ucuenca.tesis.edge.data

import android.content.Context
import ec.edu.ucuenca.tesis.edge.verifier.Anchor
import ec.edu.ucuenca.tesis.edge.verifier.AnchorKind
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.Sampling
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * Bancos de prueba derivados de Banco_Prompts_Retroalimentacion_v9.xlsx (30 ítems = 5 categorías × 3 niveles × 2,
 * alineados al currículo EGB Superior):
 *  - [PromptBank]: los ítems tal cual (tarea ya resuelta + ground truth), para las inferencias del
 *    benchmark. Mismo banco, instrucción de sistema y warm-up que LLMBenchCollector, para que
 *    las métricas de ambas apps sean comparables. Se regenera con tools/xlsx_a_banco_prompts.py.
 *  - [ExerciseBank]: un ejercicio resoluble por cada uno de los 15 ítems de la v7 (mismo id), con el error del
 *    Excel como distractor. Es el instrumento de T0 y T2 (15 ejercicios × 3 opciones); los 15 ítems nuevos de la
 *    v9 solo se usan en el benchmark.
 */
@Serializable
data class PromptItem(
    val id: String,
    val categoria: String,
    val nivel: Int,
    @SerialName("nivel_etiqueta") val nivelEtiqueta: String = "",
    val turnos: List<String>,
    // Etiquetas de verificación humana: NUNCA se envían al modelo, solo se exportan o se usan para evaluar.
    @SerialName("ground_truth") val groundTruth: String,
    @SerialName("tema_origen") val temaOrigen: String = "",
    /** Un veredicto esperado por turno (correcto | incorrecto | parcialmente_correcto). */
    @SerialName("veredictos_esperados") val veredictosEsperados: List<String> = emptyList(),
    @SerialName("resultados_correctos") val resultadosCorrectos: List<String> = emptyList(),
    /** Una estructura por turno ("pasos:n" o "preguntas:n"); define la gramática de la salida (OutputGrammar). */
    val estructuras: List<String> = emptyList(),
    /** Etiquetas de evaluación del comentario (tools/evaluar_comentarios.py), una por turno; "" = turno sin error. */
    @SerialName("calculos_esperados") val calculosEsperados: List<String> = emptyList(),
    @SerialName("comentarios_esperados") val comentariosEsperados: List<String> = emptyList(),
    /** v9, uno por turno: atajo que rompe el turno ([PromptBank.TIPOS_CASO]). */
    @SerialName("tipos_caso") val tiposCaso: List<String> = emptyList(),
    /** v9, uno por turno: forma que exige el ejercicio ("" = ninguna). */
    @SerialName("formas_requeridas") val formasRequeridas: List<String> = emptyList(),
    /** v9, uno por turno: pasos ("1", "2"…) o preguntas ("a"…) donde se acepta el primer error; vacío si es correcto. */
    @SerialName("pasos_error_aceptados") val pasosErrorAceptados: List<List<String>> = emptyList(),
)

@Serializable
private data class PromptBankFile(val items: List<PromptItem>)

object PromptBank {
    const val ASSET = "banco_prompts_retroalimentacion.json"
    /**
     * SHA-256 (saltos de línea LF) del banco de T1/T1-H v9 que llevan ambas apps (VE-D3; la confirmación del compañero sigue
     * pendiente). Registrado el 2026-11-21 (VR3); cambiar el archivo exige subir [VERSION_PROMPT] y este valor.
     */
    const val SHA256_ASSET_LF = "a6376a0a75736760f1a09f548cc9988a10e6b7715e2793dd56bd2c958e5e3739"
    /** SHA-256 (UTF-8) de [INSTRUCCION_SISTEMA] (v9), registrado el 2026-11-21 (VR3); lo comprueba TestBanksTest. */
    const val SHA256_INSTRUCCION_SISTEMA = "04c68aa1bfc1a5c6676ef05e2ba27790bb1fe27868cd9354a4881406094a82c2"

    /**
     * Mismo identificador que PromptBank.VERSION_PROMPT de LLMBenchCollector.
     * Historial: v1_prosa_libre → v2_json_pasos_antes_veredicto → v3_calculo_propio_por_paso →
     * v4_desarrollo_compacto → v5_gramatica_respuesta_dada (hojas "Cambios" de los Excel v3, v4 y v5) →
     * v6_prompt_unico_calculo_correcto → v7_pasos_agrupados_respuesta_final. La v5 da la respuesta correcta en la
     * entrada, impone el formato con gramática, se detiene en el primer paso incorrecto y envía cada turno multiturno
     * por separado con una línea de contexto. La v6 es el ÚNICO system prompt del prototipo (banco, pruebas, calibración
     * y flujo de la app), sube los límites ("calc" 12 → 20 palabras, "comentario" 25 → 40) y pide el cálculo correcto
     * del paso con error. La v7 agrupa los pasos triviales y termina cada desarrollo por pasos en la línea
     * "Respuesta: …" (último elemento de "pasos"); la instrucción pide que el comentario diga primero el paso y qué
     * hizo mal el estudiante y luego la forma correcta (con un ejemplo fuera del banco) y una frase breve si no hay
     * errores; el modelo ya no escribe el veredicto (lo agrega OutputGrammar.completeVerdict) y los topes de la
     * gramática suben para no cortar frases. llama.cpp guarda en caché el enunciado de los últimos ejercicios. El
     * banco usa una semilla por
     * repetición (columna semilla) y Gemma el muestreo recomendado en lugar del suyo por defecto (slm/Seeds).
     * La v9 (v8 ya era el nombre de una corrida diagnóstica de F21) quita el ejemplo, que se filtraba a otros
     * ejercicios; pide en "calc" la operación propia del modelo, máximo 15 palabras, porque copiaba la del
     * estudiante; acepta formas equivalentes y métodos válidos salvo forma exigida, y fija el idioma. El banco pasa a
     * 30 ítems (PLAN-banco-v9-verificador.md).
     */
    const val VERSION_PROMPT = "v9_formas_equivalentes_sin_ejemplo"

    /** v9: tipos de caso del banco (columna "Tipo de caso"); cada uno rompe un atajo distinto. */
    val TIPOS_CASO = setOf(
        "estandar", "forma_equivalente_aceptada", "forma_no_aceptada", "metodo_alternativo",
        "respuesta_correcta_paso_erroneo",
    )

    /**
     * ÚNICO system prompt del prototipo: lo usan el banco de prompts (benchmark y pruebas), la calibración y la
     * retroalimentación de la app (FeedbackService), siempre con un turno en el formato de [turno]. Copia literal de
     * INSTRUCCION_SISTEMA de LLMBenchCollector (no modificar sin subir [VERSION_PROMPT]). Solo describe el contenido
     * de cada campo: el formato (claves, orden, longitudes, veredicto) lo impone la gramática (slm/OutputGrammar).
     * "calc" va antes de "ok" para que el modelo calcule antes de juzgar cada paso; en el paso con error, "calc" es el
     * cálculo correcto y el comentario lo explica.
     */
    const val INSTRUCCION_SISTEMA =
        "Verificas tareas de matemáticas de colegio. Recibes el ejercicio, su respuesta correcta y el desarrollo del estudiante. Responde siempre en español.\n" +
            "Revisa en orden cada paso numerado (la línea \"Respuesta\" es el último) o cada pregunta (a, b, c).\n" +
            "- \"calc\": haz tú la operación del paso y escribe su resultado correcto, máximo 15 palabras.\n" +
            "- \"ok\": true si el estudiante obtuvo ese resultado o uno equivalente; acepta otros métodos válidos, salvo que el ejercicio pida una forma.\n" +
            "Detente en el primer paso incorrecto. Las preguntas se revisan todas.\n" +
            "- \"comentario\": máximo 40 palabras. Si hay un error, di en qué paso está, qué hizo mal el estudiante y la forma correcta. Si no hay errores, una frase breve.\n" +
            "Formato: {\"pasos\":[{\"calc\":\"...\",\"ok\":true}],\"comentario\":\"...\"}"

    /**
     * Condición T1-H (ADR-013): el verificador determinista ubica el error y el SLM solo redacta el comentario, en
     * texto plano (OutputGrammar.forComment). v1 aprobada por el autor el 2026-10-25; no modificar sin subir
     * [VERSION_COMENTARIO]. Sin error, no se llama al SLM. v2 (2026-11-07, rama feature/slm-cache-motivo, pendiente de
     * aprobación): el motivo trae los valores que calculó el verificador (StepVerifier.errorReason con detalle) y la
     * instrucción permite usar también los números del motivo; la v1 los prohibía. v3 (2026-11-08, rama
     * feature/slm-prompt-correccion): instrucción mínima y turno de corrección ([turnoCorreccion]). El SLM recibe el
     * paso con error y el anterior, sin el enunciado (para que no resuelva todo el ejercicio), sin la respuesta correcta
     * ni el motivo, y escribe el paso corregido (PLAN-prompt-correccion.md). v4 (2026-11-08, misma rama): rótulos
     * «Tenía:» y «Obtuvo (con error):», una línea de ancla del verificador (StepVerifier.anchor) e instrucción de dos
     * frases ([INSTRUCCION_COMENTARIO_V4]). v5 (2026-11-08, misma rama): el turno de la v4 con una instrucción que
     * describe el turno y fija el tope de 40 palabras; con la de la v4, las correcciones salían 2–4 veces más largas.
     * v6 (2026-11-08, misma rama, pedido del autor): instrucción y anclas con la menor cantidad de caracteres, en palabras
     * completas, y tope de 20 palabras; el turno y los rótulos son los de la v4. v7 (2026-11-08, misma rama, pedido del
     * autor): en primera persona («Tenía:», «Obtuve (con error):»), sin «el estudiante», con «con error» en la
     * instrucción (con la v6, Gemma negó el error en 2 turnos) y el ancla rotulada «Pista:» (Gemma la ignoraba).
     * Vigente: la v8 (PLAN-prompt-correccion.md, F5): el prompt de la v5 (PC-D18) con la gramática sin LaTeX, 50 tokens y el
     * muestreo del contrato de T2. Todas las versiones desde la v4 se pueden correr para comparar ([VersionComentario]).
     */
    val COMENTARIO = VersionComentario.V8
    val VERSION_COMENTARIO get() = COMENTARIO.etiqueta
    val INSTRUCCION_COMENTARIO get() = COMENTARIO.instruccion

    /**
     * Versiones del comentario de corrección de T1-H desde la v4 (el turno de [turnoCorreccion]): instrucción, redacción
     * del ancla y rótulo de la línea con error. Antes de la v4 el turno era otro (v1–v2: [turnoComentario]; v3: commit
     * a89f8ad).
     */
    enum class VersionComentario(
        val etiqueta: String,
        val instruccion: String,
        val ancla: (Anchor) -> String,
        val rotulo: String,
        /** Gramática del comentario sin LaTeX ni llaves (OutputGrammar.forCommentNoLatex). */
        val gramaticaSinLatex: Boolean = false,
        /** Tope de tokens del comentario. */
        val maxTokens: Int = LocalSlmEngine.COMMENT_MAX_TOKENS,
        /** Muestreo del comentario; null usa el de la app para cada modelo. */
        val muestreo: Sampling? = null,
        /** Aplica HybridTurn.guardrail (R-GD03 y R-GD04 adaptados) antes de mostrar el comentario. */
        val guardrail: Boolean = false,
    ) {
        V4("t1h_comentario_v4", INSTRUCCION_COMENTARIO_V4, ::anclaV4, OBTUVO),
        V5("t1h_comentario_v5", INSTRUCCION_COMENTARIO_V5, ::anclaV4, OBTUVO),
        V6("t1h_comentario_v6", INSTRUCCION_COMENTARIO_V6, ::anclaV6, OBTUVO),
        V7("t1h_comentario_v7", INSTRUCCION_COMENTARIO_V7, ::anclaV7, OBTUVE),

        /**
         * Versión final de la búsqueda (PLAN-prompt-correccion.md, F5): el prompt de la v5 con la gramática sin LaTeX,
         * un tope de 50 tokens y el muestreo del contrato de T2 (temperatura 0.2, top-k 40, top-p 0.95) para los dos
         * modelos. Cada cambio se probó por separado sobre la v5 (data/results/edge_feedback_prototype/
         * prompt_correccion_f5_20261108/). El guardrail se aplica desde la corrida final (después de las corridas v8 del
         * 2026-11-08 a las 21:42, que lo midieron sin aplicarlo): un comentario cortado por el tope o que niega el error
         * no se muestra.
         */
        V8(
            "t1h_comentario_v8", INSTRUCCION_COMENTARIO_V5, ::anclaV4, OBTUVO,
            gramaticaSinLatex = true, maxTokens = 50, muestreo = Sampling(temperature = 0.2, topK = 40, topP = 0.95),
            guardrail = true,
        );

        companion object {
            /** «v5», «V5» o «t1h_comentario_v5». */
            fun of(name: String): VersionComentario =
                entries.first { it.name.equals(name.removePrefix("t1h_comentario_"), ignoreCase = true) }
        }
    }

    /** Instrucción del comentario v7 (t1h_comentario_v7): primera persona, «con error» y pista. */
    const val INSTRUCCION_COMENTARIO_V7 =
        "Docente de matemáticas. Responde en español.\n" +
            "Corrige lo que obtuve con error; usa la pista si la hay. Solo la corrección: máximo 20 palabras, texto plano, sin LaTeX."

    /** Instrucción del comentario v6 (t1h_comentario_v6), conservada para reproducir sus corridas. */
    const val INSTRUCCION_COMENTARIO_V6 =
        "Docente de matemáticas. Responde en español.\n" +
            "Corrige lo que obtuvo el estudiante. Solo la corrección: máximo 20 palabras, texto plano, sin LaTeX."

    /** Instrucción del comentario v5 (t1h_comentario_v5), conservada para reproducir sus corridas. */
    const val INSTRUCCION_COMENTARIO_V5 =
        "Eres docente de matemáticas de colegio. Responde en español.\n" +
            "Recibes lo que tenía el estudiante, lo que obtuvo con error y, a veces, una pista del resultado.\n" +
            "Escribe solo lo que obtuvo, corregido. Máximo 40 palabras, en texto plano, sin LaTeX."

    /** Instrucción del comentario v4 (t1h_comentario_v4), conservada para reproducir sus corridas. */
    const val INSTRUCCION_COMENTARIO_V4 =
        "Eres docente de matemáticas de colegio. Responde en español.\n" +
            "Corrige lo que obtuvo el estudiante. Escribe solo la corrección, en texto plano, sin LaTeX."

    /** Instrucción del comentario v2 (t1h_comentario_v2), conservada para comparar con la v3 en las ablaciones. */
    const val INSTRUCCION_COMENTARIO_V2 =
        "Eres docente de matemáticas de colegio. Responde siempre en español.\n" +
            "Recibes el ejercicio, su respuesta correcta, el paso del estudiante que tiene el error y el motivo del error.\n" +
            "Escribe un comentario de máximo 40 palabras: di en qué paso está el error, qué hizo mal el estudiante y cómo se hace bien. Usa solo los números del ejercicio, del paso, del motivo y de la respuesta correcta."

    /** Instrucción del comentario v1 (t1h_comentario_v1), conservada para comparar con la v2 en las ablaciones. */
    const val INSTRUCCION_COMENTARIO_V1 =
        "Eres docente de matemáticas de colegio. Responde siempre en español.\n" +
            "Recibes el ejercicio, su respuesta correcta, el paso del estudiante que tiene el error y el motivo del error.\n" +
            "Escribe un comentario de máximo 40 palabras: di en qué paso está el error, qué hizo mal el estudiante y cómo se hace bien. Usa solo los números del ejercicio, del paso y de la respuesta correcta."

    /**
     * Tarea T2 (VR9, ADR-017): reformulación de la plantilla aprobada por el docente, conforme a
     * TemplateReformulationRequest (02_ondevice_slm_contracts.md §2.1). Registro: edge.t2_reformulacion.
     * Aprobada sin cambios por el autor el 2026-11-13 (T2-D14) y congelada sin `_borrador` el 2026-11-21 (VR3 del
     * protocolo del teléfono v0.15); el texto es el mismo de `t2_reformulacion_v4_borrador`. No modificar sin subir
     * [VERSION_REFORMULACION] y [SHA256_INSTRUCCION_REFORMULACION].
     * Una sola instrucción para todos los casos (el tono y el intento van en el turno), así llama.cpp la guarda en la
     * caché de sistema. Líneas rotuladas como en T1 y sin etiquetas XML, por el presupuesto de lectura en teléfonos
     * lentos (FINDINGS-prompt-engineering.md §5.4). 15–35 palabras con max_tokens = 50 (decisión del autor,
     * 2026-11-07); R-GD01 admite 15–40. v2 (2026-11-07): sin la línea «Regla:», que repetía la regla ya incluida en el
     * mensaje (~15–20 tokens, ~2 s de lectura en el HONOR X7b); la v1 solo se usó en la corrida de humo.
     * v3 (2026-11-08, decisión del autor): sin «No uses palabras como…» ni «Termina con…»; esas condiciones las siguen
     * revisando R-GD03 y R-GD04. v4 (2026-11-08, decisión del autor): misma instrucción; cambia el turno, que ante una
     * respuesta incorrecta pide un tono que anime a corregir (TargetTone.descriptionFor).
     */
    const val VERSION_REFORMULACION = "t2_reformulacion_v4"
    /** SHA-256 (UTF-8) de [INSTRUCCION_REFORMULACION]; lo comprueba ReformulationTest y lo registra el protocolo (VR3). */
    const val SHA256_INSTRUCCION_REFORMULACION = "ca6fb31e96162722bb391aa557272131a6cdd7eb19e0bf024d10a8d0c7f29cf2"
    const val INSTRUCCION_REFORMULACION =
        "Eres docente de matemáticas de colegio. Responde siempre en español.\n" +
            "Recibes un mensaje de retroalimentación que el docente ya aprobó y el tono pedido.\n" +
            "Reescribe el mensaje para el estudiante, tratándolo de tú, en 15 a 35 palabras y con el tono pedido. " +
            "Conserva la regla del mensaje con sus mismas palabras clave. No agregues números, cálculos, pasos ni la respuesta del ejercicio. " +
            "Escribe solo el mensaje."

    /**
     * Solo para el ajuste del prompt de T2 en el dispositivo (`-e instruccion_t2 <archivo en files/> -e version_t2 <etiqueta>`
     * en OnDeviceInferenceTest; PLAN-t2-prompt.md): si no son nulas, reemplazan a la instrucción y a la versión vigentes.
     */
    var instruccionReformulacionAjuste: String? = null
    var versionReformulacionAjuste: String? = null
    /** `-e turno_t2 regla`: agrega la línea «Regla:» al turno (la v2 la había quitado). */
    var turnoConReglaAjuste: Boolean = false
    val instruccionReformulacion: String get() = instruccionReformulacionAjuste ?: INSTRUCCION_REFORMULACION
    val versionReformulacion: String get() = versionReformulacionAjuste ?: VERSION_REFORMULACION

    /** Turno de T2: el mensaje interpolado del docente, el tono pedido y el número de intento. */
    fun turnoReformulacion(mensaje: String, tono: String, intento: Int, regla: String? = null) =
        "Mensaje del docente: ${mensaje.trim()}\n" +
            (regla?.takeIf { turnoConReglaAjuste && it.isNotBlank() }?.let { "Regla: ${it.trim()}\n" }.orEmpty()) +
            "Tono: ${tono.trim()}\nIntento: $intento"

    /** Turno del comentario de T1-H: ejercicio, respuesta correcta, el paso (o la pregunta) con el error y su motivo. */
    fun turnoComentario(ejercicio: String, respuestaCorrecta: String, rotulo: String, preguntas: Boolean, paso: String, motivo: String) =
        "Ejercicio: ${ejercicio.trim()}\nRespuesta correcta: ${respuestaCorrecta.trim()}\n" +
            "${if (preguntas) "Pregunta" else "Paso"} con error ($rotulo): ${paso.trim()}\nMotivo: ${motivo.trim()}"

    /**
     * Turno de corrección de T1-H (v4): lo que tenía el estudiante (la línea anterior, si la hay), lo que obtuvo con
     * error (la línea que marcó el verificador) y, si el verificador tiene un valor que dar, una línea de [ancla] («7 × 1.6
     * da 11.2.», «La solución debe seguir siendo x < -3.», «La respuesta correcta es 0.8.», «Se pide la respuesta…»). La
     * línea anterior no se rotula como correcta: el verificador solo comprueba sus cuentas.
     */
    fun turnoCorreccion(anterior: String?, obtuvo: String, ancla: String?, rotulo: String) = buildString {
        anterior?.let { append("Tenía: ${it.trim()}\n") }
        append(rotulo).append(obtuvo.trim())
        ancla?.let { append("\n").append(it.trim()) }
    }

    /** Rótulo de la línea con error en la v7 (primera persona). */
    const val OBTUVE = "Obtuve (con error): "

    /** Rótulo de la línea con error en la v4–v6 (la v5 es la vigente). */
    const val OBTUVO = "Obtuvo (con error): "

    /** Texto del ancla en la v7: el de la v6 rotulado como pista («Pista: debe dar 0.8.»). */
    fun anclaV7(a: Anchor): String = "Pista: " + anclaV6(a).replaceFirstChar { it.lowercase() }

    /** Texto del ancla en la v6: lo más corto posible, en palabras completas («Debe seguir siendo x < -3.»). */
    fun anclaV6(a: Anchor): String = when (a.kind) {
        AnchorKind.CUENTA -> "${a.subject} da ${a.value}."
        AnchorKind.SOLUCION -> "Debe seguir siendo ${a.value}."
        AnchorKind.RESPUESTA -> "Debe dar ${a.value}."
        AnchorKind.FORMA -> "Se pide ${a.value}."
    }

    /** Texto del ancla en la v4 y la v5, conservado para reproducir sus corridas. */
    fun anclaV4(a: Anchor): String = when (a.kind) {
        AnchorKind.CUENTA -> "${a.subject} da ${a.value}."
        AnchorKind.SOLUCION -> "La solución debe seguir siendo ${a.value}."
        AnchorKind.RESPUESTA -> "La respuesta correcta es ${a.value}."
        AnchorKind.FORMA -> "Se pide la respuesta ${a.value}."
    }

    /** Rótulo de la respuesta final del estudiante (desde la v7): último elemento de "pasos" en los ejercicios por pasos. */
    const val RESPUESTA = "Respuesta: "

    /**
     * Turno en el formato del banco: ejercicio, respuesta correcta y desarrollo rotulado 1), 2)… (o a), b)… si
     * [preguntas]) y, si se da, la respuesta final del estudiante en una línea "Respuesta: …" (v7). Es el formato de
     * los ítems del Excel y el que arma la app con la respuesta del estudiante.
     */
    fun turno(
        ejercicio: String,
        respuestaCorrecta: String,
        desarrollo: List<String>,
        preguntas: Boolean = false,
        respuestaFinal: String? = null,
    ): String =
        "Ejercicio: ${ejercicio.trim()}\nRespuesta correcta: ${respuestaCorrecta.trim()}\nDesarrollo del estudiante:\n" +
            (desarrollo.mapIndexed { i, paso -> (if (preguntas) "${'a' + i})" else "${i + 1})") + " " + paso.trim() } +
                listOfNotNull(respuestaFinal?.let { RESPUESTA + it.trim() })).joinToString("\n")

    /** Prompt de calentamiento (es_warmup = true en el CSV), igual al de LLMBenchCollector. */
    val warmup = PromptItem(
        id = "warmup",
        categoria = "warmup",
        nivel = 0,
        turnos = listOf("Hola, ¿puedes confirmar que estás funcionando correctamente?"),
        groundTruth = "",
    )

    /**
     * Desarrollo del estudiante del primer turno del ítem (sus pasos y la línea «Respuesta: …»), para llenar el campo
     * «¿Cómo lo resolviste?» y agilizar las pruebas de la ayuda del modelo (ADR-020, RS-D4); null si el turno no trae.
     */
    fun ejemploDesarrollo(item: PromptItem): String? {
        val turno = item.turnos.firstOrNull() ?: return null
        val marker = "Desarrollo del estudiante:"
        val start = turno.indexOf(marker).takeIf { it >= 0 } ?: return null
        return turno.substring(start + marker.length).lines().map { it.trim() }.filter { it.isNotEmpty() }
            .joinToString("\n").takeIf { it.isNotEmpty() }
    }

    fun parse(json: String): List<PromptItem> = BundleJson.decodeFromString(PromptBankFile.serializer(), json).items

    fun load(context: Context): List<PromptItem> = parse(readAsset(context, ASSET))
}

@Serializable
data class ExerciseEntry(
    val id: String,
    val titulo: String,
    @SerialName("concept_key") val conceptKey: String,
    val artifact: EducationalArtifact,
)

@Serializable
private data class ExerciseBankFile(
    @SerialName("plantillas_comunes") val commonTemplates: List<StaticFeedbackTemplate>,
    val ejercicios: List<ExerciseEntry>,
)

/** Ejercicio resoluble con los metadatos de su ítem de origen en el banco de prompts. */
data class TestExercise(
    val id: String,
    val title: String,
    val conceptKey: String,
    val artifact: EducationalArtifact,
    val templates: List<StaticFeedbackTemplate>,
    val source: PromptItem,
) {
    val category: String get() = source.categoria
    val level: Int get() = source.nivel
}

object ExerciseBank {
    const val ASSET = "ejercicios_prueba.json"

    /**
     * Banco de reformulación de T2 (15 ejercicios × 3 opciones = 45 casos) congelado para el protocolo del teléfono
     * (VR3, v0.15, 2026-11-21). SHA-256 del archivo con saltos de línea LF, para que no dependa de cómo git lo saque en
     * Windows. Cambiar el archivo exige subir [VERSION] y [SHA256_LF] (TestBanksTest lo comprueba).
     */
    const val VERSION = "t2_ejercicios_v1"
    const val SHA256_LF = "7161a99012d864499769c5152fd2f2cd5fdf6a540adcdaa3ab15d6e42eb29713"

    fun parse(json: String, prompts: List<PromptItem>): List<TestExercise> {
        val file = BundleJson.decodeFromString(ExerciseBankFile.serializer(), json)
        val byId = prompts.associateBy { it.id }
        return file.ejercicios.map { e ->
            val source = requireNotNull(byId[e.id]) { "El ejercicio ${e.id} no existe en ${PromptBank.ASSET}" }
            TestExercise(
                id = e.id, title = e.titulo, conceptKey = e.conceptKey, artifact = e.artifact,
                templates = e.artifact.payload.templates.ifEmpty { file.commonTemplates },
                source = source,
            )
        }
    }

    fun load(context: Context, prompts: List<PromptItem>): List<TestExercise> = parse(readAsset(context, ASSET), prompts)
}

internal fun readAsset(context: Context, name: String): String =
    context.assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() }
