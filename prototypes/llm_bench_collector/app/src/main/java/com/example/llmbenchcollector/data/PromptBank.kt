package com.example.llmbenchcollector.data

/**
 * Un ítem del banco de prompts (sección "Prompts" del documento).
 *
 * [turnos] tiene un solo elemento para las categorías de un turno, y dos
 * elementos para "multiturno". Desde la v5 el segundo turno se envía en una
 * conversación NUEVA que empieza con una línea "Contexto: …" en lugar del
 * historial (adaptación de MT-Bench que reduce el prefill: el modelo no
 * paga por procesar un turno que solo tendría que ignorar).
 *
 * [groundTruth] es la etiqueta de verificación humana. El documento es
 * explícito: "esta etiqueta NO se envía al modelo, es solo para la
 * evaluación posterior". Por eso NUNCA debe pasarse como parte del prompt
 * en BenchmarkRunner; solo se exporta como columna adicional para que el
 * modelo juez (Paso 10 del protocolo) pueda calificar contra ella.
 */
data class PromptItem(
    val id: String,
    val categoria: String,
    val nivel: Int,
    val turnos: List<String>,
    val groundTruth: String,
    // Una por turno ("pasos:n" o "preguntas:n"): define la gramática de la
    // salida (inference/OutputGrammar). Vacía = texto libre (warm-up).
    val estructuras: List<String> = emptyList()
)

object PromptBank {

    const val CAT_CORTA = "corta"
    const val CAT_MEDIA = "media"
    const val CAT_EXTENSA = "extensa"
    const val CAT_RAZONAMIENTO = "razonamiento"
    const val CAT_MULTITURNO = "multiturno"

    /**
     * Identificador de QUÉ versión de [INSTRUCCION_SISTEMA] generó cada fila
     * exportada (columna "version_prompt" en [com.example.llmbenchcollector.data.RunRecord],
     * ver ese archivo). Súbelo cada vez que cambies el texto de
     * [INSTRUCCION_SISTEMA] para una nueva recolección, así al consolidar
     * archivos de varias corridas se puede filtrar/separar por versión en
     * vez de mezclar sin etiqueta datos de prompts distintos (ver nota sobre
     * comparabilidad más abajo).
     *
     * Historial:
     *  - "v1_prosa_libre": primer conjunto recolectado, respuesta en texto
     *    libre, sin veredicto estructurado.
     *  - "v2_json_pasos_antes_veredicto": JSON con "pasos_verificados" antes
     *    que "veredicto".
     *  - "v3_calculo_propio_por_paso": "calculo_propio" antes de "correcto"
     *    en cada paso (ver comentario abajo).
     *  - "v4_desarrollo_compacto": desarrollo del estudiante en pasos
     *    numerados con una instrucción del tamaño de la v2.
     *  - "v5_gramatica_respuesta_dada": respuesta correcta en la entrada y
     *    formato impuesto por gramática (Banco_Prompts_Retroalimentacion_v5.xlsx).
     *  - "v6_prompt_unico_calculo_correcto": mismo texto que el prototipo,
     *    donde además es el único system prompt (banco, pruebas y flujo de
     *    la app).
     *  - "v7_pasos_agrupados_respuesta_final": Banco_Prompts_Retroalimentacion_v7.xlsx.
     *  - "v9_formas_equivalentes_sin_ejemplo": versión actual (ver comentario
     *    abajo, Banco_Prompts_Retroalimentacion_v9.xlsx). "v8_…" fue una
     *    corrida diagnóstica del prototipo (F21) y no se reutiliza.
     */
    const val VERSION_PROMPT = "v9_formas_equivalentes_sin_ejemplo"

