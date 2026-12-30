package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.bench.CaseOrder
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.renderTemplate
import ec.edu.ucuenca.tesis.edge.metrics.RunRecord
import ec.edu.ucuenca.tesis.edge.metrics.ThermalReader
import ec.edu.ucuenca.tesis.edge.metrics.VerdictParser
import ec.edu.ucuenca.tesis.edge.slm.ChatMl
import ec.edu.ucuenca.tesis.edge.slm.Estructura
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.slm.Sampling
import ec.edu.ucuenca.tesis.edge.slm.Seeds
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Bancos de prueba (Excel v5), gramática de salida y esquema del CSV compatible con LLMBenchCollector. */
class TestBanksTest {

    private val prompts = PromptBank.parse(File("src/main/assets/${PromptBank.ASSET}").readText())
    private val exercises = ExerciseBank.parse(File("src/main/assets/${ExerciseBank.ASSET}").readText(), prompts)

    // ---------------------------------------------------------------- Banco de prompts
    /** v9: 30 ítems, dos por cada celda de 5 categorías × 3 niveles (los 15 de la v7 primero, en su orden). */
    private fun sha256Lf(asset: String): String = java.security.MessageDigest.getInstance("SHA-256")
        .digest(File("src/main/assets/$asset").readText().replace("\r\n", "\n").toByteArray(Charsets.UTF_8))
        .joinToString("") { "%02x".format(it) }

