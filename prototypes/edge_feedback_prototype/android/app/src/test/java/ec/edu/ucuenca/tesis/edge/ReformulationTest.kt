package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.StaticFeedbackTemplate
import ec.edu.ucuenca.tesis.edge.feedback.ReformulationGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import ec.edu.ucuenca.tesis.edge.feedback.TemplateReformulationRequest
import ec.edu.ucuenca.tesis.edge.feedback.renderTemplate
import ec.edu.ucuenca.tesis.edge.feedback.selectTemplate
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Tarea T2 (VR9, ADR-017): contrato, turno, grammar y guardrails de la reformulación. */
class ReformulationTest {

    private val exercises = ExerciseBank.parse(
        File("src/main/assets/ejercicios_prueba.json").readText(),
        PromptBank.parse(File("src/main/assets/${PromptBank.ASSET}").readText()),
    )

    private val vars = mapOf(
        "rule" to "una fracción a/b equivale a la división de a entre b",
        "guiding_question" to "dividir 7 entre 8 paso a paso",
        "student_error" to "escribiste juntas las cifras del numerador y del denominador en lugar de dividir",
        "concept" to "la conversión de fracciones a decimales",
    )
    private val template = "Revisemos algo: {student_error}. Recuerda que {rule}. ¿Qué obtienes si intentas {guiding_question}?"
    private val request = TemplateReformulationRequest("tpl_mis", template, vars, attemptNumber = 1, targetTone = TargetTone.ENCOURAGING)
    private val good = "Fíjate bien: escribiste juntas las cifras en lugar de dividir. Recuerda que una fracción equivale a la " +
        "división del numerador entre el denominador. ¿Qué obtienes si divides 7 entre 8 paso a paso?"

    private fun check(text: String, forbidden: String? = "0.875") =
        ReformulationGuardrails.validate(text, vars, request.interpolated, forbidden)

    // ------------------------------------------------------------------ contrato y turno

    @Test fun `los valores por defecto son los del contrato con el presupuesto de ADR-017`() {
        assertEquals(50, request.maxTokens)
        assertEquals(0.2, request.temperature, 0.0)
        assertEquals(8_000L, request.timeoutMs)
        assertEquals("APPLY", request.bloomLevel)
    }

    @Test(expected = IllegalArgumentException::class)
    fun `max_tokens no supera el tope del contrato`() { request.copy(maxTokens = 76) }

    @Test(expected = IllegalArgumentException::class)
    fun `la temperatura no supera el tope del contrato`() { request.copy(temperature = 0.5) }

    @Test(expected = IllegalArgumentException::class)
    fun `el intento empieza en 1`() { request.copy(attemptNumber = 0) }

    @Test fun `el turno rotula el mensaje interpolado, el tono y el intento, sin repetir la regla`() {
        assertEquals(
            "Mensaje del docente: Revisemos algo: escribiste juntas las cifras del numerador y del denominador en lugar de " +
                "dividir. Recuerda que una fracción a/b equivale a la división de a entre b. ¿Qué obtienes si intentas " +
                "dividir 7 entre 8 paso a paso?\n" +
                "Tono: cálido y motivador, que reconozca el esfuerzo\n" +
                "Intento: 1",
            request.turn,
        )
    }

    @Test fun `ante una respuesta incorrecta el turno pide corregir sin reconocer el esfuerzo`() {
        val turn = request.copy(isCorrect = false).turn
        assertTrue(turn, turn.contains("Tono: cálido, que anime a revisar el error e intentarlo de nuevo"))
        assertFalse(turn, turn.contains("reconozca el esfuerzo"))
        assertEquals(TargetTone.SOCRATIC_CHALLENGE.description, TargetTone.SOCRATIC_CHALLENGE.descriptionFor(false))
        assertEquals(TargetTone.DIRECT_GUIDANCE.description, TargetTone.DIRECT_GUIDANCE.descriptionFor(false))
    }

    @Test fun `el tono depende de la categoría y del intento`() {
        assertEquals(TargetTone.ENCOURAGING, TargetTone.of(FeedbackCategory.MISCONCEPTION_REMEDIATION, 1))
        assertEquals(TargetTone.SOCRATIC_CHALLENGE, TargetTone.of(FeedbackCategory.SOCRATIC_HINT, 2))
        assertEquals(TargetTone.DIRECT_GUIDANCE, TargetTone.of(FeedbackCategory.SOCRATIC_HINT, 3))
    }