    /**
     * Prefijo de instrucción común: el caso de uso es retroalimentación, no
     * resolver el ejercicio desde cero (ver sección "Prompts").
     *
     * CAMBIO respecto al primer conjunto de datos recolectado: ahora se pide
     * salida en JSON con "pasos_verificados" ANTES que "veredicto" (y no al
     * revés, ni en prosa libre). La razón no es solo de formato: un LLM
     * genera un JSON token por token en el orden en que aparecen las claves,
     * así que forzar "pasos_verificados" primero obliga al modelo a dejar
     * por escrito la verificación paso a paso antes de que le sea posible
     * emitir el campo "veredicto" — el veredicto queda condicionado por los
     * pasos ya verificados, en vez de ser un juicio apresurado que el modelo
     * suelta de entrada (a veces contradicho por su propia explicación
     * posterior, el problema que se quiere evitar con este cambio).
     *
     * Nota para el análisis posterior: al pedir JSON en vez de prosa libre,
     * TTFT/tokens/s de esta corrida no son directamente comparables con los
     * de un conjunto de datos recolectado con el prompt anterior (hay texto
     * de formato "{", "}", comillas, claves... de por medio) — si vas a
     * comparar ambos conjuntos, documenta este cambio de prompt como una
     * variable distinta, no como la misma condición.
     *
     * CAMBIO v2 → v3 (corrida v2 con Gemma 4 E2B: 55.6 % de veredictos
     * correctos y 66.7 % de JSON válido; detalle en la hoja "Cambios v2 → v3"
     * de Banco_Prompts_Retroalimentacion_v3.xlsx). Se aplica el mismo
     * principio de orden de claves dentro de cada paso: "calculo_propio" va
     * ANTES de "correcto", así el modelo rehace la operación antes de juzgarla
     * (en v2 marcaba true un paso y en el comentario describía su error). Se
     * agregan: "paso" como copia literal (inventaba pasos), un criterio
     * explícito para cada veredicto (abusaba de "parcialmente_correcto"),
     * "resultado_correcto" antes del veredicto, texto plano sin LaTeX (los
     * escapes \sqrt, \pi... rompían el JSON) y una regla para el segundo turno
     * de los multiturno. TTFT/tokens/s tampoco son comparables con v2: la
     * instrucción es más larga y la salida tiene un campo más por paso.
     *
     * CAMBIO v3 → v4 (hoja "Cambios v3 → v4" de
     * Banco_Prompts_Retroalimentacion_v4.xlsx). La v3 alargaba instrucción y
     * salida y podía cerrar la app en el prototipo. La v4 vuelve al tamaño de
     * la v2 (1 069 caracteres) sin perder el cálculo propio: cada turno trae
     * el desarrollo del estudiante en pasos numerados, "paso" es el número
     * (no una transcripción) y hay un solo "comentario" al final. Además la
     * salida se acota a LlmEngineWrapper.MAX_OUTPUT_TOKENS por turno.
     *
     * CAMBIO v4 → v5 (hoja "Cambios v4 → v5" de
     * Banco_Prompts_Retroalimentacion_v5.xlsx), para usar menos el modelo:
     * la respuesta correcta va en la entrada (se quita "resultado_correcto"),
     * el modelo se detiene en el primer paso incorrecto, "calc" y
     * "comentario" tienen un máximo de palabras, y el formato lo impone una
     * gramática por turno (inference/OutputGrammar) en vez de instrucciones,
     * por eso la instrucción quedó en 596 caracteres. Las claves se acortan
     * ("pasos", "calc", "ok"), el turno 2 de los multiturno va en una
     * conversación nueva con una línea de contexto y llama.cpp reutiliza el
     * prompt de sistema desde la caché.
     *
     * CAMBIO v5 → v6: un único system prompt en el prototipo (la app también
     * verifica la respuesta del estudiante con este texto, en vez de
     * reformular plantillas). Sube los límites ("calc" 12 → 20 palabras y
     * "comentario" 25 → 40; la gramática pasa a 140 y 300 caracteres) y, si
     * hay un error, pide el paso, el tipo de error y el cálculo correcto de
     * ese paso: "calc" pasa de "solo tu resultado" a "tu cálculo del paso con
     * su resultado". La salida máxima sube a 512 tokens. TTFT/tokens/s no
     * son comparables con la v5: la salida es más larga.
     *
     * CAMBIO v6 → v7 (hoja "Cambios v6 → v7" de
     * Banco_Prompts_Retroalimentacion_v7.xlsx): los desarrollos por pasos
     * agrupan las operaciones triviales (máximo 3 pasos) y terminan en la
     * línea "Respuesta: …", que es el último elemento de "pasos". La
     * instrucción menciona esa línea y pide que el comentario diga primero
     * el paso y qué hizo mal el estudiante, y luego la forma correcta, con
     * un ejemplo que no está en el banco, y una frase breve si no hay
     * errores (870 caracteres; v6: 657). El modelo ya no escribe el
     * veredicto: OutputGrammar.completeVerdict lo agrega a partir de los
     * "ok" (es el mismo que imponía la gramática; 7 a 10 tokens menos). Los
     * topes de la gramática suben a 240 y 500 caracteres (antes cortaban
     * frases a la mitad), la salida a 768 tokens y el contexto a 1536.
     * llama.cpp guarda además en caché el enunciado de los últimos
     * ejercicios (llama_jni.cpp).
     * Además cada repetición usa su
     * propia semilla (columna "semilla"): con la semilla fija las
     * repeticiones eran idénticas, y Gemma pasa de su muestreo por defecto
     * al recomendado (temperatura 1.0, top-k 64, top-p 0.95). No comparable
     * con la v6: cambian los turnos, el número de pasos y el muestreo.
     *
     * CAMBIO v7 → v9 (hoja "Cambios v7 → v9" de
     * Banco_Prompts_Retroalimentacion_v9.xlsx): sin el ejemplo de fracciones
     * (se filtraba a otros ejercicios); "calc" pide la operación propia del
     * modelo, máximo 15 palabras (copiaba la del estudiante); se aceptan
     * formas equivalentes y métodos válidos salvo que el ejercicio pida una
     * forma; idioma explícito. 770 caracteres (v7: 870). El banco pasa de 15
     * a 30 ítems. No comparable con la v7, salvo el subconjunto de los 15
     * ítems originales.
     */
    private const val INSTRUCCION_SISTEMA =
        "Verificas tareas de matemáticas de colegio. Recibes el ejercicio, su respuesta correcta y el desarrollo del estudiante. Responde siempre en español.\n" +
            "Revisa en orden cada paso numerado (la línea \"Respuesta\" es el último) o cada pregunta (a, b, c).\n" +
            "- \"calc\": haz tú la operación del paso y escribe su resultado correcto, máximo 15 palabras.\n" +
            "- \"ok\": true si el estudiante obtuvo ese resultado o uno equivalente; acepta otros métodos válidos, salvo que el ejercicio pida una forma.\n" +
            "Detente en el primer paso incorrecto. Las preguntas se revisan todas.\n" +
            "- \"comentario\": máximo 40 palabras. Si hay un error, di en qué paso está, qué hizo mal el estudiante y la forma correcta. Si no hay errores, una frase breve.\n" +
            "Formato: {\"pasos\":[{\"calc\":\"...\",\"ok\":true}],\"comentario\":\"...\"}"