    /** VR3 (protocolo del teléfono v0.15): los bancos congelados no cambian sin subir su versión y su huella. */
    @Test fun frozenBanksMatchTheirRegisteredHashes() {
        assertEquals("t2_ejercicios_v1", ExerciseBank.VERSION)
        assertEquals(ExerciseBank.SHA256_LF, sha256Lf(ExerciseBank.ASSET))
        assertEquals(45, exercises.sumOf { it.artifact.payload.rubric!!.options.size })
        assertEquals(PromptBank.SHA256_ASSET_LF, sha256Lf(PromptBank.ASSET))
        val instruccion = java.security.MessageDigest.getInstance("SHA-256")
            .digest(PromptBank.INSTRUCCION_SISTEMA.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
        assertEquals(PromptBank.SHA256_INSTRUCCION_SISTEMA, instruccion)
    }

    @Test fun promptBankHasTwoItemsPerCategoryAndLevel() {
        assertEquals(30, prompts.size)
        val cells = prompts.groupingBy { it.categoria to it.nivel }.eachCount()
        assertEquals(15, cells.size)
        assertTrue(cells.toString(), cells.values.all { it == 2 })
        assertEquals(setOf("corta", "media", "extensa", "razonamiento", "multiturno"), prompts.map { it.categoria }.toSet())
        assertEquals(setOf(1, 2, 3), prompts.map { it.nivel }.toSet())
        assertEquals(prompts.size, prompts.map { it.id }.toSet().size)
    }

    /** v9: en cada nivel hay turnos correctos y con error, y cerca de la mitad de los turnos tiene error. */
    @Test fun verdictsAreBalancedWithinEveryLevel() {
        val turnos = prompts.flatMap { p -> p.veredictosEsperados.map { p.nivel to it } }
        assertEquals(36, turnos.size)
        (1..3).forEach { nivel ->
            val v = turnos.filter { it.first == nivel }.map { it.second }
            assertTrue("nivel $nivel", "correcto" in v && v.any { it != "correcto" })
        }
        val conError = turnos.count { it.second != "correcto" }
        assertTrue("$conError de ${turnos.size}", conError in 15..21)
    }

    /** v9: tipo de caso, forma requerida y pasos aceptados, uno por turno y coherentes con el veredicto. */
    @Test fun v9LabelsAreConsistentWithVerdictsAndStructures() {
        prompts.forEach { p ->
            assertEquals(p.id, p.turnos.size, p.tiposCaso.size)
            assertEquals(p.id, p.turnos.size, p.formasRequeridas.size)
            assertEquals(p.id, p.turnos.size, p.pasosErrorAceptados.size)
            p.turnos.indices.forEach { i ->
                val t = "${p.id} t${i + 1}"
                assertTrue(t, p.tiposCaso[i] in PromptBank.TIPOS_CASO)
                assertEquals(t, p.veredictosEsperados[i] == "correcto", p.pasosErrorAceptados[i].isEmpty())
                if (p.tiposCaso[i] == "forma_no_aceptada") assertTrue(t, p.formasRequeridas[i].isNotEmpty())
                val e = Estructura.parse(p.estructuras[i])
                val validos = if (e.preguntas) (0 until e.n).map { "${'a' + it}" } else (1..e.n).map { "$it" }
                assertTrue(t, p.pasosErrorAceptados[i].all { it in validos })
            }
        }
        // Los tipos que rompen atajos están todos en el banco.
        assertEquals(PromptBank.TIPOS_CASO, prompts.flatMap { it.tiposCaso }.toSet())
        // PD-04: contar con orden arriba y abajo también es válido; el error se acepta en el paso 1 o en el 2.
        assertEquals(listOf(listOf("1", "2")), prompts.single { it.id == "extensa_probabilidad_combinatoria" }.pasosErrorAceptados)
    }

    @Test fun onlyMultiturnItemsHaveTwoTurns() {
        prompts.forEach { p ->
            assertEquals(p.id, if (p.categoria == "multiturno") 2 else 1, p.turnos.size)
            assertTrue(p.id, p.groundTruth.isNotBlank())
        }
    }

    @Test fun groundTruthIsNeverSentToTheModel() {
        prompts.forEach { p -> p.turnos.forEach { assertFalse(p.id, it.contains(p.groundTruth)) } }
    }

    @Test fun everyTurnHasAnExpectedVerdictAndCorrectResult() {
        val valid = setOf("correcto", "incorrecto", "parcialmente_correcto")
        prompts.forEach { p ->
            assertEquals(p.id, p.turnos.size, p.veredictosEsperados.size)
            assertEquals(p.id, p.turnos.size, p.resultadosCorrectos.size)
            assertTrue(p.id, p.veredictosEsperados.all { it in valid })
        }
    }

    @Test fun turnsUseTheAsciiMinusSign() {
        prompts.forEach { p -> p.turnos.forEach { assertFalse(p.id, it.contains('−')) } }
    }

    @Test fun instructionAsksForOwnCalculationBeforeEachJudgement() {
        val i = PromptBank.INSTRUCCION_SISTEMA
        assertTrue(i.indexOf("\"calc\"") < i.indexOf("\"ok\""))
        val format = i.substringAfter("Formato: ")
        assertTrue(format.indexOf("{\"pasos\"") < format.indexOf("\"comentario\":"))
        assertFalse("v7: el veredicto lo agrega el código", format.contains("veredicto"))
        assertFalse("v5: sin resultado_correcto en la salida", i.contains("resultado_correcto"))
    }

    /**
     * v9: "calc" es la operación propia del modelo (en F21 copiaba la del estudiante), se aceptan formas equivalentes
     * y métodos válidos salvo forma exigida, el idioma es explícito y no hay ejemplo (se filtraba a otros ejercicios).
     */
    @Test fun instructionAsksForOwnOperationAndAcceptsEquivalentForms() {
        val i = PromptBank.INSTRUCCION_SISTEMA
        assertTrue(i.contains("Responde siempre en español."))
        assertTrue(i.contains("\"calc\": haz tú la operación del paso y escribe su resultado correcto, máximo 15 palabras"))
        assertTrue(i.contains("uno equivalente; acepta otros métodos válidos, salvo que el ejercicio pida una forma"))
        assertTrue(i.contains("\"comentario\": máximo 40 palabras. Si hay un error, di en qué paso está, qué hizo mal el estudiante y la forma correcta"))
        assertTrue(i.contains("la línea \"Respuesta\" es el último"))
        assertTrue(i.contains("Si no hay errores, una frase breve."))
        assertFalse("v9: sin ejemplo", i.contains("Ejemplo"))
        assertFalse(i.contains("1/2 + 1/3"))
    }

    /** v7: la gramática no debe cortar frases; los topes son el doble de lo que pide la instrucción. */
    /** Experimentos del banco: el tope de "calc" se puede bajar sin cambiar el de la app. */
    @Test fun calcCapCanBeLoweredForExperiments() {
        val e = Estructura.parse("pasos:2")
        val r = Regex(OutputGrammar.forEstructura(e, calcMax = 140).regex)
        assertTrue(r.matches(output(listOf(step("x".repeat(140), false)))))
        assertFalse(r.matches(output(listOf(step("x".repeat(141), false)))))
        assertTrue(OutputGrammar.forEstructura(e, calcMax = 140).gbnf.contains("calc ::= char{1,140}"))
        assertTrue(OutputGrammar.forEstructura(e).gbnf.contains("calc ::= char{1,${OutputGrammar.CALC_MAX_CHARS}}"))
    }

    @Test fun grammarCapsLeaveRoomAboveTheRequestedLength() {
        assertTrue(OutputGrammar.CALC_MAX_CHARS >= 2 * 20 * 6)
        assertTrue(OutputGrammar.COMENTARIO_MAX_CHARS >= 2 * 40 * 6)
        assertTrue(OutputGrammar.isTruncated(listOf("x".repeat(OutputGrammar.CALC_MAX_CHARS)), "ok"))
        assertTrue(OutputGrammar.isTruncated(listOf("x"), "y".repeat(OutputGrammar.COMENTARIO_MAX_CHARS)))
        assertFalse(OutputGrammar.isTruncated(listOf("x".repeat(OutputGrammar.CALC_MAX_CHARS - 1)), "ok"))
    }

    /** La app arma su turno con PromptBank.turno: debe producir exactamente el formato de los turnos del banco. */
    @Test fun appTurnBuilderReproducesTheBankTurns() {
        prompts.forEach { p ->
            p.turnos.zip(p.estructuras).forEach { (turno, raw) ->
                val body = if (turno.startsWith("Contexto: ")) turno.substringAfter("\n") else turno
                val ejercicio = body.substringAfter("Ejercicio: ").substringBefore("\nRespuesta correcta: ")
                val respuesta = body.substringAfter("\nRespuesta correcta: ").substringBefore("\nDesarrollo del estudiante:\n")
                val lineas = body.substringAfter("Desarrollo del estudiante:\n").lines()
                val final = lineas.last().takeIf { it.startsWith(PromptBank.RESPUESTA) }?.removePrefix(PromptBank.RESPUESTA)
                val pasos = (if (final != null) lineas.dropLast(1) else lineas).map { it.substringAfter(") ") }
                assertEquals(p.id, body, PromptBank.turno(ejercicio, respuesta, pasos, Estructura.parse(raw).preguntas, final))
            }
        }
    }

    /**
     * v5: ejercicio + respuesta correcta + desarrollo rotulado según la estructura (1), 2)… o a), b)…).
     * v7: los ejercicios por pasos terminan en "Respuesta: …", que cuenta como el último elemento de pasos:n.
     */
    @Test fun everyTurnSendsTheCorrectAnswerAndTheLabeledDevelopment() {
        prompts.forEach { p ->
            assertEquals(p.id, p.turnos.size, p.estructuras.size)
            p.turnos.zip(p.estructuras).forEach { (turno, raw) ->
                val e = Estructura.parse(raw)
                assertTrue(p.id, turno.contains("Respuesta correcta: ") && turno.contains("Desarrollo del estudiante:\n"))
                val labels = turno.substringAfter("Desarrollo del estudiante:\n").lines().map { it.substringBefore(" ") }
                val expected = if (e.preguntas) (1..e.n).map { "${'a' + it - 1})" } else (1 until e.n).map { "$it)" } + "Respuesta:"
                assertEquals("${p.id} $raw", expected, labels)
            }
        }
    }

    /** Un único system prompt: el texto y la versión deben ser idénticos en LLMBenchCollector (se compara el código fuente). */
    @Test fun instructionMatchesLlmBenchCollector() {
        val bench = File("../../../llm_bench_collector/app/src/main/java/com/example/llmbenchcollector/data/PromptBank.kt")
        org.junit.Assume.assumeTrue("LLMBenchCollector no está junto al prototipo", bench.exists())
        fun instruction(src: String) = Regex("""INSTRUCCION_SISTEMA =\s*\n(.*?)\n\s*\n""", RegexOption.DOT_MATCHES_ALL)
            .find(src)!!.groupValues[1].lines().joinToString("\n") { it.trim() }
        fun version(src: String) = Regex("""VERSION_PROMPT = "([^"]+)"""").find(src)!!.groupValues[1]
        // Sin importar los finales de línea (git puede dejar CRLF en la copia de trabajo de Windows).
        val proto = File("src/main/java/ec/edu/ucuenca/tesis/edge/data/TestBanks.kt").readText().replace("\r\n", "\n")
        val other = bench.readText().replace("\r\n", "\n")
        assertEquals(instruction(proto), instruction(other))
        assertEquals(version(proto), version(other))
        assertEquals(PromptBank.VERSION_PROMPT, version(proto))
    }

    /** v9: los 30 ítems de LLMBenchCollector son copia literal del asset, en el mismo orden (se lee el código fuente). */
    @Test fun itemsMatchLlmBenchCollector() {
        val bench = File("../../../llm_bench_collector/app/src/main/java/com/example/llmbenchcollector/data/PromptBank.kt")
        org.junit.Assume.assumeTrue("LLMBenchCollector no está junto al prototipo", bench.exists())
        val src = bench.readText().replace("\r\n", "\n")
            .substringAfter("val items: List<PromptItem> = listOf(").substringBefore("\n    /** Prompt de calentamiento")
        val literal = Regex("\"((?:[^\"\\\\]|\\\\.)*)\"")
        fun unescape(s: String) = s.replace(Regex("\\\\(.)")) { if (it.groupValues[1] == "n") "\n" else it.groupValues[1] }
        fun literals(s: String) = literal.findAll(s).map { unescape(it.groupValues[1]) }.toList()
        val items = src.split("PromptItem(").drop(1).map { b ->
            listOf(
                literals(b.substringAfter("id = ").substringBefore("\n")),
                literals(b.substringAfter("turnos = listOf(").substringBefore("\n            ),")),
                literals(b.substringAfter("groundTruth = ").substringBefore("\n")),
                literals(b.substringAfter("estructuras = listOf(").substringBefore("\n")),
            )
        }
        assertEquals(prompts.map { listOf(listOf(it.id), it.turnos, listOf(it.groundTruth), it.estructuras) }, items)
    }

    /** v7: una semilla por repetición (la 1 conserva la anterior, 42) y semillas distintas en la app. */
    @Test fun seedsChangePerRepetition() {
        assertEquals(42, Seeds.forRepetition(0))
        assertEquals(42, Seeds.forRepetition(1))
        assertEquals(43, Seeds.forRepetition(2))
        assertTrue(List(20) { Seeds.random() }.toSet().size > 1)
    }

    @Test fun samplingLabelGoesToTheCsv() {
        assertEquals("t0.7 k20 p0.8 pp1.5", Sampling(0.7, 20, 0.8, 1.5).label)
        assertEquals("t1.0 k64 p0.95", Sampling(1.0, 64, 0.95).label)
    }

    /** Rúbrica del comentario: hay comentario y cálculo esperados justo en los turnos con error. */
    @Test fun expectedCommentsMatchTheExpectedVerdicts() {
        prompts.forEach { p ->
            assertEquals(p.id, p.turnos.size, p.comentariosEsperados.size)
            assertEquals(p.id, p.turnos.size, p.calculosEsperados.size)
            p.veredictosEsperados.forEachIndexed { i, v ->
                assertEquals("${p.id} t${i + 1}", v != "correcto", p.comentariosEsperados[i].startsWith("Existe un error en "))
                assertEquals("${p.id} t${i + 1}", v != "correcto", p.calculosEsperados[i].isNotEmpty())
            }
        }
    }

    /** v7: pasos agrupados, ningún desarrollo por pasos tiene más de 3 pasos además de la respuesta. */
    @Test fun stepDevelopmentsAvoidTooGranularSteps() {
        prompts.forEach { p -> p.estructuras.map(Estructura::parse).filter { !it.preguntas }.forEach { assertTrue(p.id, it.n <= 4) } }
    }

    @Test fun onlySecondTurnsCarryAContextLine() {
        prompts.forEach { p -> p.turnos.forEachIndexed { i, t -> assertEquals(p.id, i == 1, t.startsWith("Contexto: ")) } }
    }

    /**
     * Instrucción más corta que la v4 (1 069 caracteres); el formato lo impone la gramática. La v6 (657) creció
     * respecto de la v5 (596) por los límites y el cálculo correcto; la v7 (870) por la línea "Respuesta", el ejemplo
     * del comentario y la frase breve sin errores. La v9 (770; 195 tokens de Bonsai frente a 246) quita el ejemplo.
     * En llama.cpp sale de la caché; en LiteRT-LM se lee en cada turno.
     */
    @Test fun instructionStaysShort() {
        assertTrue("${PromptBank.INSTRUCCION_SISTEMA.length} caracteres", PromptBank.INSTRUCCION_SISTEMA.length < 800)
    }

    /**
     * Cada turno va en su propia conversación: instrucción + turno + salida máxima deben caber en el contexto.
     * Cota conservadora: 1 token cada 2.5 caracteres (en español los tokenizadores de Gemma y Qwen rinden ~4).
     */
    @Test fun longestTurnFitsTheContext() {
        val worst = PromptBank.INSTRUCCION_SISTEMA.length + prompts.maxOf { p -> p.turnos.maxOf { it.length } }
        val tokens = worst / 2.5 + LocalSlmEngine.MAX_OUTPUT_TOKENS
        assertTrue("≈$tokens tokens", tokens <= LocalSlmEngine.CONTEXT_TOKENS)
    }

    @Test fun chatMlKeepsTheSystemBlockApartAndDisablesThinking() {
        assertEquals("<|im_start|>system\nsistema<|im_end|>\n", ChatMl.system("sistema"))
        val first = ChatMl.firstTurn("hola")
        assertEquals("<|im_start|>user\nhola<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n", first)
        assertEquals("<|im_end|>\n$first", ChatMl.nextTurn("hola"))
    }

    // ---------------------------------------------------------------- Gramática de salida (v5; sin veredicto desde la v7)
    private fun step(calc: String, ok: Boolean) = """{"calc":"$calc","ok":$ok}"""
    private fun output(steps: List<String>, comment: String = "Bien.") =
        """{"pasos":[${steps.joinToString(",")}],"comentario":"$comment"}"""

    @Test fun expectedVerdictsAreReachableUnderTheGrammar() {
        prompts.forEach { p ->
            p.estructuras.zip(p.veredictosEsperados).forEach { (raw, v) ->
                assertTrue("${p.id} $raw $v", OutputGrammar.sequences(Estructura.parse(raw)).any { it.second == v })
            }
        }
    }

    @Test fun regexStopsAtTheFirstWrongStep() {
        val r = Regex(OutputGrammar.regex(Estructura.parse("pasos:3")))
        assertTrue(r.matches(output(listOf(step("2", true), step("6/5", false)))))
        assertTrue(r.matches(output(listOf(step("a", true), step("b", true), step("c", true)))))
        assertFalse("sigue después del error", r.matches(output(listOf(step("a", false), step("b", true)))))
        assertFalse("v7: el modelo no escribe el veredicto", r.matches(OutputGrammar.completeVerdict(Estructura.parse("pasos:3"), output(listOf(step("a", false))))))
        assertFalse("más pasos que el desarrollo", r.matches(output(List(4) { step("a", true) })))
        assertFalse("LaTeX", r.matches(output(listOf(step("\\frac{1}{2}", false)))))
        assertFalse("calc demasiado largo", r.matches(output(listOf(step("x".repeat(OutputGrammar.CALC_MAX_CHARS + 1), false)))))
        assertFalse("texto extra", r.matches("```json\n" + output(listOf(step("a", false)))))
    }

    @Test fun regexChecksEveryQuestion() {
        val r = Regex(OutputGrammar.regex(Estructura.parse("preguntas:2")))
        assertTrue(r.matches(output(listOf(step("11.2 cm", false), step("14.4 cm", true)))))
        assertTrue(r.matches(output(listOf(step("a", false), step("b", false)))))
        assertFalse("falta una pregunta", r.matches(output(listOf(step("a", false)))))
    }

    /** v7: el veredicto que agrega el código es el que la gramática imponía al modelo hasta la v6. */
    @Test fun completedVerdictMatchesTheGrammarRule() {
        val pasos = Estructura.parse("pasos:3")
        val preguntas = Estructura.parse("preguntas:2")
        assertEquals(output(listOf(step("a", false))).dropLast(1) + ",\"veredicto\":\"incorrecto\"}",
            OutputGrammar.completeVerdict(pasos, output(listOf(step("a", false)))))
        assertTrue(OutputGrammar.completeVerdict(pasos, output(List(3) { step("a", true) })).endsWith(",\"veredicto\":\"correcto\"}"))
        assertTrue(OutputGrammar.completeVerdict(preguntas, output(listOf(step("a", false), step("b", true))))
            .endsWith(",\"veredicto\":\"parcialmente_correcto\"}"))
        val completo = OutputGrammar.completeVerdict(pasos, output(listOf(step("a", false))))
        assertEquals("ya trae veredicto", completo, OutputGrammar.completeVerdict(pasos, completo))
        assertEquals("salida incompleta", "{\"pasos\":[{\"calc\":\"a", OutputGrammar.completeVerdict(pasos, "{\"pasos\":[{\"calc\":\"a"))
        assertEquals(output(listOf(step("a", false))), OutputGrammar.modelOutput(completo))
        val parsed = VerdictParser.parse(completo)
        assertTrue(parsed.strictJsonValid)
        assertEquals("incorrecto", parsed.verdict)
    }

    /** v7: caché por ejercicio en llama.cpp: el prefijo cacheable termina en "Desarrollo del estudiante:\n". */
    @Test fun exercisePrefixEndsBeforeTheStudentDevelopment() {
        prompts.forEach { p ->
            val turno = ChatMl.firstTurn(p.turnos.first())
            val n = ChatMl.exercisePrefixBytes(turno)
            val bytes = turno.toByteArray(Charsets.UTF_8)
            val prefijo = String(bytes, 0, n, Charsets.UTF_8)
            assertTrue(p.id, prefijo.endsWith(ChatMl.EXERCISE_END) && prefijo.contains("Respuesta correcta: "))
            assertTrue(p.id, String(bytes, n, bytes.size - n, Charsets.UTF_8).startsWith("1) ") ||
                String(bytes, n, bytes.size - n, Charsets.UTF_8).startsWith("a) "))
        }
        assertEquals(0, ChatMl.exercisePrefixBytes(ChatMl.firstTurn("Hola")))
    }

    @Test fun gbnfAndJsonSchemaDescribeTheSameLimits() {
        val e = Estructura.parse("preguntas:3")
        val gbnf = OutputGrammar.gbnf(e)
        assertTrue(gbnf.startsWith("root ::= \"{\\\"pasos\\\":[\" (ok | mal) (\",\" (ok | mal)){2} "))
        assertFalse(gbnf.contains("veredicto"))
        assertTrue(gbnf.contains("calc ::= char{1,${OutputGrammar.CALC_MAX_CHARS}}"))
        assertTrue(gbnf.contains("com ::= char{1,${OutputGrammar.COMENTARIO_MAX_CHARS}}"))
        val schema = Json.parseToJsonElement(OutputGrammar.jsonSchema(e)).jsonObject
        val pasos = schema["properties"]!!.jsonObject["pasos"]!!.jsonObject
        assertEquals("3", pasos["minItems"].toString())
        assertEquals("3", pasos["maxItems"].toString())
    }

    // ---------------------------------------------------------------- Ejercicios resolubles
    /** Los 15 ejercicios de T0/T2 corresponden a los 15 ítems de la v7; los de la v9 solo se usan en el benchmark. */
    @Test fun everyV7PromptHasOneSolvableExercise() {
        assertEquals(prompts.take(15).map { it.id }, exercises.map { it.id })
    }

    @Test fun exercisesHaveOneCorrectOptionAndDiagnosedDistractors() {
        exercises.forEach { ex ->
            val options = ex.artifact.payload.rubric!!.options
            assertEquals(ex.id, 1, options.count { it.isCorrect })
            assertEquals(ex.id, options.size, options.map { it.text }.toSet().size)
            options.filter { !it.isCorrect }.forEach {
                assertTrue("${ex.id}/${it.optionId}", !it.misconceptionType.isNullOrBlank() && !it.errorSummary.isNullOrBlank())
            }
            assertTrue(ex.id, ex.artifact.payload.hints.isNotEmpty())
        }
    }

    @Test fun exerciseTemplatesCoverEveryCategoryWithoutRawPlaceholders() {
        exercises.forEach { ex ->
            assertEquals(ex.id, FeedbackCategory.entries.toSet(), ex.templates.map { it.category }.toSet())
            val vars = ex.artifact.payload.feedbackVariables + ("student_error" to "un detalle")
            listOf("rule", "guiding_question", "concept").forEach { assertTrue("${ex.id} sin $it", vars[it].orEmpty().isNotBlank()) }
            ex.templates.forEach { t -> assertFalse("${ex.id}/${t.templateId}", renderTemplate(t.rawText, vars).contains("{")) }
        }
    }

    // ---------------------------------------------------------------- Esquema del CSV
    @Test fun csvStartsWithTheLlmBenchCollectorColumns() {
        val llmBench = "run_id,device_id,modalidad,gama,chipset,ram_total_mb,so_version,modelo,parametros,cuantizacion," +
            "categoria_prompt,nivel_dificultad,prompt_id,version_prompt,turno_numero,timestamp_inicio," +
            "timestamp_primer_token,timestamp_fin,ttft_ms,tokens_generados,tokens_por_segundo,ram_pico_mb," +
            "bateria_pct_inicio,bateria_pct_fin,bateria_corriente_ua,estado_termico_android,temp_carcasa_c," +
            "respuesta_generada,ground_truth,es_warmup,timestamp_exportacion"
        assertTrue(RunRecord.CSV_HEADER.startsWith("$llmBench,"))
        assertEquals(31, RunRecord.LLMBENCH_COLUMNS.size)
    }

    @Test fun csvRowHasOneFieldPerColumnAndEscapesText() {
        val record = RunRecord(
            runId = "r", deviceId = "d", modalidad = "real", gama = "mid-range", chipset = "MT6785", ramTotalMb = 7651,
            soVersion = "Android 12 (API 31)", modelo = "Gemma 4 E2B", parametros = "2B", cuantizacion = "INT4",
            categoriaPrompt = "corta", nivelDificultad = 1, promptId = "corta_racionales_decimal",
            versionPrompt = PromptBank.VERSION_PROMPT, turnoNumero = 1, timestampInicio = 1, timestampPrimerToken = 2,
            timestampFin = 3, ttftMs = 1, tokensGenerados = 4, tokensPorSegundo = 2.0, ramPicoMb = 2100,
            bateriaPctInicio = 100, bateriaPctFin = 99, bateriaCorrienteUa = null, estadoTermicoAndroid = "NONE",
            respuestaGenerada = "{\"veredicto\": \"correcto\"},\nfin", groundTruth = "Correcta.", esWarmup = false,
            timestampExportacion = 4,
        )
        val row = record.toCsvRow()
        assertTrue(row.contains("\"{\"\"veredicto\"\": \"\"correcto\"\"},\nfin\""))
        assertEquals(RunRecord.CSV_HEADER.split(",").size, parseCsvLine(row).size)
    }

    @Test fun seedBaseShiftsTheRepetitionSeeds() {
        try {
            assertEquals(42, Seeds.forRepetition(1))
            assertEquals(43, Seeds.forRepetition(2))
            Seeds.base = 100
            assertEquals(100, Seeds.forRepetition(1))
            assertEquals(101, Seeds.forRepetition(2))
        } finally {
            Seeds.base = Seeds.BASE
        }
    }

    @Test fun batteryTemperatureColumnHasOneDecimal() {
        // Fue la última columna hasta el 2026-11-21; las de VR5 se agregan después para no mover las anteriores.
        val header = RunRecord.CSV_HEADER.split(",")
        val col = header.indexOf("temp_bateria_c")
        assertEquals(listOf("temp_bateria_c", "posicion_caso", "conmutacion_plantilla_ms"), RunRecord.EXTRA_COLUMNS.takeLast(3))
        val record = RunRecord(
            runId = "r", deviceId = "d", modalidad = "real", gama = "mid-range", chipset = "MT6785", ramTotalMb = 7651,
            soVersion = "Android 12 (API 31)", modelo = "m", parametros = "2B", cuantizacion = "Q2", categoriaPrompt = "corta",
            nivelDificultad = 1, promptId = "p", versionPrompt = "v", turnoNumero = 1, timestampInicio = 1,
            timestampPrimerToken = null, timestampFin = 2, ttftMs = null, tokensGenerados = 0, tokensPorSegundo = 0.0,
            ramPicoMb = 0, bateriaPctInicio = null, bateriaPctFin = null, bateriaCorrienteUa = null,
            estadoTermicoAndroid = "NONE", respuestaGenerada = "", groundTruth = "", esWarmup = false, timestampExportacion = 3,
        )
        assertEquals("", parseCsvLine(record.toCsvRow())[col])
        assertEquals("29.4", parseCsvLine(record.copy(tempBateriaC = 29.4).toCsvRow())[col])
        // VR5: posición del caso y conmutación a plantilla, vacías si no aplican.
        val vr5 = parseCsvLine(record.copy(posicionCaso = 7, conmutacionPlantillaMs = 3).toCsvRow())
        assertEquals("7", vr5[header.indexOf("posicion_caso")])
        assertEquals("3", vr5[header.indexOf("conmutacion_plantilla_ms")])
        assertEquals("", parseCsvLine(record.toCsvRow())[header.indexOf("posicion_caso")])
    }

    @Test fun caseOrderIsAReproduciblePermutationPerSession() {
        val cases = (1..45).toList()
        val s42 = CaseOrder.of(cases, 42)
        assertEquals(s42, CaseOrder.of(cases, 42))
        assertEquals(cases, s42.sorted())
        assertTrue(s42 != cases)
        assertTrue(CaseOrder.of(cases, 28617) != s42)
        assertEquals(cases, CaseOrder.of(cases, 42, random = false))
    }

    @Test fun cooldownTargetWithoutThermalStatusIsStartPlusOneDegree() {
        assertEquals(30.1, ThermalReader.batteryTargetC(29.1)!!, 1e-9)
        assertEquals(null, ThermalReader.batteryTargetC(null))
    }

    // ---------------------------------------------------------------- Veredicto (formato v5)
    @Test fun strictJsonIsRecognized() {
        val r = VerdictParser.parse("""{"pasos":[{"calc":"7 ÷ 8","ok":true},{"calc":"0.875","ok":true}],"comentario":"Dividiste bien.","veredicto":"correcto"}""")
        assertTrue(r.strictJsonValid)
        assertEquals("correcto", r.verdict)
    }

    @Test fun v4JsonIsNotStrictButVerdictIsRead() {
        val r = VerdictParser.parse(
            """{"pasos_verificados":[{"paso":1,"calculo_propio":"0.875","correcto":true}],"resultado_correcto":"0.875","comentario":"ok","veredicto":"correcto"}"""
        )
        assertFalse(r.strictJsonValid)
        assertEquals("correcto", r.verdict)
    }

    @Test fun fencedJsonIsNotStrictButVerdictIsRead() {
        val r = VerdictParser.parse("```json\n{\"pasos\":[{\"calc\":\"x\",\"ok\":false}],\"comentario\":\"c\",\"veredicto\":\"parcialmente_correcto\"}\n```")
        assertFalse(r.strictJsonValid)
        assertEquals("parcialmente_correcto", r.verdict)
    }

    @Test fun proseHasNoVerdict() {
        val r = VerdictParser.parse("Tu procedimiento es correcto.")
        assertFalse(r.strictJsonValid)
        assertEquals("", r.verdict)
    }

    /** Separador CSV mínimo (RFC 4180) para contar campos en la prueba. */
    private fun parseCsvLine(line: String): List<String> {
        val fields = mutableListOf<String>()
        val sb = StringBuilder()
        var quoted = false
        var i = 0
        while (i < line.length) {
            val c = line[i]
            when {
                quoted && c == '"' && i + 1 < line.length && line[i + 1] == '"' -> { sb.append('"'); i++ }
                c == '"' -> quoted = !quoted
                c == ',' && !quoted -> { fields += sb.toString(); sb.clear() }
                else -> sb.append(c)
            }
            i++
        }
        fields += sb.toString()
        return fields
    }
}
