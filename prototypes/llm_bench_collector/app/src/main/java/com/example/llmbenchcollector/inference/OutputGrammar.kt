package com.example.llmbenchcollector.inference

/**
 * Estructura del desarrollo que se verifica (columna "Estructura" del banco v5):
 *  - pasos:n     → n pasos numerados 1), 2)…; el modelo se detiene en el primero incorrecto.
 *  - preguntas:n → n preguntas a), b)…; se revisan todas, un elemento por pregunta.
 */
data class Estructura(val preguntas: Boolean, val n: Int) {
    init {
        require(n in 1..9) { "n fuera de rango: $n" }
    }

    override fun toString() = "${if (preguntas) "preguntas" else "pasos"}:$n"

    companion object {
        fun parse(text: String): Estructura {
            val (tipo, n) = text.trim().split(":").also { require(it.size == 2) { "Estructura inválida: $text" } }
            require(tipo == "pasos" || tipo == "preguntas") { "Estructura inválida: $text" }
            return Estructura(tipo == "preguntas", n.toInt())
        }
    }
}

/** Restricción de salida para un turno, en los formatos que acepta cada motor. */
data class OutputConstraint(val gbnf: String, val regex: String, val jsonSchema: String, val estructura: Estructura)

/**
 * Formato de salida del banco (desde la v5), impuesto con gramática en lugar de instrucciones:
 * {"pasos":[{"calc":"…","ok":true}],"comentario":"…","veredicto":"…"} sin espacios, sin ``` ni texto extra.
 *
 * La gramática fija además el número de elementos, la parada en el primer paso incorrecto, la longitud máxima de
 * "calc" y "comentario" y prohíbe barras invertidas (LaTeX). El veredicto se deduce de los "ok":
 *  - pasos: todos true → correcto; el arreglo termina en el primer false → incorrecto.
 *  - preguntas: todas true → correcto; todas false → incorrecto; mezcla → parcialmente_correcto.
 * Hasta la v6 el modelo escribía el veredicto y la gramática solo le permitía el coherente; desde la v7 el modelo se
 * detiene tras el comentario y [completeVerdict] agrega el mismo veredicto (7 a 10 tokens menos por turno, sin
 * cambiar el resultado). Se genera por ítem: llama.cpp recibe GBNF; LiteRT-LM, la expresión regular equivalente (o
 * el JSON Schema, menos estricto, si el motor no acepta la regex).
 */
object OutputGrammar {
    /**
     * Topes de seguridad, no de estilo (v7): el doble de lo que pide la instrucción (20 palabras ≈ 120 caracteres y
     * 40 ≈ 250), para que la gramática no corte una frase a la mitad. Si un campo llega al tope se considera salida
     * truncada ([isTruncated]) y la app muestra la plantilla. v6: 140 y 300 (Bonsai llegó 4 veces al tope de calc).
     */
    const val CALC_MAX_CHARS = 240
    const val COMENTARIO_MAX_CHARS = 500

    const val CORRECTO = "correcto"
    const val INCORRECTO = "incorrecto"
    const val PARCIAL = "parcialmente_correcto"

    fun forEstructura(e: Estructura) = OutputConstraint(gbnf(e), regex(e), jsonSchema(e), e)

    private val OK = Regex(""""ok":(true|false)""")
    private val VEREDICTO = Regex(""","veredicto":"\w+"(?=\}$)""")

    /**
     * Agrega al JSON del modelo el veredicto que se deduce de sus "ok" ([veredicto]). Deja el texto igual si no termina
     * en "}" (salida incompleta), si ya trae un veredicto (motor sin restricción) o si no tiene pasos.
     */
    fun completeVerdict(e: Estructura, text: String): String {
        val t = text.trimEnd()
        if (!t.endsWith("}") || t.contains("\"veredicto\"")) return text
        val oks = OK.findAll(t).map { it.groupValues[1] == "true" }.toList()
        if (oks.isEmpty()) return text
        return t.dropLast(1) + ",\"veredicto\":\"${veredicto(e, oks)}\"}"
    }

    /** El JSON tal como lo generó el modelo (sin el veredicto que agrega [completeVerdict]). */
    fun modelOutput(text: String): String = text.trimEnd().replace(VEREDICTO, "")