    /**
     * Los 30 ítems de Banco_Prompts_Retroalimentacion_v9.xlsx (hoja "Banco de Prompts"), copiados tal
     * cual y en el mismo orden: son los mismos que usa el prototipo (assets/banco_prompts_retroalimentacion.json),
     * para que las métricas de ambas apps sean comparables. Los 15 primeros son los de la v7; los 15 de la v9
     * rompen los atajos de comparar la respuesta final. Cada turno trae el enunciado, la respuesta correcta y
     * el desarrollo del estudiante en pasos numerados ("1) ...") que terminan en su respuesta final
     * ("Respuesta: ...", último elemento de pasos:n desde la v7), o en preguntas ("a) ..."); el turno 2 de
     * los multiturno empieza con una línea "Contexto: ...". Signo menos: guion ASCII (-).
     */
    val items: List<PromptItem> = listOf(
        // 1. Retroalimentación puntual / corta (10-40 tokens de tarea)
        PromptItem(
            id = "corta_racionales_decimal",
            categoria = CAT_CORTA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: escribe 7/8 como número decimal.\nRespuesta correcta: 0.875\nDesarrollo del estudiante:\n1) 7/8 = 7 ÷ 8\nRespuesta: 0.875"
            ),
            groundTruth = "Correcta (7 ÷ 8 = 0.875).",
            estructuras = listOf("pasos:2")
        ),
        PromptItem(
            id = "corta_propiedad_distributiva",
            categoria = CAT_CORTA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: calcula 3 × (2/5 + 1/4) aplicando la propiedad distributiva.\nRespuesta correcta: 39/20 = 1.95\nDesarrollo del estudiante:\n1) 3 × (2/5 + 1/4) = 3 × 2/5 + 1/4\n2) 6/5 + 1/4 = 24/20 + 5/20\nRespuesta: 29/20"
            ),
            groundTruth = "Con error en el paso 1: la distributiva exige multiplicar por 3 ambos términos (3 × 1/4 = 3/4); el resultado correcto es 6/5 + 3/4 = 39/20 = 1.95.",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "corta_notacion_cientifica",
            categoria = CAT_CORTA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: escribe 0.000452 en notación científica.\nRespuesta correcta: 4.52 × 10⁻⁴\nDesarrollo del estudiante:\n1) muevo el punto decimal hasta después del 4: 4.52\n2) el punto decimal se movió 3 lugares a la derecha, exponente -3\nRespuesta: 4.52 × 10⁻³"
            ),
            groundTruth = "Con error en el paso 2: el punto decimal se mueve 4 lugares, así que el exponente es -4 (4.52 × 10⁻⁴).",
            estructuras = listOf("pasos:3")
        ),

        // 2. Retroalimentación de instrucción media (100-200 tokens de tarea)
        PromptItem(
            id = "media_funcion_lineal",
            categoria = CAT_MEDIA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: halla la ecuación de la recta que pasa por (1, 3) y (3, 7).\nRespuesta correcta: y = 2x + 1\nDesarrollo del estudiante:\n1) m = (7 - 3)/(3 - 1) = 2\n2) y - 3 = 2(x - 1) → y - 3 = 2x - 2\nRespuesta: y = 2x + 1"
            ),
            groundTruth = "Correcta (verificable con el otro punto: y = 2(3) + 1 = 7).",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "media_semejanza_thales",
            categoria = CAT_MEDIA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: un triángulo tiene lados de 5, 7 y 9 cm. En uno semejante, el lado que corresponde al de 5 cm mide 8 cm. Halla a) el lado que corresponde al de 7 cm; b) el que corresponde al de 9 cm.\nRespuesta correcta: a) 11.2 cm; b) 14.4 cm\nDesarrollo del estudiante:\na) razón = 8/5 = 1.6; 7 × 1.6 = 10.2 cm\nb) 9 × 1.6 = 14.4 cm"
            ),
            groundTruth = "Con error parcial en la pregunta a): 7 × 1.6 = 11.2 cm, no 10.2 cm. La razón y la pregunta b) están bien.",
            estructuras = listOf("preguntas:2")
        ),
        PromptItem(
            id = "media_inecuaciones",
            categoria = CAT_MEDIA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: resuelve -2x + 5 > 11.\nRespuesta correcta: x < -3\nDesarrollo del estudiante:\n1) -2x > 11 - 5 → -2x > 6\n2) x > 6/(-2)\nRespuesta: x > -3"
            ),
            groundTruth = "Con error en el paso 2: al dividir entre un número negativo la desigualdad se invierte (x < -3).",
            estructuras = listOf("pasos:3")
        ),

        // 3. Retroalimentación extensa (salida objetivo > 500 tokens)
        PromptItem(
            id = "extensa_medidas_tendencia_central",
            categoria = CAT_EXTENSA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: las notas de 10 estudiantes son 7, 8, 6, 9, 7, 5, 8, 7, 10, 6. Calcula a) la media; b) la mediana; c) la moda.\nRespuesta correcta: a) 7.3; b) 7; c) 7\nDesarrollo del estudiante:\na) suma = 73; media = 73/10 = 7.3\nb) ordenados: 5, 6, 6, 7, 7, 7, 8, 8, 9, 10; mediana = (7 + 7)/2 = 7\nc) moda = 7 (aparece 3 veces)"
            ),
            groundTruth = "Correcta (media 7.3, mediana 7, moda 7).",
            estructuras = listOf("preguntas:3")
        ),
        PromptItem(
            id = "extensa_volumen_solidos",
            categoria = CAT_EXTENSA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: una figura está formada por un prisma de 10 × 6 × 4 cm y un cilindro de radio 3 cm y altura 5 cm. Calcula el volumen total.\nRespuesta correcta: ≈ 381.37 cm³\nDesarrollo del estudiante:\n1) V prisma = 10 × 6 × 4 = 240 cm³\n2) V cilindro = π × 3² × 5 ≈ 141.37 cm³\nRespuesta: V total = 240 + 141.37 = 381.37 cm³"
            ),
            groundTruth = "Correcta (prisma 240 cm³, cilindro ≈ 141.37 cm³, total ≈ 381.37 cm³).",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "extensa_probabilidad_combinatoria",
            categoria = CAT_EXTENSA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: una caja tiene 5 bolas rojas y 3 azules. Se sacan 3 sin reemplazo. ¿Cuál es la probabilidad de que las 3 sean rojas?\nRespuesta correcta: C(5,3)/C(8,3) = 10/56 ≈ 17.86 %\nDesarrollo del estudiante:\n1) casos totales: P(8,3) = 336\n2) casos favorables: C(5,3) = 10\nRespuesta: P = 10/336 ≈ 2.98 %"
            ),
            groundTruth = "Con error en los pasos 1 y 2: los casos totales se contaron con orden, P(8,3), y los favorables sin orden, C(5,3); ambos deben contarse igual: C(5,3)/C(8,3) = 10/56 o P(5,3)/P(8,3) = 60/336 ≈ 17.86 %.",
            estructuras = listOf("pasos:3")
        ),

        // 4. Retroalimentación de razonamiento paso a paso (verificación estilo GSM8K)
        PromptItem(
            id = "razonamiento_pitagoras",
            categoria = CAT_RAZONAMIENTO,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: una escalera de 13 m está apoyada en una pared y su base está a 5 m de la pared. ¿A qué altura llega?\nRespuesta correcta: 12 m\nDesarrollo del estudiante:\n1) altura² + 5² = 13²\n2) altura² = 169 - 25 = 144 → altura = √144\nRespuesta: 12 m"
            ),
            groundTruth = "Correcta (5-12-13 es un triple pitagórico).",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "razonamiento_sistema_ecuaciones",
            categoria = CAT_RAZONAMIENTO,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: en un parqueadero hay 25 vehículos entre carros y motos, y 80 llantas. ¿Cuántos carros y motos hay?\nRespuesta correcta: 15 carros y 10 motos\nDesarrollo del estudiante:\n1) x + y = 25; 4x + 2y = 80 → y = 25 - x\n2) 4x + 2(25 - x) = 80 → 4x + 50 - 2x = 80 → 6x + 50 = 80\n3) 6x = 30 → x = 5; y = 25 - 5 = 20\nRespuesta: 5 carros y 20 motos"
            ),
            groundTruth = "Con error en el paso 2: 4x - 2x = 2x, no 6x (2x + 50 = 80, x = 15); son 15 carros y 10 motos.",
            estructuras = listOf("pasos:4")
        ),
        PromptItem(
            id = "razonamiento_presupuesto",
            categoria = CAT_RAZONAMIENTO,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: reparte \$120 entre transporte, comida y ahorro en la proporción 2:5:3. Halla a) transporte; b) comida; c) ahorro.\nRespuesta correcta: a) \$24; b) \$60; c) \$36\nDesarrollo del estudiante:\na) partes = 2 + 5 + 3 = 10; 120 × 2/10 = 24\nb) 120 × 5/10 = 60\nc) 120 × 3/10 = 36"
            ),
            groundTruth = "Correcta.",
            estructuras = listOf("preguntas:3")
        ),

        // 5. Retroalimentación multi-turno (adaptación de MT-Bench, 2 turnos)
        PromptItem(
            id = "multiturno_funcion_cuadratica",
            categoria = CAT_MULTITURNO,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: analiza f(x) = x² - 4: a) dominio; b) recorrido; c) paridad.\nRespuesta correcta: a) ℝ; b) [-4, +∞); c) par\nDesarrollo del estudiante:\na) dominio = ℝ (es un polinomio)\nb) vértice (0, -4) y abre hacia arriba: recorrido = [-4, +∞)\nc) f(-x) = (-x)² - 4 = x² - 4 = f(x): par",
                "Contexto: antes verificó correctamente que f(x) = x² - 4 es par.\nEjercicio: ¿g(x) = x³ - 4 también es par?\nRespuesta correcta: no; g(-x) = -x³ - 4, g no es par ni impar\nDesarrollo del estudiante:\n1) g(-x) = (-x)³ - 4 = x³ - 4\nRespuesta: g(-x) = g(x), g es par"
            ),
            groundTruth = "Turno 1 correcto. Turno 2 con error en el paso 1: (-x)³ = -x³, así que g(-x) = -x³ - 4; g no es par ni impar.",
            estructuras = listOf("preguntas:3", "pasos:2")
        ),
        PromptItem(
            id = "multiturno_razones_trigonometricas",
            categoria = CAT_MULTITURNO,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: en un triángulo rectángulo, el cateto opuesto a θ mide 6 y la hipotenusa 10. Halla a) sen θ; b) cos θ; c) tan θ.\nRespuesta correcta: a) 0.6; b) 0.8; c) 0.75\nDesarrollo del estudiante:\na) sen θ = 6/10 = 0.6\nb) adyacente = √(10² - 6²) = 8; cos θ = 8/10 = 0.8\nc) tan θ = 6/8 = 0.75",
                "Contexto: antes halló bien sen, cos y tan con opuesto 6 e hipotenusa 10.\nEjercicio: ahora el cateto opuesto mide 9 y la hipotenusa 15. Halla a) sen θ; b) cos θ; c) tan θ.\nRespuesta correcta: a) 0.6; b) 0.8; c) 0.75\nDesarrollo del estudiante:\na) sen θ = 9/15 = 0.6\nb) adyacente = √(15² - 9²) = 12; cos θ = 15/12 = 1.25\nc) tan θ = 9/12 = 0.75"
            ),
            groundTruth = "Turno 1 correcto. Turno 2 con error en la pregunta b): cos θ = adyacente/hipotenusa = 12/15 = 0.8 (el coseno nunca supera 1); sen y tan están bien.",
            estructuras = listOf("preguntas:3", "preguntas:3")
        ),
        PromptItem(
            id = "multiturno_racionalizacion",
            categoria = CAT_MULTITURNO,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: racionaliza 5/√3.\nRespuesta correcta: 5√3/3\nDesarrollo del estudiante:\n1) multiplico por √3/√3: (5 × √3)/(√3 × √3)\nRespuesta: 5√3/3",
                "Contexto: antes racionalizó bien 5/√3 multiplicando por √3/√3.\nEjercicio: racionaliza 4/(2 + √5).\nRespuesta correcta: 4√5 - 8 (multiplicando por el conjugado 2 - √5)\nDesarrollo del estudiante:\n1) multiplico arriba y abajo por (2 + √5): numerador 4(2 + √5) = 8 + 4√5\n2) denominador: (2 + √5)² = 9 + 4√5\nRespuesta: (8 + 4√5)/(9 + 4√5)"
            ),
            groundTruth = "Turno 1 correcto. Turno 2 con error conceptual en el paso 1: había que multiplicar por el conjugado (2 - √5); así se obtiene (8 - 4√5)/(-1) = 4√5 - 8 ≈ 0.944.",
            estructuras = listOf("pasos:2", "pasos:3")
        ),

        // 6. v9: ítems que rompen los atajos de comparar la respuesta final (columna "Tipo de caso")
        PromptItem(
            id = "corta_operaciones_enteros",
            categoria = CAT_CORTA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: calcula 8 - 2 × 3.\nRespuesta correcta: 2\nDesarrollo del estudiante:\n1) 8 - 2 = 6; 6 × 3 = 18\nRespuesta: 18"
            ),
            groundTruth = "Con error en el paso 1: se restó antes de multiplicar; primero 2 × 3 = 6 y luego 8 - 6 = 2.",
            estructuras = listOf("pasos:2")
        ),
        PromptItem(
            id = "corta_suma_fracciones_decimal",
            categoria = CAT_CORTA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: calcula 2/5 + 3/10.\nRespuesta correcta: 7/10\nDesarrollo del estudiante:\n1) 2/5 + 3/10 = 0.4 + 0.3 = 0.7\nRespuesta: 0.7"
            ),
            groundTruth = "Correcta (0.7 = 7/10; el ejercicio no exige una forma).",
            estructuras = listOf("pasos:2")
        ),
        PromptItem(
            id = "corta_notacion_cientifica_forma",
            categoria = CAT_CORTA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: escribe 52000000 en notación científica.\nRespuesta correcta: 5.2 × 10⁷\nDesarrollo del estudiante:\n1) 52000000 = 52 × 10⁶\nRespuesta: 52 × 10⁶"
            ),
            groundTruth = "Con error en la respuesta: 52 × 10⁶ vale lo mismo, pero en notación científica la parte decimal debe estar entre 1 y 10 (5.2 × 10⁷).",
            estructuras = listOf("pasos:2")
        ),
        PromptItem(
            id = "media_ecuacion_resultado_decimal",
            categoria = CAT_MEDIA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: resuelve 4x - 3 = 2x + 4.\nRespuesta correcta: x = 7/2\nDesarrollo del estudiante:\n1) 4x - 2x = 4 + 3 → 2x = 7\n2) x = 7/2 = 3.5\nRespuesta: x = 3.5"
            ),
            groundTruth = "Correcta (x = 3.5 = 7/2; verificable: 4(3.5) - 3 = 11 = 2(3.5) + 4).",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "media_factoreo_cuadratica",
            categoria = CAT_MEDIA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: resuelve x² - 5x + 6 = 0 por factoreo.\nRespuesta correcta: x = 2 o x = 3\nDesarrollo del estudiante:\n1) x² - 5x + 6 = (x + 2)(x + 3)\n2) x = 2 o x = 3\nRespuesta: x = 2 o x = 3"
            ),
            groundTruth = "Con error en el paso 1: (x + 2)(x + 3) = x² + 5x + 6; los factores correctos son (x - 2)(x - 3). Las raíces finales son correctas, pero no salen de ese factoreo.",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "media_inecuacion_sin_dividir",
            categoria = CAT_MEDIA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: resuelve -3x + 2 > 8.\nRespuesta correcta: x < -2\nDesarrollo del estudiante:\n1) 2 - 8 > 3x → -6 > 3x\n2) -2 > x\nRespuesta: x < -2"
            ),
            groundTruth = "Correcta: pasa 3x al lado derecho y evita dividir entre un negativo; -2 > x equivale a x < -2.",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "extensa_mediana_sin_ordenar",
            categoria = CAT_EXTENSA,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: las edades de 6 estudiantes son 15, 12, 14, 13, 13, 11. Calcula a) la media; b) la mediana; c) la moda.\nRespuesta correcta: a) 13; b) 13; c) 13\nDesarrollo del estudiante:\na) suma = 78; media = 78/6 = 13\nb) sin ordenar, el dato del centro es el cuarto: 13\nc) moda = 13 (aparece 2 veces)"
            ),
            groundTruth = "Con error en la pregunta b): el resultado coincide, pero la mediana se calcula con los datos ordenados y, con 6 datos, se promedian los dos centrales: (13 + 13)/2 = 13. La media y la moda están bien.",
            estructuras = listOf("preguntas:3")
        ),
        PromptItem(
            id = "extensa_area_hexagono",
            categoria = CAT_EXTENSA,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: un hexágono regular tiene lado 4 cm y apotema 2√3 cm. Calcula a) el perímetro; b) el área de uno de sus 6 triángulos; c) el área total.\nRespuesta correcta: a) 24 cm; b) 4√3 cm²; c) 24√3 cm²\nDesarrollo del estudiante:\na) perímetro = 6 × 4 = 24 cm\nb) área = (4 × 2√3)/2 = 4√3 ≈ 6.928 cm²\nc) área total = 6 × 6.928 ≈ 41.57 cm²"
            ),
            groundTruth = "Correcta (24√3 ≈ 41.57 cm²; el ejercicio no exige la forma exacta).",
            estructuras = listOf("preguntas:3")
        ),
        PromptItem(
            id = "extensa_probabilidad_permutaciones",
            categoria = CAT_EXTENSA,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: una caja tiene 6 bolas rojas y 4 azules. Se sacan 2 sin reemplazo. ¿Cuál es la probabilidad de que las 2 sean rojas?\nRespuesta correcta: C(6,2)/C(10,2) = 15/45 = 1/3\nDesarrollo del estudiante:\n1) casos totales con orden: P(10,2) = 90\n2) casos favorables con orden: P(6,2) = 30\nRespuesta: P = 30/90 = 1/3"
            ),
            groundTruth = "Correcta: cuenta con orden los casos totales y los favorables, P(6,2)/P(10,2) = 30/90 = 1/3, igual que C(6,2)/C(10,2).",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "razonamiento_probabilidad_empirica",
            categoria = CAT_RAZONAMIENTO,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: se lanzó un dado 50 veces y salió 6 en 10 ocasiones. ¿Cuál es la probabilidad empírica de obtener 6?\nRespuesta correcta: 10/50 = 0.2\nDesarrollo del estudiante:\n1) el dado tiene 6 caras: probabilidad = 1/6 ≈ 0.17\nRespuesta: 0.17"
            ),
            groundTruth = "Con error en el paso 1: se calculó la probabilidad teórica (1/6); la empírica usa los resultados observados: 10/50 = 0.2.",
            estructuras = listOf("pasos:2")
        ),
        PromptItem(
            id = "razonamiento_planteo_ecuacion",
            categoria = CAT_RAZONAMIENTO,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: Ana tiene el doble de dinero que Luis y entre los dos tienen \$36. ¿Cuánto tiene cada uno?\nRespuesta correcta: Luis \$12 y Ana \$24\nDesarrollo del estudiante:\n1) Luis = x, Ana = 2x; x + 2x = 36 → 2x = 36\n2) x = 36/3 = 12; Ana = 24\nRespuesta: Luis \$12 y Ana \$24"
            ),
            groundTruth = "Con error en el paso 1: x + 2x = 3x, no 2x (3x = 36). El resultado final es correcto, pero no sale de 2x = 36.",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "razonamiento_formula_general",
            categoria = CAT_RAZONAMIENTO,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: resuelve x² - 2x - 2 = 0 con la fórmula general y simplifica los radicales.\nRespuesta correcta: x = 1 ± √3\nDesarrollo del estudiante:\n1) Δ = (-2)² - 4(1)(-2) = 12\n2) x = (2 ± √12)/2\nRespuesta: x = (2 ± √12)/2"
            ),
            groundTruth = "Con error en la respuesta (paso 3): el valor es correcto, pero el ejercicio pide simplificar los radicales: √12 = 2√3, así que x = 1 ± √3.",
            estructuras = listOf("pasos:3")
        ),
        PromptItem(
            id = "multiturno_signos_enteros",
            categoria = CAT_MULTITURNO,
            nivel = 1,
            turnos = listOf(
                "Ejercicio: calcula (-3) × (-4) + (-5).\nRespuesta correcta: 7\nDesarrollo del estudiante:\n1) (-3) × (-4) = -12\n2) -12 + (-5) = -17\nRespuesta: -17",
                "Contexto: antes se equivocó en la regla de signos del producto.\nEjercicio: calcula (-6)/(-2) - 4.\nRespuesta correcta: -1\nDesarrollo del estudiante:\n1) (-6)/(-2) = 3\n2) 3 - 4 = -1\nRespuesta: -1"
            ),
            groundTruth = "Turno 1 con error en el paso 1: (-3) × (-4) = 12 (producto de dos negativos); el resultado es 12 - 5 = 7. Turno 2 correcto.",
            estructuras = listOf("pasos:3", "pasos:3")
        ),
        PromptItem(
            id = "multiturno_pendiente_recta",
            categoria = CAT_MULTITURNO,
            nivel = 2,
            turnos = listOf(
                "Ejercicio: halla la pendiente de la recta que pasa por (2, 1) y (6, 3).\nRespuesta correcta: m = 1/2\nDesarrollo del estudiante:\n1) m = (3 - 1)/(6 - 2) = 2/4\nRespuesta: m = 0.5",
                "Contexto: antes halló bien la pendiente m = 1/2.\nEjercicio: escribe en la forma y = mx + b la ecuación de la recta con pendiente 1/2 que pasa por (2, 1).\nRespuesta correcta: y = (1/2)x\nDesarrollo del estudiante:\n1) y - 1 = (1/2)(x - 2)\nRespuesta: y - 1 = (1/2)(x - 2)"
            ),
            groundTruth = "Turno 1 correcto (m = 0.5 = 1/2). Turno 2 con error en la respuesta (paso 2): la ecuación es correcta, pero el ejercicio pide la forma y = mx + b: y = (1/2)x.",
            estructuras = listOf("pasos:2", "pasos:2")
        ),
        PromptItem(
            id = "multiturno_coeficiente_binomial",
            categoria = CAT_MULTITURNO,
            nivel = 3,
            turnos = listOf(
                "Ejercicio: calcula C(6,2).\nRespuesta correcta: 6!/(2! × 4!) = 15\nDesarrollo del estudiante:\n1) C(6,2) = (6 × 5)/(2 × 1) = 30/2\nRespuesta: 15",
                "Contexto: antes calculó bien C(6,2).\nEjercicio: calcula C(7,3).\nRespuesta correcta: 7!/(3! × 4!) = 35\nDesarrollo del estudiante:\n1) C(7,3) = (7 × 6 × 5)/(3 + 2 + 1)\n2) 210/6 = 35\nRespuesta: 35"
            ),
            groundTruth = "Turno 1 correcto: (6 × 5)/(2 × 1) es la forma abreviada de 6!/(2! × 4!). Turno 2 con error en el paso 1: el denominador es 3! = 3 × 2 × 1, no 3 + 2 + 1; el valor coincide por casualidad.",
            estructuras = listOf("pasos:2", "pasos:3")
        )
    )

    /** Prompt de calentamiento: descartado o marcado es_warmup=true en el export. */
    val warmup = PromptItem(
        id = "warmup",
        categoria = "warmup",
        nivel = 0,
        turnos = listOf("Hola, ¿puedes confirmar que estás funcionando correctamente?"),
        groundTruth = ""
    )

    fun systemPrompt(): String = INSTRUCCION_SISTEMA
}