    @Test fun `la instrucción es una sola y pide la longitud acordada`() {
        assertTrue(PromptBank.INSTRUCCION_REFORMULACION.contains("15 a 35 palabras"))
        assertEquals("t2_reformulacion_v4", PromptBank.VERSION_REFORMULACION)
        // VR3: el texto congelado es el mismo de t2_reformulacion_v4_borrador (aprobado el 2026-11-13).
        val sha = java.security.MessageDigest.getInstance("SHA-256")
            .digest(PromptBank.INSTRUCCION_REFORMULACION.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
        assertEquals(PromptBank.SHA256_INSTRUCCION_REFORMULACION, sha)
        assertEquals(PromptBank.INSTRUCCION_REFORMULACION, PromptBank.instruccionReformulacion)
        assertEquals(PromptBank.VERSION_REFORMULACION, PromptBank.versionReformulacion)
        assertFalse(PromptBank.INSTRUCCION_REFORMULACION.contains("fallaste"))
        assertFalse(PromptBank.INSTRUCCION_REFORMULACION.contains("Termina con"))
        assertEquals(0.2, LocalSlmEngine.REFORMULATION_SAMPLING.temperature, 0.0)
    }

    // ------------------------------------------------------------------ gramática

    @Test fun `la gramática admite texto plano y rechaza Markdown, LaTeX y llaves`() {
        val regex = Regex(OutputGrammar.forReformulation().regex)
        assertTrue(regex.matches(good))
        listOf("Vale \$12\$.", "**Bien**.", "Usa {rule}.", "Mira [esto].", "Línea\nnueva.", "Dice \"hola\".").forEach {
            assertFalse(it, regex.matches(it))
        }
        assertFalse(regex.matches("a".repeat(OutputGrammar.REFORMULACION_MAX_CHARS + 1)))
        assertTrue(OutputGrammar.forReformulation().gbnf.startsWith("root ::= char{1,${OutputGrammar.REFORMULACION_MAX_CHARS}}"))
    }

    // ------------------------------------------------------------------ guardrails

    @Test fun `una reformulación fiel pasa los guardrails`() {
        val r = check(good)
        assertTrue(r.reason, r.passed)
        assertNull(r.rule)
    }

    @Test fun `R-GD01 rechaza textos fuera de 15 a 40 palabras`() {
        assertEquals("R-GD01", check("Recuerda que una fracción equivale a una división.").rule)
        assertEquals("R-GD01", check(good + " " + "Sigue intentándolo con calma y revisa cada paso del ejercicio.".repeat(2)).rule)
    }

    @Test fun `R-GD03 rechaza LaTeX, prefijos y frases de asistente`() {
        assertEquals("R-GD03", check(good.replace("7 entre 8", "\$7\$ entre \$8\$")).rule)
        assertEquals("R-GD03", check("Comentario: $good").rule)
        assertEquals("R-GD03", check("Como modelo de lenguaje te digo: $good").rule)
    }

    @Test fun `R-GD03 rechaza felicitar en la primera oración de un intento incorrecto`() {
        fun incorrecto(text: String) = ReformulationGuardrails.validate(text, vars, request.interpolated, "0.875", incorrectAttempt = true)
        listOf("¡Buen trabajo! ", "¡Excelente trabajo! ", "¡Muy bien! ", "¡Felicidades! ", "¡Qué bien que sigues avanzando! ", "Tu trabajo es excelente. ").forEach {
            assertEquals(it, "R-GD03", incorrecto(it + good).rule)
        }
        assertTrue(incorrecto(good).passed)
    }

    @Test fun `R-GD03 admite felicitar en un acierto y frases de elogio después de la primera oración`() {
        assertTrue(check("¡Excelente! $good").passed)
        val fraseFinal = good.removeSuffix("?") + ", y revisa muy bien el resultado?"
        val r = ReformulationGuardrails.validate(fraseFinal, vars, request.interpolated, "0.875", incorrectAttempt = true)
        assertTrue(r.reason, r.passed)
    }

    @Test fun `R-GD04 rechaza un texto cortado sin punto final`() {
        assertEquals("R-GD04", check(good.removeSuffix("?") + " y luego").rule)
    }

    @Test fun `R-GD02 exige un término clave de la regla`() {
        val sinRegla = "Fíjate bien: escribiste juntas las cifras en lugar de hacer la operación. Piensa con calma qué " +
            "significa la barra entre los dos números. ¿Qué obtienes si lo intentas de nuevo paso a paso?"
        assertEquals("R-GD02", check(sinRegla).rule)
    }

    @Test fun `R-GD02b rechaza cifras que no están en la plantilla`() {
        assertEquals("R-GD02b", check(good.replace("7 entre 8", "7 entre 9")).rule)
    }

    @Test fun `R-GD05 rechaza la respuesta correcta en un intento incorrecto`() {
        val revela = good.replace("¿Qué obtienes si divides 7 entre 8 paso a paso?", "La respuesta es cero coma ochocientos setenta y cinco, o sea, 0.875.")
        // La cifra nueva salta antes (R-GD02b); sin cifras, el texto de la opción también se detecta.
        assertEquals("R-GD02b", check(revela).rule)
        val opcion = "cero coma ochocientos setenta y cinco"
        assertEquals("R-GD05", check(revela.replace(", o sea, 0.875.", "."), forbidden = opcion).rule)
        assertTrue(check(good, forbidden = null).passed)
    }

    @Test fun `limpia comillas y espacios antes de mostrar`() {
        assertEquals("Hola mundo.", ReformulationGuardrails.clean("  «Hola   mundo.»  "))
    }

    // ------------------------------------------------------------------ bundles del servidor (ADR-018)

    @Test fun `lee feedback_variables del servidor con claves nulas o sin el objeto`() {
        val json = ec.edu.ucuenca.tesis.edge.data.BundleJson
        val conNulos = json.decodeFromString(
            ec.edu.ucuenca.tesis.edge.data.ArtifactPayload.serializer(),
            """{"text_content": "Texto.", "feedback_variables": {"rule": "una regla", "guiding_question": null, "concept": ""}}""",
        )
        assertEquals(mapOf("rule" to "una regla"), conNulos.feedbackVariables)
        val sinObjeto = json.decodeFromString(
            ec.edu.ucuenca.tesis.edge.data.ArtifactPayload.serializer(),
            """{"text_content": "Texto.", "feedback_variables": null}""",
        )
        assertTrue(sinObjeto.feedbackVariables.isEmpty())
    }

    @Test fun `lee el camino generado con node-v5 y todas sus plantillas quedan completas`() {
        val file = File("src/test/resources/bundle_node_v5_smoke.json")
        val bundle = ec.edu.ucuenca.tesis.edge.data.BundleJson.decodeFromString(
            ec.edu.ucuenca.tesis.edge.data.LearningPathBundle.serializer(), file.readText(),
        )
        var checked = 0
        for (node in bundle.nodes) for (artifact in node.artifacts) {
            val payload = artifact.payload
            for (opt in payload.rubric?.options.orEmpty()) for (t in payload.templates) {
                val v = buildMap {
                    put("concept", node.title.lowercase())
                    putAll(payload.feedbackVariables)
                    if (!opt.isCorrect) opt.errorSummary?.let { put("student_error", it) }
                }
                if (opt.isCorrect && t.rawText.contains("{student_error}")) continue
                val text = TemplateReformulationRequest(t.templateId, t.rawText, v, 1, TargetTone.ENCOURAGING).interpolated
                assertFalse("${artifact.artifactId}/${t.templateId}: $text", text.contains("el paso anterior") || text.contains("{"))
                checked++
            }
        }
        assertTrue(checked > 0)
    }

    // ------------------------------------------------------------------ elección de la plantilla

    private val mis = StaticFeedbackTemplate("tpl_mis", FeedbackCategory.MISCONCEPTION_REMEDIATION, "Mira: {student_error}. Regla: {rule}.")
    private val enc = StaticFeedbackTemplate("tpl_enc", FeedbackCategory.GENERAL_ENCOURAGEMENT, "Vas bien con {concept}.")

    @Test fun `prefiere la plantilla del artefacto si tiene todos sus valores`() {
        val s = selectTemplate(FeedbackCategory.MISCONCEPTION_REMEDIATION, listOf(mis, enc), vars)
        assertEquals("tpl_mis", s.templateId)
        assertEquals(FeedbackCategory.MISCONCEPTION_REMEDIATION, s.category)
    }

    @Test fun `sin plantilla para la categoría usa la de seguridad si tiene los valores`() {
        val s = selectTemplate(FeedbackCategory.SOCRATIC_HINT, listOf(mis), vars)
        assertNull(s.templateId)
        assertEquals(FeedbackCategory.SOCRATIC_HINT, s.category)
    }

    @Test fun `si faltan valores pasa a la plantilla de ánimo del artefacto y luego a la de seguridad`() {
        val sinRegla = vars - "rule"
        val delArtefacto = selectTemplate(FeedbackCategory.MISCONCEPTION_REMEDIATION, listOf(mis, enc), sinRegla)
        assertEquals("tpl_enc", delArtefacto.templateId)
        assertEquals(FeedbackCategory.GENERAL_ENCOURAGEMENT, delArtefacto.category)
        val deSeguridad = selectTemplate(FeedbackCategory.MISCONCEPTION_REMEDIATION, listOf(mis), sinRegla)
        assertNull(deSeguridad.templateId)
        assertEquals(FeedbackCategory.GENERAL_ENCOURAGEMENT, deSeguridad.category)
        assertFalse(renderTemplate(deSeguridad.rawText, sinRegla).contains("el paso anterior"))
    }

    @Test fun `un acierto sin regla sigue siendo refuerzo y no ánimo`() {
        val s = selectTemplate(FeedbackCategory.CORRECT_REINFORCEMENT, emptyList(), mapOf("concept" to "las fracciones"))
        assertEquals(FeedbackCategory.CORRECT_REINFORCEMENT, s.category)
    }

    @Test fun `ninguna categoría deja texto de relleno con el camino generado por node-v5`() {
        val bundle = ec.edu.ucuenca.tesis.edge.data.BundleJson.decodeFromString(
            ec.edu.ucuenca.tesis.edge.data.LearningPathBundle.serializer(),
            File("src/test/resources/bundle_node_v5_smoke.json").readText(),
        )
        var checked = 0
        for (node in bundle.nodes) for (artifact in node.artifacts) {
            val payload = artifact.payload
            for (opt in payload.rubric?.options.orEmpty()) for (category in FeedbackCategory.entries) {
                val v = buildMap {
                    put("concept", node.title.lowercase())
                    putAll(payload.feedbackVariables)
                    put("student_error", opt.errorSummary ?: "acierto")
                }
                val text = renderTemplate(selectTemplate(category, payload.templates, v).rawText, v)
                assertFalse("${artifact.artifactId}/$category: $text", text.contains("el paso anterior"))
                checked++
            }
        }
        assertTrue(checked > 0)
    }

    @Test fun `en los 45 casos la plantilla elegida es siempre la de la categoría decidida`() {
        exercises.forEach { ex ->
            val v = ex.artifact.payload.feedbackVariables + mapOf("concept" to ex.title.lowercase(), "student_error" to "un detalle")
            FeedbackCategory.entries.forEach { category ->
                val s = selectTemplate(category, ex.templates, v)
                assertEquals(ex.id, category, s.category)
                assertTrue("${ex.id}/$category sin plantilla del banco", s.templateId != null)
            }
        }
    }

    // ------------------------------------------------------------------ los 45 casos de la app

    @Test fun `los 45 casos tienen regla y su plantilla no infringe los guardrails de contenido`() {
        val cases = exercises.flatMap { ex -> ex.artifact.payload.rubric!!.options.map { ex to it } }
        assertEquals(45, cases.size)
        cases.forEach { (ex, opt) ->
            val v = buildMap {
                put("concept", ex.title.lowercase())
                putAll(ex.artifact.payload.feedbackVariables)
                put("student_error", opt.errorSummary ?: "acierto")
            }
            val rule = v["rule"].orEmpty()
            assertTrue("${ex.id}: sin regla", rule.isNotBlank())
            assertTrue("${ex.id}: la regla no tiene términos clave", ReformulationGuardrails.ruleStems(rule).isNotEmpty())
            ex.templates.forEach { t ->
                val interpolated = TemplateReformulationRequest(t.templateId, t.rawText, v, 1, TargetTone.ENCOURAGING).interpolated
                val r = ReformulationGuardrails.validate(interpolated, v, interpolated, null)
                // La plantilla del docente puede salir de 15–40 palabras, pero nunca de las reglas de contenido.
                assertTrue("${ex.id}/${t.templateId}: ${r.rule} ${r.reason}", r.passed || r.rule == "R-GD01")
                if (t.category != FeedbackCategory.CORRECT_REINFORCEMENT) {
                    val w = ReformulationGuardrails.validate(interpolated, v, interpolated, null, incorrectAttempt = true)
                    assertTrue("${ex.id}/${t.templateId}: la plantilla felicita (${w.reason})", w.passed || w.rule == "R-GD01")
                }
            }
        }
    }
}