    /** true si algún campo llegó a su tope: la gramática lo cerró a la fuerza y el texto quedó cortado. */
    fun isTruncated(calcs: List<String>, comentario: String): Boolean =
        calcs.any { it.length >= CALC_MAX_CHARS } || comentario.length >= COMENTARIO_MAX_CHARS

    /** Veredicto que corresponde a una secuencia de "ok". */
    fun veredicto(e: Estructura, oks: List<Boolean>): String = when {
        oks.all { it } -> CORRECTO
        !e.preguntas || oks.none { it } -> INCORRECTO
        else -> PARCIAL
    }

    /** Secuencias de "ok" válidas y su veredicto. */
    fun sequences(e: Estructura): List<Pair<List<Boolean>, String>> =
        if (e.preguntas) {
            (0 until (1 shl e.n)).map { mask -> List(e.n) { i -> mask and (1 shl (e.n - 1 - i)) == 0 } }
                .map { it to veredicto(e, it) }
        } else {
            (1..e.n).map { k -> List(k) { i -> i < k - 1 } to INCORRECTO } + (List(e.n) { true } to CORRECTO)
        }

    // ------------------------------------------------------------------------------------------------ GBNF

    private fun lit(s: String) = "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

    fun gbnf(e: Estructura): String {
        val body = if (e.preguntas) {
            // Cada pregunta, bien o mal: n elementos.
            "(ok | mal)" + if (e.n > 1) " (\",\" (ok | mal)){${e.n - 1}}" else ""
        } else {
            val prefix = { k: String -> if (e.n > 1) "ok-sep{$k} " else "" }
            "(${prefix("0,${e.n - 1}")}mal | ${prefix("${e.n - 1}")}ok)"
        }
        return listOf(
            "root ::= ${lit("{\"pasos\":[")} $body ${lit("],\"comentario\":\"")} com ${lit("\"}")}",
            "ok ::= ${lit("{\"calc\":\"")} calc ${lit("\",\"ok\":true}")}",
            "mal ::= ${lit("{\"calc\":\"")} calc ${lit("\",\"ok\":false}")}",
            "ok-sep ::= ok \",\"",
            "calc ::= char{1,$CALC_MAX_CHARS}",
            "com ::= char{1,$COMENTARIO_MAX_CHARS}",
            "char ::= [^\"\\\\\\x7F\\x00-\\x1F]",
        ).joinToString("\n")
    }

    // ------------------------------------------------------------------------------------------------ Regex

    private fun esc(s: String) = s.replace(Regex("""[\\.^$|?*+()\[\]{}]""")) { "\\" + it.value }

    private const val CHAR = """[^"\\\x00-\x1F\x7F]"""

    fun regex(e: Estructura): String {
        val ok = esc("{\"calc\":\"") + "$CHAR{1,$CALC_MAX_CHARS}" + esc("\",\"ok\":true}")
        val mal = esc("{\"calc\":\"") + "$CHAR{1,$CALC_MAX_CHARS}" + esc("\",\"ok\":false}")
        val tail = esc("],\"comentario\":\"") + "$CHAR{1,$COMENTARIO_MAX_CHARS}" + esc("\"}")
        val body = if (e.preguntas) {
            "(?:$ok|$mal)" + if (e.n > 1) "(?:,(?:$ok|$mal)){${e.n - 1}}" else ""
        } else {
            val prefix = { k: String -> if (e.n > 1) "(?:$ok,){$k}" else "" }
            "(?:" + prefix("0,${e.n - 1}") + mal + "|" + prefix("${e.n - 1}") + ok + ")"
        }
        return esc("{\"pasos\":[") + body + tail
    }

    // ------------------------------------------------------------------------------------------------ JSON Schema

    fun jsonSchema(e: Estructura): String {
        val min = if (e.preguntas) e.n else 1
        return """{"type":"object","properties":{"pasos":{"type":"array","minItems":$min,"maxItems":${e.n},""" +
            """"items":{"type":"object","properties":{"calc":{"type":"string","minLength":1,"maxLength":$CALC_MAX_CHARS},""" +
            """"ok":{"type":"boolean"}},"required":["calc","ok"],"additionalProperties":false}},""" +
            """"comentario":{"type":"string","minLength":1,"maxLength":$COMENTARIO_MAX_CHARS}},""" +
            """"required":["pasos","comentario"],"additionalProperties":false}"""
    }
}
