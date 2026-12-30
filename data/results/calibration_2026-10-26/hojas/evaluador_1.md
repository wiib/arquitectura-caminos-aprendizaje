# Cuadernillo de calibración — evaluador_1

Puntúe cada ítem de 1 a 5 en las dimensiones indicadas, sin consultar al otro evaluador ni la carpeta
`privado/`. Los descriptores de 1, 3 y 5 son anclas; 2 y 4 son intermedios. La extensión no es un mérito.
Anote las puntuaciones en el CSV con su nombre de evaluador. En la dimensión 4, deje `NA` si el nodo no
tiene evaluación formativa.

## Rúbrica de nodos

- **Dimensión 1. Alineación con el objetivo y la destreza curricular**
  - 1: El contenido no corresponde a la destreza del fragmento curricular.
  - 3: Cubre la destreza de forma parcial o con desvíos hacia otros temas.
  - 5: Cubre la destreza completa y solo ella, con el alcance del grado.
- **Dimensión 3. Claridad y adecuación al grado**
  - 1: Confuso o inadecuado para estudiantes de 12–15 años.
  - 3: Comprensible con esfuerzo; vocabulario o longitud poco ajustados.
  - 5: Claro, conciso y con vocabulario apropiado para el grado.
- **Dimensión 4. Calidad de la evaluación formativa y de los distractores**
  - 1: Sin evaluación válida, o distractores absurdos o con más de una respuesta correcta.
  - 3: Evaluación válida con distractores poco plausibles o repetidos.
  - 5: Una sola respuesta correcta; cada distractor refleja un error real y distinto.
- **Dimensión 5. Tratamiento de errores conceptuales**
  - 1: No anticipa ni aborda errores comunes.
  - 3: Menciona errores comunes sin explicarlos o sin conectarlos con la retroalimentación.
  - 5: Anticipa errores comunes y los explica con pistas o retroalimentación útiles.
- **Dimensión 7. Corrección**
  - 1: Contiene al menos un error que cambia un resultado o enseña algo falso.
  - 3: Errores menores de notación o redacción sin afectar el resultado.
  - 5: Sin errores verificables.

## Rúbrica de caminos

- **Dimensión 2. Progresión cognitiva y coherencia con Bloom**
  - 1: Los niveles no progresan o contradicen el nivel declarado.
  - 3: Progresión reconocible con saltos o niveles mal etiquetados.
  - 5: Progresión clara de recordar/comprender a aplicar/analizar, coherente con lo declarado.
- **Dimensión 6. Carga de trabajo docente para revisar y aprobar**
  - 1: Requiere rehacer el contenido.
  - 3: Requiere varias correcciones puntuales.
  - 5: Se aprueba sin cambios o con retoques menores.

---

## CAL-21 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.21 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.21: Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Resolver inecuaciones de primer grado con una incógnita en el conjunto de los números racionales y representar su conjunto solución en la recta numérica.
Nivel de Bloom objetivo: Aplicar
- N1: Inecuaciones: Desigualdad y Conjunto Solución (Comprender; Explicación teórica, Analogía contextual)
- N2: Propiedades de las Desigualdades: El Caso del Signo Negativo (Comprender; Explicación teórica, Ejemplo resuelto, Evaluación formativa)
- N3: Resolución Algebraica con Racionales y Fracciones (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N4: Representación en la Recta Numérica y Verificación (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N2: Propiedades de las Desigualdades: El Caso del Signo Negativo (nivel de Bloom declarado: Comprender)

[N2.A1] Explicación teórica
Al resolver una inecuación, aplicamos propiedades de las desigualdades. Si sumamos o restamos el mismo número a ambos lados, la desigualdad se mantiene. Si multiplicamos o dividimos ambos lados por un número positivo, también se mantiene. Pero si multiplicamos o dividimos ambos lados por un número negativo, el sentido de la desigualdad se invierte. Por ejemplo: -2x > 8. Dividimos ambos lados para -2 y cambiamos > por <: x < -4. El conjunto solución es x < -4.
Pista 1: Cuando el coeficiente de x es negativo, invierte el signo de la desigualdad al despejar.
Pista 2: Verifica con un valor del conjunto solución: si x = -5, -2(-5)=10 > 8, se cumple.
Retroalimentación (MISCONCEPTION_REMEDIATION): Elegiste {student_error}. Esto ocurre cuando no se aplica correctamente {rule}. Para resolver {concept}, considera: {guiding_question}.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Correcto! Aplicaste {rule} al resolver {concept}. Sigue así.

[N2.A2] Ejemplo resuelto
Resolvamos -3x + 4 ≤ 13. Paso 1: Restamos 4 en ambos lados: -3x ≤ 9. Paso 2: Dividimos ambos lados para -3. Como dividimos por un número negativo, invertimos el sentido: x ≥ -3. Paso 3: Verificamos con x = -2: -3(-2)+4 = 6+4 = 9 ≤ 13, se cumple. El conjunto solución es x ≥ -3, que en la recta numérica se representa con un círculo cerrado en -3 y sombreado hacia la derecha.
Pista 1: No olvides invertir la desigualdad al dividir por un negativo.
Pista 2: Comprueba tu respuesta con un valor del intervalo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Si obtuviste {student_error}, revisa {rule}. En el ejemplo de {concept}, pregúntate: {guiding_question}.

[N2.A3] Evaluación formativa
Resuelve la inecuación -2x > 8 y selecciona el conjunto solución correcto.
Pregunta: ¿Cuál es el conjunto solución de -2x > 8?
  a) x < -4 (marcada como correcta)
     Explicación: Correcto: al dividir ambos lados para -2 se invierte el sentido de la desigualdad y se obtiene x < -4.
  b) x > -4
     Explicación: Dividiste para -2, pero no invertiste el sentido de la desigualdad. Al dividir por un número negativo, el símbolo > debe cambiar a <.
     Error conceptual que diagnostica: INEQUALITY_SIGN_NOT_REVERSED
  c) x = -4
     Explicación: Resolviste la inecuación como si fuera una ecuación y devolviste un único valor. Una inecuación tiene infinitas soluciones que forman un intervalo.
     Error conceptual que diagnostica: INEQUALITY_AS_EQUATION
  d) x < 4
     Explicación: Al dividir 8 entre -2 obtuviste 4 en lugar de -4; perdiste el signo negativo del cociente. El resultado correcto es x < -4.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
Pista 1: Divide ambos lados para -2 y recuerda cambiar el sentido de la desigualdad.
Pista 2: El conjunto solución es un intervalo, no un único valor.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta {student_error} indica que necesitas repasar {rule}. Recuerda que {guiding_question}. El conjunto solución de {concept} debe expresarse como intervalo.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Muy bien! Aplicaste correctamente {rule} para resolver {concept}.
</nodo>
```

---

## CAL-24 (nodo)

```text
<referencia_curricular>
Destreza CN.4.4.7 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), pp. 208-209. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.4.7: Describir, con apoyo de modelos, los ciclos del oxígeno, el carbono, el nitrógeno y el fósforo, y explicar la importancia de estos para el reciclaje de los compuestos que mantienen la vida en el planeta.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Modelar los ciclos del carbono y del oxígeno y explicar su importancia para el reciclaje de materia y el mantenimiento de la vida.
Nivel de Bloom objetivo: Analizar
- N1: Reservorios y procesos de los ciclos del carbono y oxígeno (Evaluar; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Fotosíntesis y respiración en el reciclaje de materia (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Análisis de flujos y balance de materia en los ciclos (Analizar; Ejercicio de práctica, Evaluación formativa)
- N4: Refuerzo: distinción entre fotosíntesis y respiración (Comprender; Explicación teórica)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N2 → N4: rama de remediación (si el dominio es LT 0.6)
- N4 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N1: Reservorios y procesos de los ciclos del carbono y oxígeno (nivel de Bloom declarado: Evaluar)

[N1.A1] Explicación teórica
Los ciclos del carbono y del oxígeno describen cómo estos elementos se mueven entre los reservorios del planeta. Un reservorio es un lugar donde el carbono o el oxígeno se almacenan durante un tiempo: la atmósfera (CO2 y O2), los océanos (CO2 disuelto), la biomasa de los seres vivos, el suelo, los combustibles fósiles y las rocas sedimentarias. Los procesos son los encargados de transferir materia entre reservorios: la fotosíntesis retira CO2 de la atmósfera y lo fija en materia orgánica; la respiración celular libera CO2 y consume O2; la combustión de combustibles fósiles libera CO2; la descomposición devuelve nutrientes al suelo; y el intercambio gaseoso entre la atmósfera y los océanos regula el CO2 disuelto. Modelar estos ciclos permite explicar por qué la materia se recicla y se mantiene disponible para la vida.
Pista 1: Pregúntate: ¿en qué lugar del planeta se almacena el carbono y mediante qué proceso pasa de un lugar a otro?
Pista 2: Distingue entre reservorio (dónde se almacena) y proceso (qué lo mueve).
Retroalimentación (SOCRATIC_HINT): Para entender {concept}, identifica primero los reservorios y luego pregúntate: {guiding_question}

[N1.A2] Analogía contextual
Piensa en tu respiración: cada vez que exhalas, liberas dióxido de carbono que produce tu cuerpo al obtener energía de los alimentos. Ese CO2 pasa a la atmósfera, uno de los reservorios del carbono. Ahora imagina una planta: durante el día, con luz solar, toma CO2 del aire y agua del suelo, y los transforma en materia orgánica mediante la fotosíntesis; así retira carbono de la atmósfera y lo guarda en su biomasa. Cuando la planta o un animal respira, o cuando la materia muerta se descompone, parte de ese carbono vuelve al aire como CO2. Lo que exhala un ser vivo puede ser utilizado por una planta, y lo que produce una planta puede ser respirado por un animal: la misma materia circula y se recicla una y otra vez. Es como un sistema de transporte urbano: los pasajeros (átomos de carbono y oxígeno) cambian de vehículo (procesos) y de estación (reservorios), pero no desaparecen.
Pista 1: Relaciona tu respiración con lo que una planta necesita para crecer.
Pista 2: Piensa en el recorrido de un átomo de carbono: ¿por dónde pasa desde el aire hasta tu cuerpo?
Retroalimentación (CORRECT_REINFORCEMENT): Buen razonamiento sobre {concept}. Para profundizar, pregúntate: {guiding_question}

[N1.A3] Evaluación formativa
Selecciona la afirmación correcta sobre los procesos y reservorios de los ciclos del carbono y oxígeno.
Pregunta: En los ciclos del carbono y del oxígeno, ¿cuál de las siguientes afirmaciones es correcta?
  a) Las plantas respiran durante todo el día y la noche, pero en presencia de luz la fotosíntesis puede superar a la respiración. (marcada como correcta)
     Explicación: Correcto: la respiración celular ocurre de forma continua en las plantas; cuando hay luz, la fotosíntesis fija más CO2 del que la respiración libera, por eso el balance neto retira CO2 de la atmósfera.
  b) Las plantas no respiran, porque la fotosíntesis es su forma de respirar.
     Explicación: Confunde dos procesos distintos: la fotosíntesis produce materia orgánica y O2, mientras que la respiración celular libera energía, CO2 y consume O2. Las plantas realizan ambos.
     Error conceptual que diagnostica: PHOTOSYNTHESIS_RESPIRATION_CONFUSION
  c) Las plantas obtienen todo el carbono de su cuerpo a partir de los nutrientes minerales del suelo.
     Explicación: El carbono de la biomasa vegetal proviene principalmente del CO2 atmosférico fijado en la fotosíntesis; del suelo la planta obtiene agua y sales minerales, no la mayor parte del carbono.
     Error conceptual que diagnostica: PLANTS_FOOD_FROM_SOIL
  d) Las plantas solo respiran de noche y solo realizan fotosíntesis de día; por eso no intercambian gases durante el día.
     Explicación: La respiración ocurre de forma continua, de día y de noche; durante el día la fotosíntesis suele ser mayor, pero ambos procesos coexisten y hay intercambio gaseoso.
     Error conceptual que diagnostica: PHOTOSYNTHESIS_RESPIRATION_CONFUSION
Pista 1: Recuerda que la fotosíntesis retira CO2 del aire y la respiración lo libera.
Pista 2: Las plantas también respiran; la pregunta es cuándo y cómo se combina con la fotosíntesis.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule} y vuelve a intentarlo.
</nodo>
```

---

## CAL-05 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.8 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.8: Experimentar y explicar la relación entre masa y fuerza y la respuesta de un objeto en forma de aceleración.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Explicar experimentalmente la relación entre masa, fuerza y aceleración, distinguiendo fuerza neta de fuerza aplicada.
Nivel de Bloom objetivo: Aplicar
- N1: Conceptos de masa, fuerza y aceleración (Comprender; Explicación teórica, Analogía contextual)
- N2: Fuerza neta frente a fuerza aplicada (Comprender; Analogía contextual, Ejemplo resuelto, Ejercicio de práctica)
- N3: Aplicación de F = m·a (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N4: Relación experimental masa-fuerza-aceleración (Aplicar; Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo: distinguir fuerza neta de fuerza aplicada (Comprender; Analogía contextual, Ejercicio de práctica)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.5)
- N5 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N5: Refuerzo: distinguir fuerza neta de fuerza aplicada (nivel de Bloom declarado: Comprender)

[N5.A1] Analogía contextual
EL TIRA Y AFLOJA DEL PATIO

En el patio, dos equipos jalan una cuerda gruesa. El equipo rojo jala hacia la izquierda con una fuerza de 120 N y el equipo azul jala hacia la derecha con 90 N. Imagina que ves la escena desde arriba: la cuerda es una línea recta y sobre ella se dibujan dos flechas grandes, una hacia cada lado.

FUERZA APLICADA: es cada jalón por separado. El jalón del equipo rojo es de 120 N hacia la izquierda; el jalón del equipo azul es de 90 N hacia la derecha. Son dos interacciones independientes, cada una con su propio valor, dirección y sentido. Ninguna de las dos, por sí sola, decide qué le pasa a la cuerda.

FUERZA NETA: es el resultado de combinar todos los jalones que actúan al mismo tiempo. Como las flechas apuntan en sentidos contrarios, se restan sus valores: 120 N − 90 N = 30 N hacia la izquierda. La fuerza neta es UNA sola fuerza equivalente a todas las aplicadas juntas.

¿PARA QUÉ SIRVE DISTINGUIRLAS? Porque la respuesta del objeto (si cambia o no su velocidad) depende solo de la fuerza neta. La cuerda se mueve hacia el lado del equipo rojo, no hacia el lado de cada jalón por separado.

UN CASO QUE ACLARA EL ERROR MÁS FRECUENTE: supón que ambos equipos jalan con 200 N. Las fuerzas aplicadas son enormes, pero la fuerza neta es 200 N − 200 N = 0 N. La cuerda no cambia su velocidad. Esto muestra que una fuerza grande NO garantiza movimiento: lo que importa es la suma vectorial, es decir, la fuerza neta.

RESUMEN PARA LLEVAR: la fuerza aplicada se describe jalón por jalón; la fuerza neta se obtiene sumando vectorialmente todas las fuerzas, restando las que apuntan en sentido contrario, y es la única que explica el cambio de velocidad del objeto.
Pista 1: Dibuja cada fuerza aplicada como una flecha con su valor y su sentido antes de combinar.
Pista 2: Si dos fuerzas apuntan en sentidos contrarios, ¿sus valores se suman o se restan?
Retroalimentación (SOCRATIC_HINT): Recuerda la diferencia entre fuerza aplicada y {concept}. {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Lo que hiciste muestra este error: {student_error}. Vuelve a la regla: {rule}.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Bien! Ya distingues la fuerza aplicada de la {concept} y puedes explicarlo con tus propias palabras.

[N5.A2] Ejercicio de práctica
EJERCICIO: ¿CUÁL ES LA FUERZA NETA?

Situación: un estudiante empuja un carrito hacia la derecha con una fuerza aplicada de 25 N. Al mismo tiempo, la fricción del piso actúa sobre el carrito con 5 N hacia la izquierda.

PASO 1. Identifica las fuerzas aplicadas: 25 N hacia la derecha y 5 N hacia la izquierda. Son dos interacciones distintas.

PASO 2. Dibuja las flechas: la de 25 N es más larga y apunta a la derecha; la de 5 N es más corta y apunta a la izquierda.

PASO 3. Combina: como apuntan en sentidos contrarios, resta los valores y conserva el sentido de la fuerza mayor: 25 N − 5 N = 20 N hacia la derecha.

PASO 4. Revisa tu resultado: 20 N es MENOR que 25 N, porque una de las fuerzas se opone. Si obtuviste 30 N, sumaste las fuerzas sin considerar su sentido; si obtuviste 25 N, confundiste la fuerza aplicada con la fuerza neta. La fuerza neta es 20 N hacia la derecha.
Pregunta: Sobre el carrito actúan 25 N hacia la derecha y 5 N hacia la izquierda. ¿Cuál es la fuerza neta?
  a) 20 N hacia la derecha
     Explicación: Correcto: las fuerzas tienen sentidos contrarios, por eso se restan sus valores y la fuerza neta conserva el sentido de la mayor, 25 N − 5 N = 20 N hacia la derecha.
     Error conceptual que diagnostica: APPLIED_FORCE_AS_NET_FORCE
  b) 30 N hacia la derecha
     Explicación: Sumaste los valores 25 N y 5 N como si ambas fuerzas apuntaran en el mismo sentido; al tener sentidos contrarios deben restarse.
     Error conceptual que diagnostica: SUMA_SIN_CONSIDERAR_SENTIDO
  c) 25 N hacia la derecha (marcada como correcta)
     Explicación: Ese es el valor de una fuerza aplicada, no de la fuerza neta: la fuerza neta combina todas las fuerzas que actúan sobre el carrito, incluida la fricción.
Pista 1: Antes de operar, pregúntate: ¿las dos fuerzas apuntan al mismo sentido o a sentidos contrarios?
Pista 2: Si una fuerza se opone al movimiento, ¿el resultado debería ser mayor o menor que la fuerza aplicada más grande?
Retroalimentación (SOCRATIC_HINT): Observa el sentido de cada flecha antes de operar. {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta indica: {student_error}. Aplica esta regla: {rule}.
</nodo>
```

---

## CAL-27 (camino completo)

```text
<referencia_curricular>
Destreza CN.4.4.7 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), pp. 208-209. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.4.7: Describir, con apoyo de modelos, los ciclos del oxígeno, el carbono, el nitrógeno y el fósforo, y explicar la importancia de estos para el reciclaje de los compuestos que mantienen la vida en el planeta.
</referencia_curricular>

<camino>
Área: Ciencias Naturales
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Modelar los ciclos del carbono y del oxígeno y explicar su importancia para el reciclaje de materia y el mantenimiento de la vida.
Nivel de Bloom objetivo: Analizar

Estructura:
- N1: Los ciclos del carbono y del oxígeno como sistemas de reciclaje de materia (Comprender; Explicación teórica, Analogía contextual)
- N2: Interpretación de modelos y trazabilidad de átomos en los ciclos (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Análisis del equilibrio dinámico entre fotosíntesis, respiración y descomposición (Analizar; Evaluación formativa)
- N4: Evaluación de impactos humanos y propuestas de equilibrio (Analizar; Evaluación formativa, Ejercicio de práctica)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito

Nodo N1: Los ciclos del carbono y del oxígeno como sistemas de reciclaje de materia (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Los ciclos biogeoquímicos del carbono y del oxígeno describen cómo estos elementos se mueven entre reservorios: atmósfera, biomasa, suelo, océanos, rocas y combustibles fósiles. En el ciclo del carbono, la fotosíntesis fija CO2 atmosférico en materia orgánica; la respiración celular, la descomposición y la combustión liberan carbono nuevamente como CO2. En el ciclo del oxígeno, la fotosíntesis produce O2 y la respiración y la combustión lo consumen. Ambos ciclos están acoplados: los mismos procesos que mueven el carbono mueven el oxígeno. La materia se recicla una y otra vez, mientras la energía fluye y se disipa. Comprender estos ciclos permite explicar por qué la vida depende del equilibrio dinámico entre producción y consumo de materia.
Pista 1: Identifica los reservorios y los procesos que conectan unos con otros.
Pista 2: Distingue entre reciclaje de materia y flujo de energía.
Pista 3: Relaciona cada proceso con el intercambio de CO2 y O2.
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisa que {concept} incluye reservorios y procesos. Si confundes {student_error}, recuerda esta regla: {rule}. Para avanzar, pregúntate: {guiding_question}

[N1.A2] Analogía contextual
Imagina una biblioteca escolar donde los libros son los átomos de carbono y oxígeno. Los libros no se destruyen: se prestan, se leen, se devuelven y vuelven a circular. La fotosíntesis sería el bibliotecario que toma CO2 del aire y lo convierte en libros de materia orgánica; la respiración y la descomposición serían los usuarios que devuelven esos libros al ambiente como CO2 y consumen O2. La combustión de combustibles fósiles sería quemar libros guardados durante millones de años, liberando de golpe su contenido a la atmósfera. Esta analogía muestra que la materia se recicla, pero también que alterar la velocidad de devolución puede desequilibrar el sistema.
Pista 1: ¿Qué representan los libros y qué representan los usuarios?
Pista 2: ¿Qué proceso equivale a 'quemar libros guardados'?
Pista 3: ¿Por qué el equilibrio depende de la velocidad de los procesos?
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta sugiere {student_error}. En la analogía de la biblioteca, {rule}. Pregúntate: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Relaciona {concept} con una situación de tu comunidad y explica qué proceso actúa como 'bibliotecario' y cuál como 'usuario'.

Nodo N2: Interpretación de modelos y trazabilidad de átomos en los ciclos (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Situación: Una planta acuática absorbe CO2 disuelto y libera O2. Un pez cercano respira y libera CO2. Analicemos el recorrido del carbono y del oxígeno. Paso 1: La planta fija CO2 mediante fotosíntesis y produce glucosa y O2. Paso 2: El O2 producido puede ser usado por el pez en la respiración celular. Paso 3: El pez libera CO2, que se disuelve en el agua. Paso 4: La planta puede volver a fijar ese CO2. Conclusión: el carbono y el oxígeno circulan entre organismos y el ambiente; no desaparecen ni se crean de la nada. El modelo permite explicar el reciclaje de materia en un ecosistema acuático.
Pista 1: Sigue el átomo de carbono desde el CO2 hasta la glucosa y de vuelta al CO2.
Pista 2: Sigue el átomo de oxígeno desde el agua o el CO2 hasta el O2 y luego al consumidor.
Pista 3: Verifica que cada flecha del modelo tenga un proceso asociado.
Retroalimentación (MISCONCEPTION_REMEDIATION): En el paso que indicaste, {student_error} indica una ruptura del modelo. Aplica {rule} y responde: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Bien! Tu recorrido respeta {rule} y demuestra que comprendes {concept}.

[N2.A2] Ejercicio de práctica
Clasifica cada proceso como fuente o sumidero de CO2 y como productor o consumidor de O2: (a) fotosíntesis, (b) respiración celular, (c) combustión de gasolina, (d) descomposición de hojas por hongos. Luego explica cómo se acoplan los dos ciclos en una huerta escolar.
Pista 1: Pregunta si el proceso retira CO2 de la atmósfera o lo libera.
Pista 2: Pregunta si el proceso produce O2 o lo consume.
Pista 3: Recuerda que un mismo proceso puede afectar ambos ciclos.
Retroalimentación (MISCONCEPTION_REMEDIATION): Clasificaste un proceso de forma incompatible con {concept}. Recuerda: {rule}. Para corregir, revisa {guiding_question} y evita {student_error}.
Retroalimentación (SOCRATIC_HINT): Antes de enviar, verifica si cada proceso cumple la regla {rule} y si tu explicación conecta {concept} con la huerta escolar.

Nodo N3: Análisis del equilibrio dinámico entre fotosíntesis, respiración y descomposición (nivel de Bloom declarado: Analizar)

[N3.A1] Evaluación formativa
Analiza el siguiente escenario y selecciona la explicación que mejor describe el equilibrio dinámico de los ciclos.
Pregunta: En un bosque maduro y sin intervención humana, durante un año las concentraciones de CO2 y O2 atmosféricos se mantienen aproximadamente constantes. ¿Cuál es la mejor explicación desde los ciclos del carbono y del oxígeno?
  a) La fotosíntesis, la respiración y la descomposición ocurren simultáneamente y sus tasas se compensan, de modo que el CO2 y el O2 se reciclan sin acumularse. (marcada como correcta)
     Explicación: Correcto: el equilibrio es dinámico; los procesos siguen ocurriendo y la materia circula, pero las tasas globales se compensan.
  b) Las plantas solo absorben CO2 y nunca lo liberan, por eso el CO2 no aumenta.
     Explicación: Confunde la fotosíntesis con la ausencia de respiración en plantas; las plantas también respiran y liberan CO2, especialmente de noche y en todos sus tejidos.
     Error conceptual que diagnostica: PHOTOSYNTHESIS_RESPIRATION_CONFUSION
  c) El carbono y el oxígeno desaparecen al ser utilizados por los seres vivos, por eso sus concentraciones no cambian.
     Explicación: Supone que la materia se destruye en los procesos biológicos; en realidad se transforma y recircula entre reservorios.
     Error conceptual que diagnostica: MATTER_DISAPPEARS_IN_BIOLOGICAL_PROCESSES
  d) Las plantas obtienen todo su carbono del suelo, así que el CO2 atmosférico no participa en el equilibrio del bosque.
     Explicación: Atribuye la masa vegetal principalmente al suelo y no al CO2 atmosférico fijado en la fotosíntesis, excluyendo el ciclo atmosférico.
     Error conceptual que diagnostica: PLANTS_FOOD_FROM_SOIL
Pista 1: Compara las tasas de producción y consumo de CO2 y O2.
Pista 2: Recuerda que las plantas también respiran.
Pista 3: Distingue entre equilibrio dinámico y ausencia de cambios.
Retroalimentación (MISCONCEPTION_REMEDIATION): Elegiste una opción asociada a {student_error}. Recuerda la regla: {rule}. Para analizar mejor el escenario, pregúntate: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Explica con tus palabras cómo {concept} te ayuda a decidir entre un equilibrio dinámico y una ausencia de procesos.

Nodo N4: Evaluación de impactos humanos y propuestas de equilibrio (nivel de Bloom declarado: Analizar)

[N4.A1] Evaluación formativa
Analiza el efecto de la quema de combustibles fósiles sobre los ciclos del carbono y del oxígeno y selecciona la afirmación mejor fundamentada.
Pregunta: ¿Por qué la quema masiva de combustibles fósiles altera el equilibrio de los ciclos del carbono y del oxígeno?
  a) Porque libera rápidamente carbono que estaba almacenado durante millones de años y consume O2, aumentando el CO2 atmosférico más rápido de lo que los sumideros pueden reciclarlo. (marcada como correcta)
     Explicación: Correcto: se acelera la transferencia de carbono de un reservorio geológico a la atmósfera y se consume O2, descompensando las tasas del ciclo.
  b) Porque las plantas compensan completamente la combustión al absorber todo el CO2 que se libera, sin cambios en el ciclo.
     Explicación: Sobrestima la capacidad de los productores como sumidero y desconoce que la materia no se transforma instantáneamente ni sin límites.
     Error conceptual que diagnostica: UNLIMITED_PLANT_CARBON_UPTAKE
  c) Porque la combustión solo afecta al ciclo del carbono y no tiene relación con el oxígeno atmosférico.
     Explicación: Ignora que la combustión consume O2 y produce CO2, por lo que ambos ciclos están acoplados.
     Error conceptual que diagnostica: CYCLES_ARE_INDEPENDENT
  d) Porque la combustión crea carbono nuevo que antes no existía en el planeta.
     Explicación: Confunde transformación con creación de materia; el carbono ya existía en los combustibles fósiles y solo cambia de reservorio.
     Error conceptual que diagnostica: MATTER_CREATION_IN_COMBUSTION
Pista 1: La combustión libera CO2 y consume O2.
Pista 2: Los combustibles fósiles almacenan carbono por millones de años.
Pista 3: Distingue entre un proceso natural y una alteración de su velocidad.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu elección refleja {student_error}. Aplica esta regla: {rule}. Luego pregúntate: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Propón una acción local que favorezca {concept} y explica qué proceso del ciclo del carbono y del oxígeno modificaría.

[N4.A2] Ejercicio de práctica
Diseña un modelo simple (diagrama con flechas y etiquetas) que muestre cómo un átomo de carbono de una hoja caída en un parque puede regresar a la atmósfera y luego ser fijado por otra planta. Identifica al menos tres procesos y explica cómo se acopla el ciclo del oxígeno.
Pista 1: Incluye descomposición, respiración y fotosíntesis.
Pista 2: Señala qué proceso consume O2 y cuál lo produce.
Pista 3: Verifica que las flechas no se interrumpan: la materia debe circular.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu modelo omite o confunde {student_error}. Recuerda que {rule}. Para completarlo, revisa {guiding_question} y asegúrate de representar {concept}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Tu modelo va por buen camino. Sigue verificando {rule} y completa la representación de {concept}.
</camino>
```

---

## CAL-09 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.8 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.8: Expresar enunciados simples en lenguaje matemático (algebraico) para resolver problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.18 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.18: Calcular potencias de números racionales con exponentes enteros. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Traducir enunciados cotidianos a expresiones algebraicas y usarlas para plantear y resolver problemas sencillos.
Nivel de Bloom objetivo: Aplicar
- N1: Del lenguaje cotidiano al lenguaje algebraico (Comprender; Explicación teórica, Analogía contextual)
- N2: Traduciendo enunciados y planteando ecuaciones (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Evaluación formativa: traducción y resolución (Aplicar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N2: Traduciendo enunciados y planteando ecuaciones (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Problema: 'El doble de un número más 3 es igual a 11. ¿Cuál es el número?' Paso 1: Identificar la incógnita: llamemos x al número. Paso 2: Traducir: 'el doble de un número' es 2x; 'más 3' es +3; 'es igual a 11' es = 11. Entonces, la ecuación es 2x + 3 = 11. Paso 3: Resolver: restamos 3 en ambos lados: 2x = 8; luego dividimos para 2: x = 4. Paso 4: Verificar: 2(4) + 3 = 8 + 3 = 8. ¡Correcto!
Pista 1: Sigue los pasos: identificar, traducir, resolver, verificar.
Pista 2: Aplica la operación inversa para despejar.
Retroalimentación (SOCRATIC_HINT): Recuerda el paso {concept}: {rule}. Luego de traducir, resuelve aplicando {guiding_question}.

[N2.A2] Ejercicio de práctica
Resuelve el siguiente problema: 'El triple de un número disminuido en 5 es igual a 16. ¿Cuál es el número?' Escribe la ecuación y resuélvela.
Pista 1: 'El triple de un número' se escribe 3x.
Pista 2: 'Disminuido en 5' significa restar 5: 3x - 5.
Pista 3: La ecuación es 3x - 5 = 16.
Retroalimentación (MISCONCEPTION_REMEDIATION): Si obtuviste {student_error}, revisa {rule}. ¿Puedes intentar de nuevo pensando en {guiding_question}?
</nodo>
```

---

## CAL-03 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.8 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.8: Experimentar y explicar la relación entre masa y fuerza y la respuesta de un objeto en forma de aceleración.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Explicar experimentalmente la relación entre masa, fuerza y aceleración, distinguiendo fuerza neta de fuerza aplicada.
Nivel de Bloom objetivo: Aplicar
- N1: Fuerza y Fuerza Neta (Comprender; Explicación teórica, Analogía contextual)
- N2: Segunda Ley de Newton: Masa, Fuerza y Aceleración (Aplicar; Ejemplo resuelto)
- N3: Practicando con Fuerza Neta y Aceleración (Aplicar; Ejercicio de práctica)
- N4: Evaluación Formativa: Fuerza Neta vs Fuerza Aplicada (Aplicar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N4: Evaluación Formativa: Fuerza Neta vs Fuerza Aplicada (nivel de Bloom declarado: Aplicar)

[N4.A1] Evaluación formativa
Un estudiante empuja una caja de 10 kg con una fuerza aplicada de 50 N hacia la derecha. La fricción ejerce una fuerza de 20 N hacia la izquierda. ¿Cuál es la aceleración de la caja?
Pregunta: Selecciona la aceleración correcta de la caja.
  a) 3 m/s² (marcada como correcta)
     Explicación: Correcto: La fuerza neta es 50 N - 20 N = 30 N. Entonces a = 30 N / 10 kg = 3 m/s².
  b) 5 m/s²
     Explicación: Usaste solo la fuerza aplicada (50 N) e ignoraste la fricción. Esto refleja el error de creer que la fuerza aplicada es la que mueve, sin considerar la fuerza neta.
     Error conceptual que diagnostica: FORCE_AS_MOVER
  c) 0.31 m/s²
     Explicación: Dividiste la fuerza neta (30 N) para el peso (10 kg * 9.8 m/s² = 98 N) en lugar de la masa. Confundiste masa con peso.
     Error conceptual que diagnostica: MASS_WEIGHT_CONFUSION
Pista 1: Calcula la fuerza neta como la diferencia entre las fuerzas opuestas.
Pista 2: La masa es 10 kg, no confundas con el peso.
Pista 3: Usa a = F_neta / m.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que elegiste {student_error}. Recuerda que {rule}. Para evitar este error, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Muy bien! Aplicaste correctamente {concept} y distinguiste fuerza neta de fuerza aplicada.
</nodo>
```

---

## CAL-29 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.18 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.18: Calcular potencias de números racionales con exponentes enteros. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números enteros en situaciones cotidianas y verificar la solución.
Nivel de Bloom objetivo: Aplicar
- N1: Del enunciado al lenguaje algebraico: qué es una ecuación de primer grado (Comprender; Explicación teórica, Analogía contextual)
- N2: Propiedades de la igualdad y transposición de términos (Comprender; Ejemplo resuelto, Ejercicio de práctica)
- N3: Refuerzo: transposición de términos con signos negativos (Comprender; Explicación teórica, Ejercicio de práctica)
- N4: Resolver y verificar ecuaciones de primer grado en Z (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N5: Modelar y verificar soluciones en situaciones cotidianas (Aplicar; Analogía contextual, Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N4: prerrequisito
- N4 → N5: prerrequisito
- N2 → N3: rama de remediación (si el dominio es LT 0.6)
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N4: Resolver y verificar ecuaciones de primer grado en Z (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
RESOLVER Y VERIFICAR ECUACIONES DE PRIMER GRADO EN Z

Resolver una ecuación es transformarla en ecuaciones equivalentes hasta aislar la incógnita. Para lograrlo aplicamos las propiedades de la igualdad: toda operación que se hace en un miembro se hace también en el otro.

RUTA DE RESOLUCIÓN
Paso 1. Agrupar: los términos con la incógnita en un miembro y los términos numéricos en el otro.
Paso 2. Reducir términos semejantes en cada miembro.
Paso 3. Dividir o multiplicar ambos miembros por el mismo número distinto de cero.
Paso 4. VERIFICAR: sustituir la solución en la ecuación original.

EJEMPLO 1: 4x + 9 = -3
4x + 9 - 9 = -3 - 9   (restamos 9 en ambos miembros)
4x = -12
4x ÷ 4 = -12 ÷ 4   (dividimos ambos miembros para 4)
x = -3
Verificación: 4(-3) + 9 = -12 + 9 = -3  ✔

EJEMPLO 2 (con incógnita en los dos miembros): 5x - 8 = 2x + 7
5x - 8 - 2x = 2x + 7 - 2x   (restamos 2x en ambos miembros)
3x - 8 = 7
3x - 8 + 8 = 7 + 8
3x = 15
3x ÷ 3 = 15 ÷ 3
x = 5
Verificación: 5(5) - 8 = 17 y 2(5) + 7 = 17  ✔

ERROR FRECUENTE: al transponer un término, este cambia de signo porque en realidad se suma su opuesto en ambos miembros. De 5x - 8 = 2x + 7 NO se obtiene 5x - 2x = 7 - 8, sino 5x - 2x = 7 + 8.

La solución pertenece a Z: puede ser positiva, negativa o cero (por ejemplo x = -3 en el Ejemplo 1). Si al verificar no se obtiene una igualdad verdadera, la solución es incorrecta y hay que revisar los pasos.
Pista 1: Antes de dividir, pregúntate qué operación deshace la multiplicación del coeficiente.
Pista 2: Si la verificación no coincide, revisa primero los signos que cambiaste al transponer.
Retroalimentación (SOCRATIC_HINT): Para despejar la incógnita recuerda que {rule}. Entonces, ¿{guiding_question}?
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: aplicaste correctamente {concept} y además comprobaste el resultado.
Gráfico cartesiano (x vs y): y = 4x + 9: y = 4.0x + 9.0
  Descripción accesible: Recta y = 4x + 9; en x = -3 la altura es -3, solución de 4x + 9 = -3.

[N4.A2] Ejercicio de práctica
SERIE GRADUADA: RESUELVE Y VERIFICA EN Z

Resuelve cada ecuación en tu cuaderno escribiendo el paso intermedio y la verificación por sustitución.

NIVEL 1 (un paso)
a) x + 7 = 2
b) x - 9 = -4
c) 3x = -15
d) -2x = 10

NIVEL 2 (dos pasos)
e) 2x - 6 = 10
f) 4x + 5 = -7
g) -3x + 2 = 14

NIVEL 3 (incógnita en los dos miembros)
h) 4x + 3 = 2x - 7
i) 6x - 4 = 3x + 11
j) -5x + 8 = -2x - 4

CÓMO COMPROBAR: sustituye tu resultado en la ecuación original. Si ambos miembros dan el mismo número, la solución es correcta; si no, revisa (1) si cambiaste el signo al transponer, (2) si aplicaste la operación inversa correcta y (3) si conservaste el signo del coeficiente al dividir.

RECUERDA: las soluciones pedidas son números enteros; pueden ser negativas. Si obtienes una fracción, vuelve a revisar los pasos.
Pista 1: Empieza por el Nivel 1: si fallas en un paso sencillo, repasa la regla de la igualdad antes de seguir.
Pista 2: En el Nivel 3 conviene reunir los términos con x en el miembro donde el coeficiente quede positivo.
Pista 3: Cuando el coeficiente es negativo, divide ambos miembros por ese número negativo y conserva su signo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Corrígelo aplicando la regla: {rule}.
Retroalimentación (SOCRATIC_HINT): Antes de dar tu respuesta, pregúntate: ¿{guiding_question}?
Gráfico cartesiano (x vs y): y = 2x - 6: y = 2.0x + -6.0; y = -3x + 2: y = -3.0x + 2.0
  Descripción accesible: Dos rectas: y = 2x - 6, creciente, y y = -3x + 2, decreciente.

[N4.A3] Evaluación formativa
Comprueba tu dominio del despeje y de la verificación antes de avanzar al modelado de problemas cotidianos. Resuelve la ecuación 4x - 6 = 2x + 8 en Z, verifica tu resultado y elige la opción correcta.
Pregunta: ¿Cuál es la solución de 4x - 6 = 2x + 8 en el conjunto de los números enteros?
  a) x = 7 (marcada como correcta)
     Explicación: Correcto: al restar 2x en ambos miembros se obtiene 2x - 6 = 8; al sumar 6 en ambos miembros, 2x = 14; al dividir para 2, x = 7. Verificación: 4(7) - 6 = 22 y 2(7) + 8 = 22.
  b) x = 1
     Explicación: Se transpuso el -6 sin cambiar su signo: de 2x - 6 = 8 se pasó a 2x = 8 - 6 = 2 y luego x = 1. Al transponer un término se suma su opuesto, por lo que corresponde 2x = 8 + 6.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) x = 14
     Explicación: Se llegó correctamente a 2x = 14 pero no se dividió para 2: se confundió la operación inversa de la multiplicación con la resta.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
  d) x = -7
     Explicación: Se perdió el signo al dividir: de 2x = 14 se obtuvo -7 en lugar de 7. Al dividir un número positivo entre un número positivo el cociente es positivo; la verificación lo confirma.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
Pista 1: Reúne los términos con x en un mismo miembro y los números en el otro, cambiando el signo del término que transpone.
Pista 2: Después de obtener 2x = 14, pregúntate qué operación inversa falta aplicar.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta muestra que {student_error}. Aplica esta regla: {rule}.
Retroalimentación (SOCRATIC_HINT): Pregúntate: ¿{guiding_question}? Y luego verifica sustituyendo en {concept}.
Gráfico cartesiano (x vs y): y = 4x - 6: y = 4.0x + -6.0; y = 2x + 8: y = 2.0x + 8.0
  Descripción accesible: Rectas y = 4x - 6 y y = 2x + 8; se cruzan en x = 7.
</nodo>
```

---

## CAL-12 (nodo)

```text
<referencia_curricular>
Destreza CN.4.1.3 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 204. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.1.3: Indagar, con uso del microscopio, de las TIC u otros recursos, y describir las características estructurales y funcionales de las células, y clasificarlas por su grado de complejidad, nutrición, tamaño y forma.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Describir la estructura y función de las células y clasificarlas según su complejidad, nutrición, tamaño y forma.
Nivel de Bloom objetivo: Comprender
- N1: La célula como unidad básica de la vida (Recordar; Explicación teórica, Analogía contextual)
- N2: Estructura y función de los componentes celulares (Comprender; Analogía contextual, Evaluación formativa)
- N3: Clasificación celular según complejidad (Comprender; Ejemplo resuelto, Ejercicio de práctica)
- N4: Clasificación celular por nutrición, tamaño y forma (Comprender; Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo: orgánulos y funciones celulares (Comprender; Explicación teórica, Analogía contextual)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.5)
- N5 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N2: Estructura y función de los componentes celulares (nivel de Bloom declarado: Comprender)

[N2.A1] Analogía contextual
Imagina una ciudad que funciona las 24 horas. Cada lugar tiene una tarea concreta y, si uno falla, toda la ciudad lo siente.

La membrana celular es como la muralla con puertas y guardias: delimita la ciudad y decide qué entra y qué sale. El citoplasma es el espacio donde ocurre la vida cotidiana, el terreno por donde circulan materiales y se realizan muchas reacciones; no es un hueco vacío. El núcleo es la oficina central de planificación: guarda la información que indica cómo debe funcionar la célula.

Las mitocondrias son las plantas energéticas: obtienen energía a partir de los nutrientes. El retículo endoplasmático es la red de talleres y pasillos de distribución, donde se elaboran y transportan sustancias. Los ribosomas son pequeñas fábricas que arman proteínas. Las vacuolas son las bodegas de almacenamiento, y en las células vegetales los cloroplastos son los paneles que captan la luz para producir alimento.

Así como una ciudad no se reduce a su oficina central, una célula eucariota no se reduce a su núcleo: necesita a la vez membrana, citoplasma y orgánulos que trabajan de forma coordinada. Cada estructura existe porque cumple una función, y cada función depende de una estructura.
Pista 1: Pregúntate qué pasaría en la ciudad si desapareciera la muralla, la planta energética o la bodega, y compara con la célula.
Pista 2: ¿Qué estructura celular se encarga de controlar el intercambio de sustancias con el exterior?
Retroalimentación (SOCRATIC_HINT): Estás comparando la célula con una ciudad. Si la estructura es {concept}, ¿qué función de la ciudad le corresponde? {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: relacionaste {concept} con su función dentro de la célula. Ahora intenta explicar qué ocurriría si esa estructura faltara.

[N2.A2] Evaluación formativa
Lee con atención y elige la afirmación que mejor describe la relación entre estructura y función en una célula eucariota. Recuerda que cada componente celular existe porque cumple una tarea concreta dentro de la célula.
Pregunta: ¿Cuál afirmación describe mejor a una célula eucariota?
  a) Posee núcleo, membrana, citoplasma y diversos orgánulos, cada uno con una función específica que mantiene la vida celular. (marcada como correcta)
     Explicación: Es correcta porque reconoce que la célula eucariota es un sistema integrado por varias estructuras con funciones complementarias: la membrana regula el intercambio, el citoplasma alberga reacciones, el núcleo guarda la información y los orgánulos cumplen tareas como obtener energía o fabricar proteínas.
  b) Contiene únicamente el núcleo, y el resto del espacio celular está vacío porque no cumple ninguna función.
     Explicación: Este error supone que el núcleo es la única estructura relevante. En realidad, sin membrana no habría control del intercambio, sin mitocondrias no se obtendría energía y sin ribosomas no se fabricarían proteínas: el núcleo por sí solo no sostiene la vida celular.
     Error conceptual que diagnostica: EUKARYOTE_ONLY_NUCLEUS
  c) Las mitocondrias se forman en el retículo endoplasmático y por eso no tienen una función propia dentro de la célula.
     Explicación: Confunde el papel del retículo endoplasmático con el origen de las mitocondrias y, además, les niega una función. Las mitocondrias cumplen la función de obtener energía a partir de los nutrientes, y el retículo endoplasmático participa en la elaboración y el transporte de sustancias.
     Error conceptual que diagnostica: MITOCHONDRIA_FROM_ER
  d) El citoplasma es un espacio inerte que solo rellena la célula y no interviene en ninguna reacción.
     Explicación: El citoplasma no es un relleno pasivo: en él ocurren numerosas reacciones y por él circulan los materiales que las estructuras celulares necesitan. Considerarlo inerte rompe la relación entre estructura y función.
     Error conceptual que diagnostica: CYTOPLASM_INERT_SPACE
Pista 1: Repasa qué hace cada estructura del modelo de ciudad antes de decidir.
Pista 2: Si una afirmación reduce la célula a una sola estructura, pregúntate si eso explica todas las funciones vitales.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}. Vuelve al modelo de la ciudad y compara cada estructura con su función.
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}: {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien al analizar la relación entre estructura y función en {concept}. Sigue revisando cada opción con calma.
</nodo>
```

---

## CAL-28 (nodo)

```text
<referencia_curricular>
Destreza CN.4.4.10 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 209. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.4.10: Investigar en forma documental sobre el cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formular hipótesis sobre sus causas y registrar evidencias sobre la actividad humana y el impacto de esta en el clima.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Investigar las causas y evidencias del cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formulando hipótesis y registrando evidencias sobre la actividad humana y su impacto en el clima.
Nivel de Bloom objetivo: Analizar
- N1: Causas y evidencias del cambio climático (Comprender; Explicación teórica, Analogía contextual)
- N2: Interpretar evidencias del retroceso de glaciares y hielo (Analizar; Ejemplo resuelto)
- N3: Práctica: analizar datos de pérdida de hielo (Aplicar; Ejercicio de práctica)
- N4: Evaluación formativa: causas y evidencias (Analizar; Evaluación formativa)
- N5: Síntesis: formular hipótesis con evidencias (Evaluar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N4: Evaluación formativa: causas y evidencias (nivel de Bloom declarado: Analizar)

[N4.A1] Evaluación formativa
Lee el siguiente caso y selecciona la opción que mejor analiza la evidencia. Caso: Desde 1950, un nevado tropical ha perdido el 40 % de su superficie. En el mismo período, la concentración de CO2 atmosférico aumentó y la temperatura media regional subió 1,0 °C.
Pregunta: ¿Cuál conclusión analiza mejor la evidencia del caso?
  a) La pérdida de superficie del nevado coincide con el aumento de CO2 y de temperatura, lo que sustenta la hipótesis de que la actividad humana contribuye al retroceso del hielo. (marcada como correcta)
     Explicación: Correcto: relaciona evidencia observada, causa humana probable y consecuencia, sin afirmar causalidad absoluta.
  b) El agujero de la capa de ozono es la causa principal del retroceso del nevado, porque deja pasar más calor.
     Explicación: Atribuye el calentamiento principalmente al agujero de ozono, cuando su efecto sobre el clima es pequeño en comparación con los gases de efecto invernadero.
     Error conceptual que diagnostica: OZONE_HOLE_CAUSES_CLIMATE
  c) Como en un año reciente hubo una nevada intensa, se demuestra que el nevado no está retrocediendo.
     Explicación: Confunde el tiempo atmosférico de un año con la tendencia climática de varias décadas; un evento aislado no invalida una tendencia.
     Error conceptual que diagnostica: WEATHER_CLIMATE_CONFUSION
  d) El nevado pierde superficie porque el hielo se derrite y luego el agua se congela formando más hielo.
     Explicación: Invierte la relación física: el deshielo reduce la masa de hielo; el agua líquida no se convierte inmediatamente en más hielo en un ambiente que se calienta.
     Error conceptual que diagnostica: PHENOMENON_INVERSION
Pista 1: Busca la opción que relacione evidencia, causa y consecuencia sin exagerar la certeza.
Pista 2: Distingue entre el agujero de ozono y los gases de efecto invernadero.
Retroalimentación (MISCONCEPTION_REMEDIATION): Elegiste una opción asociada a {student_error}. Recuerda: {rule}. Para corregir, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Excelente! Analizaste {concept} usando evidencias y diferenciaste causa de consecuencia.
</nodo>
```

---

## CAL-25 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.56 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.56: Resolver y plantear problemas de texto con enunciados que involucren funciones lineales y sistemas de dos ecuaciones lineales con dos incógnitas; e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.55 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.55: Resolver un sistema de dos ecuaciones lineales con dos incógnitas de manera algebraica, utilizando los métodos de determinante (Cramer), de igualación, y de eliminación gaussiana. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Plantear y resolver problemas de texto mediante sistemas de dos ecuaciones lineales con dos incógnitas, interpretando y juzgando la validez de la solución en contexto.
Nivel de Bloom objetivo: Analizar
- N1: Definir variables y relaciones en problemas de texto (Analizar; Explicación teórica, Analogía contextual)
- N2: Plantear el sistema a partir del enunciado (Analizar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Resolver el sistema por eliminación y controlar signos (Aplicar; Explicación teórica, Evaluación formativa)
- N4: Interpretar y juzgar la validez de la solución en contexto (Analizar; Evaluación formativa)
- N5: Problema integrador: plantear, resolver y analizar la validez (Analizar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Resolver el sistema por eliminación y controlar signos (nivel de Bloom declarado: Aplicar)

[N3.A1] Explicación teórica
Para resolver un sistema por eliminación: 1) escribe ambas ecuaciones con las variables alineadas; 2) si es necesario, multiplica una o ambas ecuaciones por un número para que los coeficientes de una variable sean opuestos; 3) suma o resta las ecuaciones para eliminar esa variable; 4) resuelve la ecuación resultante; 5) sustituye el valor hallado en una ecuación original para encontrar la otra variable; 6) verifica la pareja en ambas ecuaciones. Cuidado con los signos: al restar una ecuación, cambia el signo de todos sus términos.
Pista 1: Observa si los coeficientes de una variable son opuestos; si no, busca un múltiplo común.
Pista 2: Después de eliminar, resuelve la ecuación de una variable y sustituye para hallar la otra.
Pista 3: Comprueba la pareja en ambas ecuaciones antes de concluir.

[N3.A2] Evaluación formativa
Resuelve el sistema: 3x + 2y = 12; 5x - 2y = 4. ¿Cuál es la solución?
Pregunta: ¿Cuál es la solución del sistema 3x + 2y = 12; 5x - 2y = 4?
  a) x = 2, y = 3 (marcada como correcta)
     Explicación: Correcto: al sumar las ecuaciones se obtiene 8x = 16, entonces x = 2. Al sustituir en 3x + 2y = 12 resulta 6 + 2y = 12, de donde 2y = 6 y y = 3.
  b) x = 2, y = 3
     Explicación: Al despejar y de 3x + 2y = 12, sumaste 6 en lugar de restarlo: 2y = 12 + 6 = 18, y = 9. Se perdió el signo negativo al transponer el término.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
  c) x = 2, y = -3
     Explicación: Al eliminar, restaste las ecuaciones y no cambiaste el signo de -2y, lo que produjo un valor de y con signo incorrecto. La pareja no satisface la primera ecuación.
     Error conceptual que diagnostica: ELIMINATION_SIGN_ERROR
Pista 1: Suma las ecuaciones para eliminar y.
Pista 2: Luego sustituye el valor de x en una ecuación original.
Pista 3: Verifica la pareja en ambas ecuaciones.
</nodo>
```

---

## CAL-23 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.18 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.18: Calcular potencias de números racionales con exponentes enteros. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números enteros en situaciones cotidianas y verificar la solución.
Nivel de Bloom objetivo: Aplicar
- N1: Comprendiendo la Igualdad y las Ecuaciones (Comprender; Explicación teórica, Analogía contextual)
- N2: Resolviendo Ecuaciones de Suma y Resta (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Resolviendo Ecuaciones de Multiplicación y División (Aplicar; Ejemplo resuelto, Evaluación formativa)
- N4: Verificación de Soluciones y Problemas Cotidianos (Aplicar; Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Resolviendo Ecuaciones de Multiplicación y División (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejemplo resuelto
Ejemplo 1: Resuelve 3x = 12. Solución: Para despejar x, dividimos ambos lados para 3: 3x / 3 = 12 / 3, entonces x = 4. Verificación: 3(4) = 12, correcto. Ejemplo 2: Resuelve 2x + 4 = 10. Solución: Primero restamos 4 en ambos lados: 2x + 4 - 4 = 10 - 4, entonces 2x = 6. Luego dividimos para 2: 2x / 2 = 6 / 2, entonces x = 3. Verificación: 2(3) + 4 = 6 + 4 = 10, correcto. Recuerda que la operación inversa de la multiplicación es la división, y viceversa.
Pista 1: Si la incógnita está multiplicada por un número, divide ambos lados para ese número.
Pista 2: Si hay sumas o restas, primero deshazlas, luego deshaz la multiplicación.
Retroalimentación (MISCONCEPTION_REMEDIATION): Parece que aplicaste una operación incorrecta. Recuerda: {rule}. En el paso donde {student_error}, {guiding_question}

[N3.A2] Evaluación formativa
Resuelve la ecuación 4x - 7 = 9. ¿Cuál es el valor de x?
Pregunta: ¿Cuál es el valor de x en 4x - 7 = 9?
  a) x = 4 (marcada como correcta)
     Explicación: Correcto: sumaste 7 en ambos lados: 4x = 16, y dividiste para 4: x = 4.
  b) x = 0.5
     Explicación: Moviste el -7 sin cambiar su signo: 4x = 9 - 7 = 2, luego x = 2/4 = 0.5.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) x = 12
     Explicación: Después de obtener 4x = 16, restaste 4 en lugar de dividir para 4: x = 16 - 4 = 12.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Primero suma 7 en ambos lados para eliminar el -7.
Pista 2: Luego divide ambos lados para 4.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta {student_error} indica que cometiste un error. Recuerda: {rule}. {guiding_question}
</nodo>
```

---

## CAL-07 (camino completo)

```text
<referencia_curricular>
Destreza CN.4.2.3 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 205. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.2.3: Explicar, con apoyo de modelos, el sistema inmunitario, identificar las clases de barreras inmunológicas, interpretar los tipos de inmunidad que presenta el ser humano e infiere sobre la importancia de la vacunación. [sic: el texto oficial usa 'infiere'.]
</referencia_curricular>

<camino>
Área: Ciencias Naturales
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Explicar el sistema inmunitario, las barreras de defensa y la importancia de la vacunación para la inmunidad activa.
Nivel de Bloom objetivo: Comprender

Estructura:
- N1: Barreras de defensa del cuerpo (Recordar; Explicación teórica, Analogía contextual)
- N2: Sistema inmunitario y respuesta inmunitaria (Comprender; Ejemplo resuelto, Ejercicio de práctica)
- N3: Tipos de inmunidad: activa y pasiva (Comprender; Evaluación formativa)
- N4: Vacunación e inmunidad activa (Comprender; Explicación teórica, Evaluación formativa)
- N5: Refuerzo: la vacuna activa, no sustituye, al sistema inmunitario (Comprender; Explicación teórica, Analogía contextual)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: rama de remediación (si el dominio es LT 0.6)

Nodo N1: Barreras de defensa del cuerpo (nivel de Bloom declarado: Recordar)

[N1.A1] Explicación teórica
El cuerpo humano cuenta con barreras de defensa que actúan antes de que un patógeno cause daño. Las barreras físicas, como la piel y las mucosas, impiden el paso de microorganismos. Las barreras químicas, como el ácido del estómago y las lágrimas, contienen sustancias que destruyen o dificultan la vida de los gérmenes. Las barreras biológicas incluyen microorganismos beneficiosos que compiten con los patógenos. Estas barreras forman la primera línea de defensa del organismo.
Pista 1: Observa las superficies de tu cuerpo: ¿cuáles están siempre húmedas o cubiertas?
Pista 2: ¿Qué ocurre con los gérmenes que llegan al estómago?
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}. {guiding_question}

[N1.A2] Analogía contextual
Imagina una ciudad amurallada. La muralla representa la piel y las mucosas: una barrera física que impide el ingreso de intrusos. Los fosos y las sustancias defensivas son como las barreras químicas, por ejemplo, el ácido del estómago. Los habitantes aliados que vigilan y compiten con los intrusos son como las barreras biológicas, la microbiota. Juntas forman la primera línea de defensa de la ciudad, es decir, del cuerpo.
Pista 1: ¿Qué elementos de una ciudad impiden el paso de personas no deseadas?
Pista 2: ¿Quiénes ya viven dentro y pueden defender su espacio?
Retroalimentación (SOCRATIC_HINT): En la analogía de la ciudad, {concept} equivale a las murallas. {rule}. {guiding_question}

Nodo N2: Sistema inmunitario y respuesta inmunitaria (nivel de Bloom declarado: Comprender)

[N2.A1] Ejemplo resuelto
Caso modelado: un virus ingresa por un pequeño corte en la piel de una estudiante. Sigamos paso a paso lo que hace su sistema inmunitario.

Paso 1. La piel es una barrera física (ya estudiada en el nodo anterior) y normalmente impide el ingreso de microorganismos. Al romperse, el virus atraviesa esa primera línea de defensa y entra al tejido.

Paso 2. Reconocimiento. Células fagocíticas, como los macrófagos, reconocen en la superficie del virus unas moléculas llamadas antígenos. El antígeno funciona como una etiqueta de identificación que indica que esa partícula no pertenece al cuerpo.

Paso 3. Fagocitosis y presentación. El macrófago envuelve y digiere al virus, pero además presenta fragmentos de su antígeno a otras células del sistema inmunitario.

Paso 4. Activación de linfocitos T colaboradores. Estas células reconocen el antígeno presentado y envían señales químicas que coordinan la respuesta, es decir, actúan como un centro de comunicación.

Paso 5. Activación de linfocitos B y producción de anticuerpos. Los linfocitos B seleccionados por señales y por el antígeno se convierten en células plasmáticas que producen anticuerpos específicos: proteínas que se unen al antígeno del virus y ayudan a neutralizarlo para que otras células lo eliminen.

Paso 6. Memoria inmunitaria. Parte de los linfocitos quedan como células de memoria. Por eso, esta primera respuesta (respuesta primaria) tarda varios días en ser eficaz; si el mismo patógeno regresa, la respuesta será mucho más rápida y potente.

Síntesis del modelo: barrera rota → reconocimiento del antígeno → fagocitosis y presentación → activación de linfocitos T colaboradores → producción de anticuerpos por linfocitos B → destrucción del patógeno y formación de células de memoria.

Observa que los anticuerpos no son células: son proteínas producidas por las células plasmáticas que derivan de los linfocitos B. Tampoco las barreras de la piel actúan dentro de la sangre: cada nivel de defensa cumple su función en un momento y lugar distintos del proceso.
Pista 1: Antes de responder, pregúntate: ¿qué célula del sistema inmunitario reconoce primero al patógeno y qué hace con él?
Pista 2: Fíjate en el orden del modelo: ¿la producción de anticuerpos ocurre antes o después de que los linfocitos T colaboradores envíen sus señales?
Pista 3: Si los anticuerpos no son células, ¿qué tipo de molécula son y quién los fabrica?
Retroalimentación (SOCRATIC_HINT): Revisa el modelo: en {concept} cada paso depende del anterior. {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Buen razonamiento: lograste describir {concept} siguiendo el orden correcto del modelo.

[N2.A2] Ejercicio de práctica
Ejercicio de identificación de células y barreras.

Situación: una persona respira gotitas con un virus que provoca infección respiratoria. El virus atraviesa la mucosa nasal y llega al tejido. En ese tejido, un macrófago lo reconoce por sus antígenos, lo fagocita y presenta sus fragmentos. Luego, los linfocitos T colaboradores se activan y estimulan a los linfocitos B, que producen anticuerpos específicos. Después de varios días, la persona se recupera y conserva células de memoria.

Tarea: identifica qué células y qué barreras intervienen en cada momento, y elige la opción que describe correctamente la secuencia de la respuesta inmunitaria.

Pista para clasificar: no confundas barreras (estructuras que impiden el ingreso del patógeno) con células o moléculas que actúan cuando el patógeno ya ingresó. Y recuerda que los anticuerpos son proteínas, no células.
Pregunta: ¿Cuál opción describe mejor la respuesta inmunitaria en la situación planteada?
  a) El macrófago reconoce los antígenos del virus, lo fagocita y presenta sus fragmentos; los linfocitos T colaboradores se activan y estimulan a los linfocitos B, que producen anticuerpos específicos y células de memoria. (marcada como correcta)
     Explicación: Ordena correctamente el modelo: reconocimiento del antígeno, presentación, activación de linfocitos T colaboradores, producción de anticuerpos por linfocitos B y formación de células de memoria.
  b) Las barreras de la mucosa nasal destruyen el virus que ya circula en la sangre y luego el organismo no necesita ninguna otra célula para eliminarlo.
     Explicación: Confunde el papel de las barreras innatas: estas dificultan el ingreso del patógeno, pero una vez que el virus ingresó actúan las células del sistema inmunitario, no las mucosas dentro de la sangre.
     Error conceptual que diagnostica: INNATE_BARRIER_OVEREXTENSION
  c) Los anticuerpos son células que envuelven y digieren al virus por sí mismas, y por eso no se necesitan linfocitos.
     Explicación: Atribuye a los anticuerpos una función propia de las células fagocíticas; los anticuerpos son proteínas producidas por células plasmáticas derivadas de los linfocitos B y no digieren patógenos.
     Error conceptual que diagnostica: ANTIBODY_AS_PHAGOCYTIC_CELL
Pista 1: Separa mentalmente tres momentos: antes del ingreso, durante el reconocimiento del patógeno y durante la producción de anticuerpos.
Pista 2: Pregúntate cuál de las opciones coloca a los anticuerpos haciendo algo que solo hacen las células fagocíticas.
Pista 3: Verifica si la opción correcta menciona quién presenta el antígeno y quién produce el anticuerpo, en ese orden.
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisemos tu elección: {student_error}. Recuerda que {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien: sigue ordenando los pasos de {concept} y vuelve a comprobar tu respuesta.

Nodo N3: Tipos de inmunidad: activa y pasiva (nivel de Bloom declarado: Comprender)

[N3.A1] Evaluación formativa
Recuerda lo que ya viste en el nodo anterior: cuando un antígeno entra al cuerpo, los linfocitos B producen anticuerpos y algunas células quedan como células de memoria. A partir de eso se distinguen dos tipos de inmunidad.

Inmunidad activa: el propio organismo fabrica sus anticuerpos y sus células de memoria después de entrar en contacto con un antígeno (por ejemplo, al superar una infección). Tarda días o semanas en instalarse, pero suele durar mucho tiempo porque queda memoria inmunológica.

Inmunidad pasiva: el organismo recibe anticuerpos ya formados desde fuera (por ejemplo, a través de la placenta o la leche materna). La protección aparece rápido, pero es temporal, porque esos anticuerpos se degradan y no se formaron células de memoria propias.

Para clasificar un caso pregúntate dos cosas: ¿quién fabricó los anticuerpos, el propio cuerpo o vienen de fuera? Y ¿queda memoria inmunológica o la protección es breve?
Pregunta: Un bebé recibe anticuerpos ya formados a través de la leche materna. ¿Qué tipo de inmunidad presenta y por qué?
  a) Inmunidad pasiva, porque recibe anticuerpos ya fabricados por otro organismo y no produce los suyos propios. (marcada como correcta)
     Explicación: Correcto: en la inmunidad pasiva los anticuerpos vienen de fuera, la protección es inmediata pero temporal y no deja células de memoria propias.
  b) Inmunidad activa, porque los anticuerpos están ahora dentro del cuerpo del bebé y lo defienden.
     Explicación: Confunde 'tener anticuerpos dentro' con 'producirlos'. La inmunidad activa exige que el propio sistema inmunitario fabrique los anticuerpos y las células de memoria tras reconocer el antígeno.
     Error conceptual que diagnostica: PASSIVE_MISIDENTIFIED_AS_ACTIVE
  c) Inmunidad activa artificial, porque los anticuerpos provienen de otra persona y no del bebé.
     Explicación: Mezcla el criterio de 'activa o pasiva' con el de 'natural o artificial'. Que los anticuerpos vengan de otro organismo indica precisamente inmunidad pasiva, no activa.
     Error conceptual que diagnostica: SOURCE_CONFUSED_WITH_IMMUNITY_TYPE
  d) Ninguna inmunidad, porque esos anticuerpos no fueron fabricados por el bebé y desaparecen rápido.
     Explicación: La protección existe y es real mientras los anticuerpos recibidos permanecen activos; su duración limitada no la anula, solo la hace temporal.
     Error conceptual que diagnostica: PASSIVE_PROTECTION_DENIED
Pista 1: Pregúntate quién fabricó los anticuerpos: ¿el propio organismo o llegaron ya hechos desde fuera?
Pista 2: Si la protección aparece de inmediato pero dura poco y no deja memoria, revisa si el tipo de inmunidad es pasiva.
Retroalimentación (MISCONCEPTION_REMEDIATION): Parece que confundiste {concept}. Vuelve a preguntarte: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Tu respuesta muestra {student_error}. Recuerda esta regla: {rule}. Ahora revisa tu caso otra vez.
Retroalimentación (CORRECT_REINFORCEMENT): Bien hecho: distinguiste {concept} usando el criterio de quién fabrica los anticuerpos y si queda memoria inmunológica.

Nodo N4: Vacunación e inmunidad activa (nivel de Bloom declarado: Comprender)

[N4.A1] Explicación teórica
¿Qué contiene una vacuna y qué hace en el cuerpo?

Una vacuna introduce en el organismo una forma inofensiva de un antígeno (por ejemplo, un microbio debilitado, inactivado o solo un fragmento suyo). Ese antígeno no causa la enfermedad, pero sí es reconocido como extraño por el sistema inmunitario.

Al detectarlo, los linfocitos B producen anticuerpos específicos contra ese antígeno y, junto con la ayuda de los linfocitos T, una parte de esas células queda como células de memoria. Esto significa que la vacuna no aporta anticuerpos ya fabricados: es el propio cuerpo quien los fabrica. Por eso la vacunación genera inmunidad activa, igual que ocurre cuando superamos una infección, pero sin pasar por la enfermedad.

¿Por qué la protección no es inmediata?

Porque el sistema inmunitario necesita tiempo para reconocer el antígeno, multiplicar las células adecuadas y producir suficientes anticuerpos. Ese proceso tarda días o incluso semanas, y en algunas vacunas se necesitan varias dosis para alcanzar una protección sólida. En cambio, cuando la protección llega por anticuerpos ya formados desde fuera —como los que recibe un bebé por la placenta o la leche materna—, hablamos de inmunidad pasiva: aparece rápido, pero es temporal y no deja células de memoria propias.

La memoria inmunológica: la ventaja de la vacuna

Gracias a las células de memoria, si en el futuro el mismo antígeno entra de verdad al organismo, la respuesta es mucho más rápida y potente. La vacuna, entonces, no sustituye al sistema inmunitario ni lo reemplaza: lo activa y lo entrena. Un sistema inmunitario entrenado por la vacuna sigue siendo el que defiende al cuerpo.

Ideas clave para recordar:
1. La vacuna contiene antígenos inofensivos, no anticuerpos listos para usar.
2. El cuerpo fabrica sus propios anticuerpos y células de memoria: inmunidad activa.
3. La protección tarda días o semanas, no es instantánea.
4. La vacuna activa al sistema inmunitario; no lo sustituye.
Pista 1: Pregúntate quién fabrica los anticuerpos después de la vacuna: ¿la vacuna o tu propio cuerpo?
Pista 2: Si la protección apareciera de inmediato, ¿se parecería más a la inmunidad pasiva o a la activa?
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: relacionaste {concept} con la fabricación propia de anticuerpos y células de memoria.
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}: {guiding_question}

[N4.A2] Evaluación formativa
Lee el caso y elige la mejor explicación.

Caso: Camila recibe hoy su primera dosis de una vacuna contra cierta enfermedad. Su hermano menor recibió anticuerpos a través de la leche materna.

Analiza: ¿qué tipo de inmunidad obtiene Camila con la vacuna y por qué su protección no es inmediata?

Recuerda los dos criterios que ya trabajaste: quién fabrica los anticuerpos (el propio cuerpo o una fuente externa) y cuánto tarda en aparecer la protección.
Pregunta: ¿Cuál afirmación describe correctamente lo que ocurre cuando Camila recibe la vacuna?
  a) La vacuna introduce antígenos inofensivos que activan al sistema inmunitario para que Camila fabrique sus propios anticuerpos y células de memoria; por eso la protección tarda días o semanas en aparecer. (marcada como correcta)
     Explicación: Correcto: la vacuna activa el sistema inmunitario y este produce anticuerpos y células de memoria propias, lo que constituye inmunidad activa con protección no inmediata.
  b) La vacuna transfiere anticuerpos ya formados, por eso Camila queda protegida de inmediato sin que su cuerpo tenga que producir nada.
     Explicación: Confunde la vacunación con la inmunidad pasiva: la vacuna no aporta anticuerpos listos, sino antígenos que desencadenan una respuesta propia que tarda en desarrollarse.
     Error conceptual que diagnostica: VACCINE_PASSIVE_IMMUNITY
  c) La vacuna reemplaza temporalmente al sistema inmunitario de Camila, que queda en reposo mientras dura el efecto de la dosis.
     Explicación: Sostiene que la vacuna sustituye al sistema inmunitario; en realidad lo activa para que produzca sus propios anticuerpos y células de memoria.
     Error conceptual que diagnostica: VACCINE_REPLACES_IMMUNE_SYSTEM
  d) La vacuna produce inmunidad pasiva, porque la protección proviene siempre de algo que se aplica desde fuera del cuerpo.
     Explicación: Clasifica como pasiva cualquier intervención externa; el criterio no es de dónde llega el producto, sino quién fabrica los anticuerpos. Si los fabrica el propio cuerpo, la inmunidad es activa.
     Error conceptual que diagnostica: PASSIVE_MISIDENTIFIED_AS_ACTIVE
Pista 1: Identifica primero quién fabrica los anticuerpos en cada situación: eso decide si la inmunidad es activa o pasiva.
Pista 2: Compara los tiempos: ¿la inmunidad activa aparece en horas o en días y semanas?
Pista 3: La vacuna no entrega anticuerpos ya hechos; entrega algo que hace que el cuerpo los produzca.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos un error frecuente: {student_error}. Recuerda que {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien al analizar {concept}. Sigue con esta pregunta: {guiding_question}

Nodo N5: Refuerzo: la vacuna activa, no sustituye, al sistema inmunitario (nivel de Bloom declarado: Comprender)

[N5.A1] Explicación teórica
La vacuna activa al sistema inmunitario: no lo sustituye

Decir que una vacuna "activa" al sistema inmunitario significa que lo pone a trabajar, no que trabaje en su lugar. Para verlo con claridad, compara dos situaciones distintas:

1) Recibir anticuerpos ya fabricados. Ocurre, por ejemplo, cuando un bebé recibe anticuerpos de su madre o cuando una persona recibe un tratamiento con inmunoglobulinas. La protección aparece rápido, pero las defensas propias no aprendieron nada: no se formaron células de memoria y, cuando esos anticuerpos se degradan, la protección se pierde.

2) Recibir una vacuna. Entra un antígeno inofensivo (un microbio debilitado, inactivado o solo un fragmento). El cuerpo debe reconocerlo, los linfocitos B fabrican sus propios anticuerpos y una parte de esas células queda como células de memoria. La protección no aparece de inmediato porque el organismo necesita días o semanas para producir esa respuesta; pero, una vez construida, la memoria inmunitaria permite responder más rápido y con más fuerza si el mismo antígeno vuelve.

Idea clave: la vacuna aporta el estímulo (el antígeno), no el producto (los anticuerpos). Por eso no reemplaza al sistema inmunitario: lo entrena y deja memoria. Si lo reemplazara, al desaparecer los anticuerpos aportados desaparecería también la protección, y no habría células de memoria que respondan en un segundo encuentro. Las dosis de refuerzo funcionan justamente porque vuelven a estimular esa memoria ya construida por el propio cuerpo.
Pista 1: Pregúntate quién fabrica los anticuerpos que te protegen después de vacunarte: ¿la vacuna o tus propios linfocitos B?
Pista 2: Si los anticuerpos vinieran listos dentro de la vacuna, ¿qué pasaría con las células de memoria?
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos esta idea: {student_error}. Recuerda la regla: {rule}. Vuelve a revisar qué aporta realmente la vacuna: un estímulo o un producto ya fabricado.
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}. Si la vacuna entregara los anticuerpos ya hechos, ¿qué ocurriría con las células de memoria? {guiding_question}

[N5.A2] Analogía contextual
El simulacro de evacuación y el bombero que te carga

Imagina un colegio que prepara a sus estudiantes para un incendio. Un día hacen un simulacro: suena la alarma, nadie se lastima, pero todos practican la ruta de salida, los roles y los tiempos. Semanas después ocurre un conato real de incendio y el grupo sale ordenado y rápido, porque ya sabía qué hacer. El simulacro no apagó ningún fuego ni reemplazó a los bomberos: preparó al colegio para responder.

La vacuna funciona así: el antígeno del simulacro es inofensivo, pero deja "aprendizaje" guardado en forma de células de memoria. En cambio, recibir anticuerpos ya fabricados se parece a que un bombero te cargue y te saque del edificio: sales del peligro, sí, pero no aprendiste la ruta ni ganaste fuerza para la próxima vez.

Otra forma de verlo: es la diferencia entre entrenar con pesas ligeras y que otra persona levante la caja por ti. En el entrenamiento tu cuerpo se adapta y gana capacidad propia; si te la llevan, tu fuerza no cambia.

Límites de la analogía: el sistema inmunitario no "recuerda" de forma consciente; su memoria son células (linfocitos B y T de memoria) y anticuerpos propios que permanecen o se producen rápido ante un nuevo encuentro con el antígeno. Y, como en todo entrenamiento, el efecto no es instantáneo: el simulacro no sirve si no ha pasado el tiempo necesario de práctica.
Pista 1: En la analogía del simulacro, ¿quién queda preparado para actuar la próxima vez?
Pista 2: Si te cargan para sacarte del edificio, ¿qué aprendizaje te queda para el siguiente incendio?
Retroalimentación (SOCRATIC_HINT): En la analogía del entrenamiento, {concept} equivale al simulacro. {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: comprendiste que {concept}. Ahora explícalo con tus propias palabras y responde: {guiding_question}
</camino>
```

---

## CAL-11 (camino completo)

```text
<referencia_curricular>
Destreza M.4.1.55 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.55: Resolver un sistema de dos ecuaciones lineales con dos incógnitas de manera algebraica, utilizando los métodos de determinante (Cramer), de igualación, y de eliminación gaussiana. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.56 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.56: Resolver y plantear problemas de texto con enunciados que involucren funciones lineales y sistemas de dos ecuaciones lineales con dos incógnitas; e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<camino>
Área: Matemática
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Resolver sistemas de dos ecuaciones lineales con dos incógnitas mediante sustitución, igualación y eliminación, verificando la solución en ambas ecuaciones.
Nivel de Bloom objetivo: Aplicar

Estructura:
- N1: Sistemas de ecuaciones y solución como par ordenado (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Método de sustitución (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Método de igualación (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N4: Método de eliminación (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo del método de sustitución (Comprender; Explicación teórica, Analogía contextual)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.6)
- N5 → N3: prerrequisito

Nodo N1: Sistemas de ecuaciones y solución como par ordenado (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Un sistema de dos ecuaciones lineales con dos incógnitas está formado por dos igualdades de primer grado que deben cumplirse al mismo tiempo, por ejemplo:
(1) x + y = 7
(2) 2x - y = 2

Cada ecuación, por separado, tiene infinitas parejas de valores que la cumplen; en el plano se representa como una recta. Cuando reunimos las dos ecuaciones, buscamos la pareja de valores que satisface las dos a la vez.

La solución del sistema es un par ordenado (x, y). Decir que (3, 4) es la solución significa que al reemplazar x = 3 e y = 4 se cumplen ambas igualdades: 3 + 4 = 7 y 2(3) - 4 = 2.

Propiedades importantes:
- El orden del par importa: (3, 4) no es lo mismo que (4, 3).
- Un par ordenado solo es solución si verifica las dos ecuaciones, no únicamente una.
- Gráficamente, la solución es el punto donde se cortan las dos rectas; si las rectas se cortan en un solo punto, el sistema tiene solución única.

Para comprobar cualquier respuesta, sustituye el par ordenado en las dos ecuaciones originales: si las dos igualdades son verdaderas, la solución es correcta.
Pista 1: Antes de aceptar un par ordenado como solución, sustitúyelo en las dos ecuaciones del sistema.
Pista 2: Recuerda que en un par ordenado el primer valor corresponde a x y el segundo a y.
Retroalimentación (SOCRATIC_HINT): Para comprobar tu solución de {concept}, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Excelente: verificaste el par ordenado en las dos ecuaciones, que es justamente la regla del {concept}.
Gráfico cartesiano (x vs y): x + y = 7: y = -1.0x + 7.0; 2x - y = 2: y = 2.0x + -2.0
  Descripción accesible: Dos rectas que se cortan en el punto (3, 4) del plano cartesiano.

[N1.A2] Analogía contextual
En el bar de la escuela, Ana compra 1 jugo y 1 sándwich y paga 5 dólares. Luis compra 1 jugo y 2 sándwiches iguales a los de Ana y paga 8 dólares.

Cada compra nos da una condición sobre los mismos dos precios desconocidos: el precio del jugo (j) y el precio del sándwich (s).
- Compra de Ana: j + s = 5
- Compra de Luis: j + 2s = 8

Ninguna compra, por separado, alcanza para conocer los dos precios: la primera sola admite muchas parejas (j, s) y la segunda también. Solo cuando consideramos las dos condiciones al mismo tiempo obtenemos una única pareja de precios: el jugo cuesta 2 dólares y el sándwich 3 dólares, es decir, el par ordenado (2, 3).

Comprobación: 2 + 3 = 5 (se cumple la primera condición) y 2 + 2(3) = 8 (se cumple la segunda).

La analogía clave: la solución del sistema es la respuesta que deja satisfechas todas las condiciones a la vez, igual que un precio debe explicar el total de Ana y el total de Luis simultáneamente.
Pista 1: ¿Qué dos cantidades desconocidas se repiten en las dos compras?
Pista 2: Si un par de precios explica solo una compra, ¿qué debe ocurrir para que explique las dos?
Retroalimentación (SOCRATIC_HINT): Piensa en las dos compras como dos condiciones simultáneas sobre el {concept}: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Recuerda que {rule}.
Gráfico cartesiano (precio del jugo (j) vs precio del sándwich (s)): j + s = 5: y = -1.0x + 5.0; j + 2s = 8: y = 1.0x + 4.0
  Descripción accesible: Rectas s = -j + 5 y s = 0.5j + 4, que se cortan en el punto (2, 3).

[N1.A3] Evaluación formativa
Comprueba si reconoces el par ordenado que satisface al mismo tiempo las dos ecuaciones del sistema:
x + y = 7
2x - y = 2

Recuerda que un par ordenado (x, y) solo es solución si al reemplazarlo en las dos ecuaciones se obtienen dos igualdades verdaderas.
Pregunta: ¿Cuál par ordenado es solución del sistema x + y = 7; 2x - y = 2?
  a) (3, 4) (marcada como correcta)
     Explicación: Correcto: 3 + 4 = 7 y 2(3) - 4 = 2, por lo que el par satisface las dos ecuaciones del sistema.
  b) (4, 3)
     Explicación: Verifica solo la primera ecuación (4 + 3 = 7), pero en la segunda 2(4) - 3 = 5, no 2. Un par solo es solución si cumple ambas igualdades.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
  c) (3, -4)
     Explicación: Proviene de un error de signo al despejar: 2(3) - (-4) = 10, que no es 2. Al sustituir hay que conservar el signo del valor y usar paréntesis.
     Error conceptual que diagnostica: ELIMINATION_SIGN_ERROR
  d) (7, 0)
     Explicación: Se toma un par que anula y en la primera ecuación, pero no se verifica la segunda: 2(7) - 0 = 14, no 2. La solución debe cumplir las dos condiciones simultáneas.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
Pista 1: Sustituye el par en la primera ecuación y luego en la segunda; deben cumplirse las dos.
Pista 2: El primer número del par ordenado es x y el segundo es y; no los intercambies al reemplazar.
Retroalimentación (MISCONCEPTION_REMEDIATION): El error que apareció fue: {student_error}. Aplica esta regla: {rule}.
Retroalimentación (SOCRATIC_HINT): Vuelve a tu par ordenado y pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: comprobaste el {concept} en las dos ecuaciones antes de responder.
Gráfico cartesiano (x vs y): x + y = 7: y = -1.0x + 7.0; 2x - y = 2: y = 2.0x + -2.0
  Descripción accesible: Rectas y = -x + 7 y y = 2x - 2, con su único punto de corte.

Nodo N2: Método de sustitución (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
MÉTODO DE SUSTITUCIÓN PASO A PASO

Resolver el sistema:
(1) y = 2x + 1
(2) 3x + y = 11

Paso 1. Despejar una incógnita en una de las ecuaciones.
La ecuación (1) ya tiene a y despejada: y = 2x + 1. Si ninguna estuviera despejada, elegimos la incógnita con coeficiente 1 o -1 para que el despeje sea más simple.

Paso 2. Sustituir esa expresión en la OTRA ecuación.
Reemplazamos y por (2x + 1) en la ecuación (2):
3x + (2x + 1) = 11
Observa que al escribir la expresión entre paréntesis conservamos el signo de todos sus términos; ese detalle evita la mayor parte de los errores.

Paso 3. Resolver la ecuación que queda, que ya tiene una sola incógnita.
3x + 2x + 1 = 11
5x + 1 = 11
5x = 11 - 1
5x = 10
x = 2

Paso 4. Hallar el valor de la otra incógnita.
Sustituimos x = 2 en la expresión despejada (1):
y = 2(2) + 1 = 4 + 1 = 5

Paso 5. Escribir el par ordenado completo.
La solución es (2, 5). No basta con x = 2: la solución de un sistema es la pareja de valores, no un valor suelto.

Paso 6. Verificar en AMBAS ecuaciones originales.
En (1): 5 = 2(2) + 1 = 5 ✓
En (2): 3(2) + 5 = 6 + 5 = 11 ✓
Como se cumplen las dos igualdades, (2, 5) es la solución del sistema.

SEGUNDO CASO, CON SIGNO NEGATIVO
Resolver:
(1) 2x + y = 8
(2) 3x - y = 2

Despejamos y de (1): y = 8 - 2x
Sustituimos en (2) escribiendo el paréntesis:
3x - (8 - 2x) = 2
3x - 8 + 2x = 2   ← el signo menos cambia el signo de los dos términos del paréntesis
5x - 8 = 2
5x = 10 → x = 2
Entonces y = 8 - 2(2) = 4.
Solución: (2, 4). Verificación: 2(2) + 4 = 8 ✓ y 3(2) - 4 = 2 ✓

IDEA CLAVE: sustituir significa reemplazar una incógnita por una expresión equivalente, resolver la ecuación resultante de una sola incógnita y luego completar el par ordenado, verificando siempre en las dos ecuaciones originales.
Pista 1: Antes de sustituir, elige la ecuación donde alguna incógnita tenga coeficiente 1 o -1: el despeje será más corto y con menos signos.
Pista 2: Al reemplazar una expresión con dos términos, escríbela entre paréntesis; así el signo que la antecede afecta a todos sus términos.
Retroalimentación (SOCRATIC_HINT): Antes de sustituir, revisa cómo queda despejada la incógnita en {concept}. Pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Bien: aplicaste la regla {rule} y conservaste la equivalencia entre las dos ecuaciones. Ahora verifica el par ordenado en ambas.
Gráfico cartesiano (x vs y): y = 2x + 1: y = 2.0x + 1.0; 3x + y = 11: y = -3.0x + 11.0
  Descripción accesible: Dos rectas que se cortan en el punto (2, 5): y = 2x + 1 y 3x + y = 11.

[N2.A2] Ejercicio de práctica
PRÁCTICA: RESUELVE POR SUSTITUCIÓN

Resuelve el siguiente sistema usando el método de sustitución y verifica tu respuesta en las dos ecuaciones:
(1) x + y = 10
(2) y = x + 4

Organiza tu trabajo en estos pasos:
1. La ecuación (2) ya tiene a y despejada; sustitúyela en la ecuación (1) escribiendo la expresión entre paréntesis.
2. Resuelve la ecuación de una sola incógnita que resulta.
3. Reemplaza el valor encontrado en la expresión despejada para hallar la otra incógnita.
4. Escribe el par ordenado completo y compruébalo en (1) y en (2).

Comprobación de tu resultado: en la ecuación (1), la suma de los dos valores debe dar 10; en la ecuación (2), el segundo valor debe superar al primero en 4.
Pregunta: Al resolver por sustitución el sistema x + y = 10, y = x + 4, ¿cuál es el par ordenado solución?
  a) (3, 7) (marcada como correcta)
     Explicación: Correcto: al sustituir queda x + (x + 4) = 10, es decir 2x = 6, de donde x = 3 e y = 3 + 4 = 7; el par verifica ambas ecuaciones.
  b) x = 3, sin indicar el valor de y
     Explicación: Se resolvió la ecuación resultante pero no se completó el par ordenado; un sistema de dos incógnitas se responde con los dos valores, no con uno solo.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
  c) (-3, 7)
     Explicación: El valor de y es correcto, pero al resolver 2x = 6 se cambió indebidamente el signo de x; un error de signo en el despeje produce un par que no satisface el sistema.
     Error conceptual que diagnostica: SIGN_ERROR_IN_SUBSTITUTION
Pista 1: Sustituir no es sumar: reemplaza la letra por toda la expresión, sin cambiar sus términos ni sus signos.
Pista 2: Cuando obtengas el valor de la primera incógnita, no te detengas: la solución de un sistema es un par ordenado (x, y), así que todavía falta el segundo valor.
Pista 3: Si al verificar una de las dos ecuaciones no se cumple la igualdad, revisa los signos del despeje antes de cambiar el resultado.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Recuerda que {rule} y vuelve a comprobar tu par ordenado en las dos ecuaciones.
Retroalimentación (SOCRATIC_HINT): Observa cómo queda {concept} después de sustituir y pregúntate: {guiding_question}
Gráfico cartesiano (x vs y): x + y = 10: y = -1.0x + 10.0; y = x + 4: y = 1.0x + 4.0
  Descripción accesible: Dos rectas que se cortan en (3, 7): x + y = 10 y y = x + 4.

Nodo N3: Método de igualación (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejemplo resuelto
MÉTODO DE IGUALACIÓN: EJEMPLO RESUELTO PASO A PASO

La igualación se apoya en una idea que ya usaste al despejar: si dos expresiones representan la MISMA incógnita, entonces esas dos expresiones valen lo mismo y puedo escribir una igualdad entre ellas. Como en un sistema las dos ecuaciones hablan de las mismas incógnitas, puedo despejar la misma incógnita en ambas y luego igualar.

Sistema:
(1) y = 2x + 1
(2) y = -x + 7

Paso 1. Comprueba que la MISMA incógnita esté despejada en las dos ecuaciones. Aquí ya lo está: en (1) y en (2) aparece «y» sola a la izquierda. Si no lo estuviera, primero despejarías, por ejemplo en 3x + y = 11 tendrías y = 11 - 3x.

Paso 2. Iguala las dos expresiones, porque ambas valen «y»:
2x + 1 = -x + 7

Paso 3. Resuelve la ecuación que quedó con una sola incógnita. Agrupa las x a la izquierda y los números a la derecha, cambiando el signo de lo que cambia de lado:
2x + x = 7 - 1
3x = 6
x = 2

Paso 4. Halla el valor de la otra incógnita sustituyendo x = 2 en la ecuación más sencilla (aquí sirven las dos):
y = 2(2) + 1 = 5

Paso 5. Verifica en AMBAS ecuaciones originales, no solo en una:
(1) 5 = 2(2) + 1 → 5 = 5 ✔
(2) 5 = -(2) + 7 → 5 = 5 ✔

La solución es el par ordenado (2, 5), escrito siempre con el valor de x primero.

OBSERVA: si al verificar el par falla una de las dos ecuaciones, ese par no es la solución. Antes de repetir todo el proceso, revisa el despeje (signos) y la igualación, que son los dos pasos donde más se pierden signos.
Pregunta: En el ejemplo, después de igualar 2x + 1 = -x + 7, ¿cuál es el paso correcto para agrupar los términos?
  a) 2x + x = 7 - 1, porque los términos que cambian de lado cambian de signo. (marcada como correcta)
     Explicación: Al pasar -x a la izquierda se suma 2x + x y al pasar +1 a la derecha se escribe 7 - 1; la igualdad se conserva y se llega a 3x = 6.
  b) 2x - x = 7 - 1, porque el término -x se resta en el lado izquierdo.
     Explicación: Se conserva el signo del término que cambia de lado en lugar de cambiarlo; así se pierde la equivalencia y no se obtiene el valor correcto de x.
     Error conceptual que diagnostica: SIGN_ERROR_ON_VARIABLE_TRANSPOSITION
  c) 2x + x = 7 + 1, porque el 1 pasa sumando al otro lado.
     Explicación: El término independiente +1 estaba sumando a la izquierda; al pasar a la derecha debe restar. Mantener el signo produce una ecuación distinta a la original.
     Error conceptual que diagnostica: SIGN_ERROR_ON_CONSTANT_TRANSPOSITION
Pista 1: Antes de igualar, confirma que las dos expresiones estén despejadas para la MISMA incógnita.
Pista 2: Cuando un término cambia de lado de la igualdad, cambia su signo; escribe ese paso aparte para no perderlo.
Pista 3: Sustituye el valor encontrado en las dos ecuaciones originales: si falla una, el par todavía no es la solución.
Retroalimentación (SOCRATIC_HINT): Antes de igualar, pregúntate: {guiding_question} Así confirmas que estás aplicando bien el método de {concept}.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda la regla: {rule}.
Gráfico cartesiano (x vs y): y = 2x + 1: y = 2.0x + 1.0; y = -x + 7: y = -1.0x + 7.0
  Descripción accesible: Gráfica de las rectas y = 2x + 1 y y = -x + 7 en el plano cartesiano.

[N3.A2] Ejercicio de práctica
PRACTICA: RESUELVE POR IGUALACIÓN

Antes de empezar, ten presente el orden del método: (a) despeja la MISMA incógnita en las dos ecuaciones, (b) iguala las dos expresiones, (c) resuelve la ecuación de una sola incógnita, (d) halla el valor de la otra incógnita, (e) verifica el par ordenado en las dos ecuaciones originales.

1) y = 3x - 2 ; y = x + 6
   En este sistema la incógnita y ya está despejada en las dos ecuaciones. Iguala, agrupa los términos cambiando de signo lo que pasa de lado, resuelve y completa el par ordenado.

2) x + y = 9 ; y = 2x
   Aquí solo una ecuación tiene la y despejada. Despeja y en la primera (resta x en ambos lados, y = 9 - x) y recién entonces iguala con y = 2x.

3) y = x + 5 ; 2x + y = 2
   Cuidado con los signos: al despejar y en la segunda ecuación, el término +2x cambia de signo y queda y = 2 - 2x. Un error en ese signo produce un par que no satisface el sistema.

Para cerrar, escribe en tu cuaderno una frase que explique por qué es válido igualar: ¿qué representan las dos expresiones que escribiste a cada lado de la igualdad? En los tres ejercicios, comprueba el par obtenido en las dos ecuaciones antes de darlo por bueno.
Pregunta: En el ejercicio 3, ¿cuál es la expresión correcta de y despejada a partir de 2x + y = 2?
  a) y = 2 - 2x (marcada como correcta)
     Explicación: Al restar 2x en ambos lados de la igualdad se conserva la equivalencia y queda y = 2 - 2x, lista para igualarse con y = x + 5.
  b) y = 2 + 2x
     Explicación: Se trasladó el término 2x sin cambiar su signo; con esta expresión la igualación conduce a un par que no satisface la ecuación original.
     Error conceptual que diagnostica: SIGN_CHANGE_WHEN_TRANSPOSING
  c) y = 2x - 2
     Explicación: Se invirtió el papel de los términos: el coeficiente quedó positivo y el término independiente negativo. El despeje correcto conserva el signo de cada término al cambiar de lado.
     Error conceptual que diagnostica: TERM_ORDER_SIGN_CONFUSION
Pista 1: Si una incógnita no está despejada, elige la que tenga coeficiente 1 para evitar fracciones.
Pista 2: Escribe en un renglón aparte el despeje de cada ecuación y compáralos: deben decir «lo mismo» expresado de dos formas.
Pista 3: Después de hallar el par ordenado, sustitúyelo en las dos ecuaciones originales; si falla una, revisa primero el despeje.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu par ordenado no cumple una de las ecuaciones porque {student_error}. Recuerda: {rule}.
Retroalimentación (SOCRATIC_HINT): Pregúntate: {guiding_question} Eso te ayuda a aplicar con seguridad el método de {concept}.
Gráfico cartesiano (x vs y): y = 3x - 2: y = 3.0x + -2.0; y = x + 6: y = 1.0x + 6.0
  Descripción accesible: Gráfica de las rectas y = 3x - 2 y y = x + 6 del ejercicio 1.

[N3.A3] Evaluación formativa
EVALUACIÓN FORMATIVA: ¿SE VERIFICÓ EN LAS DOS ECUACIONES?

Un estudiante resuelve por igualación el sistema:
(1) y = x + 5
(2) 2x + y = 2

Su procedimiento: despeja y en (2) y anota y = 2x + 2; luego iguala x + 5 = 2x + 2, resuelve y llega a x = 3, y = 8. Su respuesta es el par (3, 8).

Antes de elegir una opción, haz tu propia verificación: sustituye el par (3, 8) en la ecuación (1) y en la ecuación (2) por separado y anota el resultado de cada lado. Compara después con las opciones.
Pregunta: ¿Qué muestra la verificación del par (3, 8) en el sistema formado por y = x + 5 y 2x + y = 2?
  a) Que (3, 8) no es la solución: cumple la primera ecuación (8 = 3 + 5), pero en la segunda 2(3) + 8 = 14, que no es 2. (marcada como correcta)
     Explicación: La solución de un sistema debe satisfacer las dos ecuaciones a la vez. La verificación en (2) revela el error de signo cometido al despejar y en esa ecuación.
  b) Que (3, 8) sí es la solución, porque cumple la primera ecuación del sistema.
     Explicación: Cumplir una sola ecuación significa que el punto está en una de las rectas, pero no en la otra; un punto de una sola recta no resuelve el sistema.
     Error conceptual que diagnostica: VERIFY_IN_ONE_EQUATION_ONLY
  c) Que el sistema no tiene solución, porque los resultados de la verificación son distintos.
     Explicación: Que un par candidato falle no significa que el sistema sea incompatible: solo indica que ese par no es el correcto o que hubo un error algebraico en el despeje o en la igualación.
     Error conceptual que diagnostica: CONFUSE_VERIFICATION_FAILURE_WITH_INCONSISTENT_SYSTEM
Pista 1: Sustituye el par en cada ecuación por separado y compara el valor que obtienes con el segundo miembro.
Pista 2: Un par ordenado es solución del sistema solo si hace verdaderas las dos ecuaciones al mismo tiempo.
Pista 3: Si una ecuación falla, revisa primero el despeje: ¿cambió de signo el término que pasó al otro lado?
Retroalimentación (CORRECT_REINFORCEMENT): ¡Bien! Comprobar el par en ambas ecuaciones confirma que aplicaste correctamente el método de {concept}.
Retroalimentación (MISCONCEPTION_REMEDIATION): El par falla en una de las ecuaciones porque {student_error}. Recuerda: {rule}.
Gráfico cartesiano (x vs y): y = x + 5: y = 1.0x + 5.0; y = 2 - 2x: y = -2.0x + 2.0
  Descripción accesible: Gráfica de las rectas y = x + 5 y y = 2 - 2x del sistema que se evalúa.

Nodo N4: Método de eliminación (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
MÉTODO DE ELIMINACIÓN: EJEMPLO RESUELTO PASO A PASO

Idea central: en un sistema, si las dos ecuaciones presentan el MISMO coeficiente para una de las incógnitas, puedo sumarlas o restarlas para que esa incógnita desaparezca. Lo nuevo respecto a sustitución e igualación es que ahora, en lugar de despejar, transformo las ecuaciones hasta que los coeficientes coincidan.

Sistema:
(1) 3x + 2y = 12
(2) 2x + 3y = 13

Paso 1. Alinea los términos: las x en una columna, las y en otra y los números a la derecha del signo igual. Si una ecuación viene desordenada, reordénala antes de operar.

Paso 2. Elige la incógnita que vas a eliminar y busca el mínimo común múltiplo de sus coeficientes. Para eliminar y: coeficientes 2 y 3, mcm = 6.

Paso 3. Multiplica TODA la ecuación (1) por 3: 9x + 6y = 36. Multiplica TODA la ecuación (2) por 2: 4x + 6y = 26. Multiplicar una ecuación completa por un número distinto de cero no cambia su conjunto solución.

Paso 4. Como los coeficientes de y quedaron con el mismo signo (+6 y +6), RESTA las ecuaciones nuevas:
(9x + 6y) - (4x + 6y) = 36 - 26
5x = 10
x = 2
Si los coeficientes hubieran quedado con signos opuestos, SUMARÍAS en lugar de restar.

Paso 5. Sustituye x = 2 en una de las ecuaciones originales, por ejemplo (1):
3(2) + 2y = 12, luego 6 + 2y = 12, luego 2y = 6, luego y = 3.

Paso 6. Verifica en las DOS ecuaciones originales, no solo en una:
(1) 3(2) + 2(3) = 6 + 6 = 12, correcto.
(2) 2(2) + 3(3) = 4 + 9 = 13, correcto.

La solución es el par ordenado (2, 3). En la gráfica corresponde al punto donde se cortan las dos rectas.

Errores frecuentes que conviene vigilar: olvidar multiplicar también el término independiente; aplicar el signo menos solo al primer término al restar; no alinear las variables antes de sumar o restar.
Pista 1: Antes de operar, ordena las dos ecuaciones en columnas: x, y, número.
Pista 2: Si restas una ecuación completa, el signo menos afecta a TODOS los términos del paréntesis.
Pista 3: Comprueba siempre el par ordenado en las dos ecuaciones originales, nunca en una sola.
Retroalimentación (SOCRATIC_HINT): Recuerda que {rule}. Antes de sumar o restar, pregúntate: {guiding_question}
Gráfico cartesiano (x vs y): 3x + 2y = 12: y = -1.5x + 6.0; 2x + 3y = 13: y = -0.6667x + 4.3333
  Descripción accesible: Dos rectas que se cortan en el primer cuadrante: 3x + 2y = 12 y 2x + 3y = 13.

[N4.A2] Ejercicio de práctica
PRÁCTICA: ELIMINACIÓN CON MULTIPLICACIÓN DE LAS DOS ECUACIONES

Resuelve el siguiente sistema por el método de eliminación y verifica la solución en las dos ecuaciones.

(1) 3x + 2y = 14
(2) 2x + 5y = 24

Pasos sugeridos:
1. Alinea las variables y los términos independientes en columnas.
2. Elige la incógnita que vas a eliminar. Para eliminar y, los coeficientes son 2 y 5; su mcm es 10. Para eliminar x, los coeficientes son 3 y 2; su mcm es 6.
3. Multiplica TODA la ecuación (1) por 5 y TODA la ecuación (2) por 2. Escribe las dos ecuaciones nuevas antes de operar con ellas.
4. Decide si debes sumar o restar según el signo de los coeficientes que igualaste.
5. Halla el valor de la incógnita que quedó y sustitúyelo en la ecuación más sencilla para encontrar la otra.
6. Verifica el par ordenado en (1) y en (2). Si falla en alguna, revisa la multiplicación y los signos antes de continuar.

Escribe tu procedimiento completo, no solo la respuesta: el objetivo es aplicar el método paso a paso.
Pregunta: ¿Cuál es el par ordenado que satisface el sistema 3x + 2y = 14 y 2x + 5y = 24?
  a) (x, y) = (2, 4), porque cumple las dos ecuaciones (marcada como correcta)
     Explicación: Correcto: al multiplicar (1) por 5 y (2) por 2 se obtienen 15x + 10y = 70 y 4x + 10y = 48; al restar queda 11x = 22, es decir x = 2, y sustituyendo se obtiene y = 4. El par (2, 4) verifica ambas ecuaciones.
  b) (x, y) = (4, 2), porque son los mismos números en otro orden
     Explicación: Se invierte el orden del par ordenado: el primer valor corresponde siempre a x y el segundo a y. Al comprobar (4, 2) en la ecuación (1) se obtiene 16, no 14, así que no es solución.
     Error conceptual que diagnostica: CONFUSE_COORDINATE_ORDER
  c) (x, y) = (-2, 4), porque al restar cambia el signo de x
     Explicación: El signo negativo aparece al restar ecuaciones sin distribuir el signo menos en todos los términos, o al despejar. El par (-2, 4) no satisface la ecuación (1): 3(-2) + 2(4) = 2, no 14.
     Error conceptual que diagnostica: ELIMINATION_SIGN_ERROR
  d) x = 2; no hace falta calcular y para resolver el sistema
     Explicación: La solución de un sistema con dos incógnitas es un par ordenado: hay que determinar los dos valores y verificarlos en ambas ecuaciones. Quedarse en una sola incógnita deja la solución incompleta.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
Pista 1: Multiplica cada ecuación por el coeficiente que la otra tiene para la incógnita que quieres eliminar.
Pista 2: Si los coeficientes igualados tienen signos opuestos, suma las ecuaciones; si tienen el mismo signo, réstalas.
Pista 3: Sustituye el valor encontrado en la ecuación con coeficientes más pequeños y verifica en las dos ecuaciones.
Retroalimentación (SOCRATIC_HINT): Para aplicar {concept}, revisa si los coeficientes de la incógnita elegida ya coinciden. Si no coinciden, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Recuerda que {rule}.
Gráfico cartesiano (x vs y): 3x + 2y = 14: y = -1.5x + 7.0; 2x + 5y = 24: y = -0.4x + 4.8
  Descripción accesible: Dos rectas del sistema de práctica: 3x + 2y = 14 y 2x + 5y = 24, que se cortan en un punto del primer cuadrante.

[N4.A3] Evaluación formativa
EVALUACIÓN FORMATIVA: RESOLUCIÓN COMPLETA Y VERIFICACIÓN

Resuelve el sistema aplicando el método de eliminación y verifica la solución en las dos ecuaciones originales.

(1) 4x + 3y = 11
(2) 2x - 5y = -1

Procedimiento esperado:
1. Alinea los términos de las dos ecuaciones.
2. Elige la incógnita a eliminar y calcula el mcm de sus coeficientes (para x, mcm de 4 y 2 es 4; para y, mcm de 3 y 5 es 15).
3. Multiplica TODA la ecuación necesaria y, si corresponde, resta distribuyendo el signo menos en todos los términos.
4. Halla el valor de una incógnita y sustitúyelo para obtener la otra.
5. Verifica el par ordenado en (1) y en (2). Si no cumple alguna de las dos, la solución no es válida y debe revisarse el proceso.

Selecciona la opción que presenta la solución completa y verificada del sistema.
Pregunta: ¿Cuál es el par ordenado solución del sistema 4x + 3y = 11 y 2x - 5y = -1, verificado en ambas ecuaciones?
  a) (x, y) = (2, 1), porque 4(2) + 3(1) = 11 y 2(2) - 5(1) = -1 (marcada como correcta)
     Explicación: Correcto: al multiplicar (2) por 2 se obtiene 4x - 10y = -2; al restar de (1) queda 13y = 13, es decir y = 1, y sustituyendo se obtiene x = 2. El par (2, 1) cumple las dos ecuaciones originales.
  b) (x, y) = (1, 2), porque el primer valor hallado va primero
     Explicación: Se confunde el orden del par ordenado o se asignan los valores hallados a la incógnita equivocada. Al comprobar (1, 2) en la ecuación (1) se obtiene 10, no 11.
     Error conceptual que diagnostica: CONFUSE_COORDINATE_ORDER
  c) (x, y) = (2, -1), porque al despejar la y cambia de signo
     Explicación: Proviene de un error de signo al sustituir o al trasponer términos: al reemplazar x = 2 en (1) queda 3y = 3, de donde y = +1. El par (2, -1) no satisface la ecuación (2).
     Error conceptual que diagnostica: SIGN_ERROR_IN_SUBSTITUTION
  d) x = 2; con ese valor ya está resuelto el sistema
     Explicación: Se resuelve solo una de las dos incógnitas. La solución de un sistema es el par ordenado completo y debe verificarse en las dos ecuaciones originales.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
Pista 1: Multiplica la ecuación (2) por 2 para igualar los coeficientes de x y luego decide si sumas o restas.
Pista 2: Al restar, coloca paréntesis y aplica el signo menos a cada término del segundo paréntesis.
Pista 3: Un par ordenado solo es solución si satisface las DOS ecuaciones; compruébalo antes de elegir.
Retroalimentación (CORRECT_REINFORCEMENT): Excelente: aplicaste {concept} y verificaste la solución en las dos ecuaciones. Para consolidar, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta muestra que {student_error}. Vuelve al paso correspondiente y recuerda que {rule}.
Gráfico cartesiano (x vs y): 4x + 3y = 11: y = -1.3333x + 3.6667; 2x - 5y = -1: y = 0.4x + 0.2
  Descripción accesible: Rectas de las ecuaciones 4x + 3y = 11 y 2x - 5y = -1, que se cortan en un punto del primer cuadrante.

Nodo N5: Refuerzo del método de sustitución (nivel de Bloom declarado: Comprender)

[N5.A1] Explicación teórica
RECORDEMOS: DESPEJAR UNA INCÓGNITA Y SUSTITUIRLA

Para resolver un sistema con el método de sustitución necesitamos dos habilidades básicas.

1) DESPEJAR. Despejar una incógnita es dejarla sola a un lado de la igualdad usando operaciones inversas en AMBOS lados. Si la ecuación es x + y = 7, resto y en los dos miembros y obtengo y = 7 - x. La expresión (7 - x) representa exactamente la misma cantidad que y: no es un valor fijo, cambia según el valor de x.

2) SUSTITUIR. Sustituir es reemplazar una incógnita por la expresión equivalente que encontraste, pero en la OTRA ecuación del sistema. Si el sistema es:
(1) x + y = 7
(2) 2x + y = 10
De (1) tengo y = 7 - x. En (2) reemplazo y por (7 - x) y escribo la expresión entre paréntesis para conservar todos sus signos:
2x + (7 - x) = 10

3) RESOLVER Y COMPLETAR. 2x + 7 - x = 10, entonces x + 7 = 10, entonces x = 3. Todavía falta la otra incógnita: sustituyo x = 3 en y = 7 - x y obtengo y = 7 - 3 = 4. El par ordenado es (3, 4).

4) VERIFICAR EN LAS DOS ECUACIONES. En (1): 3 + 4 = 7 ✓. En (2): 2(3) + 4 = 10 ✓.

Señales de alerta frecuentes: quedarse solo con el valor de x y no calcular la otra incógnita; olvidar el paréntesis y cambiar signos al sustituir; o sustituir en la misma ecuación de donde se despejó, con lo que no se avanza.
Pista 1: Antes de sustituir, revisa que la expresión despejada esté entre paréntesis.
Pista 2: Al terminar, pregúntate: ¿ya tengo los dos valores del par ordenado?
Pista 3: Verifica el par ordenado en las dos ecuaciones originales, no en las modificadas.
Retroalimentación (SOCRATIC_HINT): Recuerda que {concept} exige reemplazar la incógnita en la otra ecuación. {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): El error que aparece es {student_error}. Vuelve a aplicar esta regla: {rule}.
Gráfico cartesiano (x vs y): y = 7 - x  (de x + y = 7): y = -1.0x + 7.0; y = -2x + 10  (de 2x + y = 10): y = -2.0x + 10.0
  Descripción accesible: Dos rectas que se cortan en el punto (3, 4): y = 7 - x y y = -2x + 10.

[N5.A2] Analogía contextual
ANALOGÍA: CAMBIAR UN BILLETE POR MONEDAS

Imagina que en la tienda del barrio un cuaderno cuesta "un billete de 5". Puedes pagarlo con ese billete o con cinco monedas de 1: el valor es el mismo, solo cambia la forma de escribirlo. Nadie diría que pagaste dos cosas distintas.

En el método de sustitución pasa algo parecido. Si en una ecuación descubriste que y = 7 - x, entonces "y" y "7 - x" son dos formas de escribir la misma cantidad. Por eso puedes cambiar una por otra en cualquier otra ecuación del sistema sin alterar el valor de la igualdad: 2x + y = 10 se convierte en 2x + (7 - x) = 10.

Dos cuidados al hacer el cambio:
- Guarda la expresión entre paréntesis, como cuando envuelves las monedas en una funda: así los signos viajan juntos y no se pierde ninguno.
- Cambia la incógnita en la OTRA ecuación. Si la reemplazas en la misma ecuación de donde salió, es como cambiar el billete por monedas para pagar el mismo billete: no avanzas.

Y al final, igual que revisas tu vuelto, verifica el par ordenado en las dos ecuaciones originales.
Pista 1: Piensa qué cantidad representa la incógnita que vas a reemplazar antes de escribirla.
Pista 2: Encierra entre paréntesis la expresión que sustituyes para no perder signos.
Retroalimentación (SOCRATIC_HINT): Si cambias un billete por monedas de igual valor, la compra no cambia. ¿Qué significa eso para {concept}? {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien: sustituir es solo cambiar una cantidad por su forma equivalente. Sigue con {concept} paso a paso.
Gráfico cartesiano (x vs y): y = 7 - x  (la forma equivalente): y = -1.0x + 7.0; 2x + y = 10 como y = -2x + 10: y = -2.0x + 10.0
  Descripción accesible: Rectas y = 7 - x y y = -2x + 10, que se cruzan en (3, 4).
</camino>
```

---

## CAL-08 (nodo)

```text
<referencia_curricular>
Destreza CN.4.4.10 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 209. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.4.10: Investigar en forma documental sobre el cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formular hipótesis sobre sus causas y registrar evidencias sobre la actividad humana y el impacto de esta en el clima.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Investigar las causas y evidencias del cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formulando hipótesis y registrando evidencias sobre la actividad humana y su impacto en el clima.
Nivel de Bloom objetivo: Analizar
- N1: Causas y evidencias del cambio climático (Comprender; Explicación teórica, Analogía contextual)
- N2: Interpretar evidencias del retroceso de glaciares y hielo (Analizar; Ejemplo resuelto)
- N3: Práctica: analizar datos de pérdida de hielo (Aplicar; Ejercicio de práctica)
- N4: Evaluación formativa: causas y evidencias (Analizar; Evaluación formativa)
- N5: Síntesis: formular hipótesis con evidencias (Evaluar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Práctica: analizar datos de pérdida de hielo (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejercicio de práctica
Analiza la siguiente tabla hipotética sobre un casquete polar: Año 2000: 1000 km³ de hielo; Año 2010: 950 km³; Año 2020: 880 km³. La temperatura media anual del área aumentó de -8 °C a -6,5 °C en el mismo período. Responde: ¿qué evidencia indica pérdida de masa de hielo y qué relación puede establecerse con la temperatura?
Pista 1: Calcula la diferencia entre el primer y el último dato.
Pista 2: No afirmes causalidad absoluta solo con una tabla; habla de relación o hipótesis.
Retroalimentación (MISCONCEPTION_REMEDIATION): Parece que confundiste {student_error}. Recuerda: {rule}. Intenta responder nuevamente: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Para analizar {concept}, compara los datos inicial y final, calcula la diferencia y luego interpreta la tendencia.
</nodo>
```

---

## CAL-10 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.21 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.21: Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números racionales, incluyendo denominadores, y comprobar la solución.
Nivel de Bloom objetivo: Aplicar
- N1: Propiedades de la igualdad y equivalencia de ecuaciones (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Resolver ecuaciones de primer grado en Z (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Refuerzo: distributiva completa y manejo de signos (Comprender; Explicación teórica, Ejemplo resuelto)
- N4: Ecuaciones con denominadores en Q (Aplicar; Explicación teórica, Ejemplo resuelto, Ejercicio de práctica)
- N5: Refuerzo: operaciones con fracciones en ecuaciones (Comprender; Explicación teórica, Ejemplo resuelto)
- N6: Comprobar la solución y resolver problemas sencillos (Aplicar; Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: rama de remediación (si el dominio es LT 0.6)
- N2 → N4: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: rama de remediación (si el dominio es LT 0.6)
- N4 → N6: prerrequisito
- N5 → N6: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N1: Propiedades de la igualdad y equivalencia de ecuaciones (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Una ecuación es una igualdad entre dos expresiones que contiene una incógnita, por ejemplo 4x - 3 = 9. Resolverla significa encontrar el valor de la incógnita que hace verdadera la igualdad, es decir, su solución.

Dos ecuaciones son EQUIVALENTES cuando tienen exactamente la misma solución, aunque se vean distintas. Para pasar de una ecuación a otra equivalente usamos dos propiedades de la igualdad (M.4.1.10):

1) Propiedad de la adición: si a = b, entonces a + c = b + c y también a - c = b - c. Podemos sumar o restar el mismo número (o la misma expresión) en los DOS miembros y la igualdad se conserva.
2) Propiedad de la multiplicación: si a = b y c es distinto de 0, entonces a · c = b · c y también a ÷ c = b ÷ c. Podemos multiplicar o dividir los DOS miembros por el mismo número distinto de cero y la igualdad se conserva.

Veamos el proceso completo: de 4x - 3 = 9 se obtiene 4x = 12 sumando 3 en ambos miembros (propiedad de la adición); luego se obtiene x = 3 dividiendo ambos miembros para 4 (propiedad de la multiplicación). Las tres ecuaciones —4x - 3 = 9, 4x = 12 y x = 3— son equivalentes, y la solución se comprueba sustituyendo: 4(3) - 3 = 9.

Atención a un detalle importante: la idea de que "un término pasa al otro lado cambiando de signo" funciona como atajo solo cuando el término se suma o se resta; si un número multiplica a la incógnita, no "pasa restando", sino que se divide en ambos miembros. Y cuando un número multiplica a una suma entre paréntesis, la propiedad distributiva debe aplicarse a todos los términos del paréntesis, no solo al primero.
Pregunta: Al pasar de 4x - 3 = 9 a 4x = 12, ¿qué transformación se aplicó y por qué la nueva ecuación es equivalente?
  a) Se sumó 3 en ambos miembros aplicando la propiedad de la adición de la igualdad. (marcada como correcta)
     Explicación: Correcto: al sumar el mismo valor en los dos miembros la igualdad se conserva, por eso 4x - 3 = 9 y 4x = 12 tienen la misma solución x = 3.
  b) Se restó 3 en ambos miembros aplicando la propiedad de la adición de la igualdad.
     Explicación: El estudiante reconoce que hay una operación en los dos miembros, pero confunde la operación inversa: restar 3 llevaría a 4x - 6 = 6, no a 4x = 12.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
  c) El -3 pasó al segundo miembro cambiando de signo, sin operar en el primer miembro.
     Explicación: Se describe el atajo de transposición como si fuera una regla mágica independiente de las propiedades; el resultado coincide aquí, pero la justificación es inválida y falla cuando el coeficiente multiplica a la incógnita.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  d) No se aplicó ninguna transformación, porque al escribir la ecuación de otra forma deja de ser la misma.
     Explicación: Se niega la equivalencia de ecuaciones: se cree que solo la ecuación original es válida y no se comprende que las propiedades de la igualdad producen ecuaciones distintas con la misma solución.
     Error conceptual que diagnostica: EQUIVALENCE_NOT_PRESERVED
Pista 1: Una transformación es válida solo si se aplica exactamente la misma operación en los dos miembros de la igualdad.
Pista 2: ¿Qué operación necesitas para que el término independiente desaparezca del lado de la incógnita?
Pista 3: Si la incógnita está multiplicada por un número, ¿qué operación la deja sola?
Retroalimentación (SOCRATIC_HINT): Para transformar {concept} sin perder la solución, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Bien pensado: aplicaste {rule} y obtuviste una ecuación equivalente a {concept}. Comprueba la solución sustituyéndola.

[N1.A2] Analogía contextual
Imagina una balanza antigua de dos platos que está perfectamente equilibrada: en el plato izquierdo hay cuatro cajas iguales y se han retirado 3 pesas de 1 gramo; en el plato derecho hay 9 pesas de 1 gramo. Esa balanza equilibrada es tu ecuación 4x - 3 = 9.

Si agregas 3 pesas a cada plato, la balanza sigue equilibrada: eso es sumar 3 en ambos miembros y llegar a 4x = 12. Si repartes lo que hay en cada plato en 4 grupos iguales —es decir, divides ambos platos para 4— el equilibrio se mantiene y descubres que cada caja pesa 3 gramos, o sea x = 3.

La analogía también muestra los errores: si agregas pesas solo a un plato, la balanza se inclina y deja de ser útil para comparar; si quitas un denominador "sumando" en lugar de multiplicar los dos platos, el desequilibrio aparece igual. La balanza no adivina: solo se mantiene equilibrada cuando haces en los dos lados exactamente lo mismo.
Pregunta: En la balanza que representa 4x - 3 = 9, ¿qué acción mantiene el equilibrio y a qué ecuación conduce?
  a) Agregar 3 pesas a cada plato, lo que da 4x = 12. (marcada como correcta)
     Explicación: Correcto: agregar la misma cantidad en ambos platos corresponde a sumar 3 en los dos miembros y conserva el equilibrio, produciendo una ecuación equivalente.
  b) Agregar 3 pesas solo al plato derecho, lo que da 4x = 12.
     Explicación: El estudiante obtiene el número correcto pero operando en un solo miembro; en la balanza esto inclina el instrumento y revela que la igualdad ya no se conserva.
     Error conceptual que diagnostica: ONE_SIDE_OPERATION_ERROR
  c) Quitar 3 pesas a cada plato, lo que da 4x = 6.
     Explicación: Se elige la operación inversa a la necesaria: el -3 se elimina sumando 3, no restando 3, porque restar aumenta el desequilibrio del lado izquierdo.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: ¿Qué le ocurre a la balanza si cambias solo uno de los platos?
Pista 2: Si divides el contenido de un plato en 4 partes, ¿qué debes hacer en el otro plato para conservar el equilibrio?
Retroalimentación (MISCONCEPTION_REMEDIATION): Ocurrió esto: {student_error}. Vuelve a la imagen de la balanza: {rule}. Pregúntate: {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas por buen camino al analizar {concept} con la balanza; revisa cada paso y verás cómo el equilibrio te guía.

[N1.A3] Evaluación formativa
Lee con atención y elige la opción que muestra una ecuación equivalente a 5x - 8 = 12 junto con la justificación correcta de la transformación aplicada. Recuerda que una transformación conserva la solución solo si se aplica la misma operación en los dos miembros de la igualdad.
Pregunta: ¿Cuál de estas ecuaciones es equivalente a 5x - 8 = 12 y está justificada correctamente?
  a) 5x = 20, porque se sumó 8 en los dos miembros de la igualdad. (marcada como correcta)
     Explicación: Correcto: al sumar 8 en ambos miembros se aplica la propiedad de la adición de la igualdad y se obtiene una ecuación equivalente, cuya solución sigue siendo x = 4.
  b) 5x = 4, porque se restó 8 en los dos miembros de la igualdad.
     Explicación: Se aplicó la operación inversa: restar 8 profundiza la resta en lugar de eliminarla; la transformación es válida como procedimiento, pero conduce a 5x - 16 = 4 y no a la solución buscada.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
  c) 5x = 4, porque el -8 pasa al otro miembro cambiando de signo y queda 12 - 8.
     Explicación: El estudiante usa la transposición como regla memorizada sin operar en ambos miembros; además, cambiar el signo del -8 no produce una resta en el segundo miembro, por lo que la equivalencia no se justifica.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  d) x = 4, porque el 5 pasa al otro miembro restándolo y queda 12 - 8.
     Explicación: El resultado numérico es correcto, pero la justificación es inválida: un factor no se transpone restando, se divide en ambos miembros; se confunde el atajo de la adición con la propiedad de la multiplicación.
     Error conceptual que diagnostica: TRANSPOSITION_WITHOUT_INVERSE_OPERATION
Pista 1: Fíjate si la operación descrita se aplicó en los dos miembros o en uno solo.
Pista 2: El 8 está restando en el primer miembro: ¿qué operación lo elimina sin romper la igualdad?
Pista 3: Comprueba: si x = 4, ¿cuánto vale 5x - 8?
Retroalimentación (SOCRATIC_HINT): Revisa tu elección sobre {concept}: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}. Antes de volver a intentarlo, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Excelente: identificaste una ecuación equivalente a {concept} y justificaste la transformación con {rule}. Comprueba la solución para confirmarlo.
</nodo>
```

---

## CAL-26 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.56 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.56: Resolver y plantear problemas de texto con enunciados que involucren funciones lineales y sistemas de dos ecuaciones lineales con dos incógnitas; e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.55 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.55: Resolver un sistema de dos ecuaciones lineales con dos incógnitas de manera algebraica, utilizando los métodos de determinante (Cramer), de igualación, y de eliminación gaussiana. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Plantear y resolver problemas de texto mediante sistemas de dos ecuaciones lineales con dos incógnitas, interpretando y juzgando la validez de la solución en contexto.
Nivel de Bloom objetivo: Analizar
- N1: Definir variables y relaciones en problemas de texto (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Plantear sistemas de dos ecuaciones lineales desde un enunciado (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Resolver sistemas lineales por igualación, eliminación y Cramer (Aplicar; Explicación teórica, Ejemplo resuelto, Ejercicio de práctica)
- N4: Remediar errores de signo y eliminación al resolver sistemas (Comprender; Explicación teórica, Ejercicio de práctica, Evaluación formativa)
- N5: Interpretar y juzgar la validez de soluciones en contexto (Analizar; Analogía contextual, Evaluación formativa, Ejercicio de práctica)
- N6: Analizar problemas completos con sistemas de ecuaciones (Analizar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N5: prerrequisito
- N5 → N6: prerrequisito
- N3 → N4: rama de remediación (si el dominio es LT 0.5)
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Resolver sistemas lineales por igualación, eliminación y Cramer (nivel de Bloom declarado: Aplicar)

[N3.A1] Explicación teórica
Resolver un sistema de dos ecuaciones lineales con dos incógnitas (M.4.1.55) significa encontrar el par ordenado (x, y) que satisface AMBAS ecuaciones a la vez. Antes de elegir un método, ordena cada ecuación en la forma ax + by = c, con las variables alineadas en el mismo orden: primero x, luego y, y al final la constante. Esa alineación evita la mayoría de los errores de signo.

Método de igualación:
1) Despeja la misma incógnita en las dos ecuaciones.
2) Iguala las dos expresiones obtenidas: queda una ecuación con una sola incógnita.
3) Resuelve esa ecuación y sustituye el valor hallado en cualquiera de los despejes para obtener la otra incógnita.
4) Escribe el par ordenado y verifica en las dos ecuaciones originales.

Método de eliminación (reducción):
1) Alinea los términos ax + by = c en ambas ecuaciones.
2) Multiplica una o ambas ecuaciones por un número para que los coeficientes de una incógnita sean opuestos, por ejemplo +3 y −3.
3) Suma miembro a miembro: esa incógnita se elimina.
4) Resuelve la ecuación resultante, sustituye y obtén la otra incógnita.
5) Cuida los signos: al multiplicar una ecuación completa por un número negativo cambia el signo de TODOS sus términos, incluida la constante.

Método de determinantes (Cramer):
para a₁x + b₁y = c₁ y a₂x + b₂y = c₂, con Δ = a₁b₂ − a₂b₁ distinto de cero, se tiene x = (c₁b₂ − c₂b₁) / Δ y también y = (a₁c₂ − a₂c₁) / Δ. Si Δ = 0 el sistema no tiene solución única: las rectas son paralelas o coincidentes.

Interpretación gráfica: cada ecuación es una recta y el par ordenado solución es su punto de intersección. En la gráfica de ejemplo las rectas se cruzan en (4, 3), solución del sistema formado por 2x + y = 11 y x − y = 1.

Verificación obligatoria: sustituye x e y en las DOS ecuaciones originales. Si una sola no se cumple, el par ordenado no es solución y conviene revisar el procedimiento, empezando por la alineación y los signos.
Pista 1: Antes de resolver, reescribe cada ecuación como ax + by = c para alinear los términos.
Pista 2: Si una ecuación tiene un término negativo, multiplícala por −1 y revisa cómo cambian todos sus términos.
Retroalimentación (SOCRATIC_HINT): Para aplicar {concept} con seguridad, pregúntate: {guiding_question}
Gráfico cartesiano (x vs y): 2x + y = 11: y = -2.0x + 11.0; x - y = 1: y = 1.0x + -1.0
  Descripción accesible: Dos rectas que se cruzan en el punto (4, 3), solución del sistema.

[N3.A2] Ejemplo resuelto
Resolvamos por eliminación el sistema planteado desde un enunciado: dos números suman 11 y su diferencia es 1.

Paso 1 — Traducir y alinear. Sea x el número mayor y y el número menor:
(1) x + y = 11
(2) x − y = 1
Los términos ya están alineados: x con x, y con y, constantes al final.

Paso 2 — Observar los coeficientes. En (1) el coeficiente de y es +1 y en (2) es −1: son opuestos, así que sumar las ecuaciones elimina y sin multiplicar nada.

Paso 3 — Sumar miembro a miembro:
(x + x) + (y − y) = 11 + 1, de donde 2x = 12 y x = 6.

Paso 4 — Sustituir en una ecuación original. En (1): 6 + y = 11, entonces y = 5.

Paso 5 — Verificar en LAS DOS ecuaciones originales:
(1) 6 + 5 = 11, correcto.
(2) 6 − 5 = 1, correcto.

Paso 6 — Escribir la respuesta en contexto: los números son 6 y 5. El par ordenado (6, 5) es la solución.

Contraste con Cramer: aquí a₁ = 1, b₁ = 1, c₁ = 11; a₂ = 1, b₂ = −1, c₂ = 1. Entonces Δ = (1)(−1) − (1)(1) = −2; x = (11·(−1) − 1·1) / (−2) = (−12) / (−2) = 6; y = (1·1 − 1·11) / (−2) = (−10) / (−2) = 5. Se obtiene el mismo par ordenado.

Observa en la gráfica que las dos rectas se cortan en (6, 5): ese punto es la única solución del sistema.
Pista 1: Antes de multiplicar una ecuación para eliminar, compara los coeficientes de una misma incógnita: ¿son iguales u opuestos?
Pista 2: Si al sustituir una ecuación no se cumple, revisa primero si cambiaste el signo de todos los términos.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Aplica esta regla: {rule}
Gráfico cartesiano (x vs y): x + y = 11: y = -1.0x + 11.0; x - y = 1: y = 1.0x + -1.0
  Descripción accesible: Rectas x + y = 11 y x - y = 1 que se cortan en (6, 5).

[N3.A3] Ejercicio de práctica
Resuelve el sistema y comprueba tu respuesta:
(1) 3x + 2y = 16
(2) x − 2y = 0

Consigna de trabajo:
1) Alinea los términos y elige un método (igualación, eliminación o Cramer). Justifica brevemente por qué lo eliges.
2) Indica el par ordenado (x, y) que obtienes.
3) Verifica sustituyendo en las dos ecuaciones originales; escribe la comprobación completa.
4) Interpreta el resultado en la gráfica: ¿en qué punto se cortan las dos rectas?

Pista de control: fíjate en los coeficientes de y en las dos ecuaciones. ¿Qué ocurre si las sumas directamente?

Errores frecuentes que debes evitar: cambiar el signo solo al primer término de una ecuación al multiplicarla, y detenerte cuando hallas una incógnita sin completar el par ordenado. Un par ordenado incompleto no es la solución del sistema.
Pista 1: Compara los coeficientes de y: +2 y −2. ¿Qué operación entre las ecuaciones los elimina?
Pista 2: Después de obtener x, sustituye en la ecuación más sencilla y luego comprueba también en la otra.
Pista 3: Si un valor no satisface una de las ecuaciones originales, el error suele estar en un signo o en una multiplicación parcial de la ecuación.
Retroalimentación (SOCRATIC_HINT): Para avanzar con {concept}, considera esto: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Lograste el par ordenado y lo verificaste en ambas ecuaciones; recuerda que {rule}
Gráfico cartesiano (x vs y): 3x + 2y = 16: y = -1.5x + 8.0; x - 2y = 0: y = 0.5x + 0.0
  Descripción accesible: Rectas 3x + 2y = 16 y x - 2y = 0 que se cortan en (4, 2).
</nodo>
```

---

## CAL-01 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.9 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.9: Experimentar con la densidad de objetos sólidos, líquidos y gaseosos, al pesar, medir y registrar los datos de masa y volumen, y comunicar los resultados.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Explicar la densidad como propiedad intensiva a partir de mediciones de masa y volumen en sólidos, líquidos y gases.
Nivel de Bloom objetivo: Aplicar
- N1: Medición de masa y volumen (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: La densidad como propiedad intensiva (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N3: Cálculo de densidad a partir de masa y volumen (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N4: Densidad en sólidos, líquidos y gases (Aplicar; Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo: la densidad no depende del tamaño (Comprender; Analogía contextual, Explicación teórica)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.6)
</resumen_del_camino>

<nodo>
Nodo N5: Refuerzo: la densidad no depende del tamaño (nivel de Bloom declarado: Comprender)

[N5.A1] Analogía contextual
ANALOGÍA: LAS PORCIONES DE UN PASTEL

Imagina un pastel de chocolate cortado en porciones de distinto tamaño. Una porción pequeña tiene menos masa y menos volumen que una porción grande, pero al probar un bocado de cualquiera de las dos el sabor es el mismo: la receta tiene la misma proporción de ingredientes por cada bocado.

LO MISMO PASA CON UN MATERIAL

Toma un bloque de plastilina y córtalo por la mitad. Cada trozo tiene la mitad de masa y también la mitad de volumen. Si divides masa entre volumen en cada trozo, obtienes el mismo número: la densidad no cambió. La densidad es como la «receta» del material: indica cuánta masa hay en cada unidad de volumen, no cuánta masa hay en total.

OTRO EJEMPLO COTIDIANO

Un vaso con agua y una piscina llena de agua tienen cantidades muy distintas de líquido; sin embargo, en ambos casos 1 cm³ de agua tiene 1 g de masa. El tamaño del recipiente cambia la masa y el volumen, pero no la densidad del agua.

PARA PENSAR

Cuando el trozo es más grande, la masa crece y el volumen crece en la misma proporción; por eso el cociente m ÷ V se mantiene constante. Compara siempre por unidad de volumen (1 cm³ o 1 mL) y no por el tamaño total del objeto.
Pista 1: Pregúntate qué cantidad de masa hay en 1 cm³ de cada trozo, no en el trozo completo.
Pista 2: Si divides el material en dos, la masa y el volumen se reducen a la mitad: ¿qué le pasa al cociente entre ellos?
Retroalimentación (SOCRATIC_HINT): Piensa en dos porciones de pastel de distinto tamaño: aunque una sea más grande, el sabor por bocado es el mismo. Si comparas la masa de 1 cm³ de cada trozo, ¿qué relación tiene eso con {concept}? {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Bien! Acabas de reconocer que {concept} no depende del tamaño de la muestra.

[N5.A2] Explicación teórica
¿POR QUÉ LA DENSIDAD NO DEPENDE DEL TAMAÑO?

La densidad es la masa contenida en cada unidad de volumen: d = m ÷ V. Es una propiedad intensiva, es decir, una característica propia de la sustancia que no cambia cuando se toma una muestra más grande o más pequeña.

CONTRAPUESTO 1: LA MISMA MUESTRA DIVIDIDA

Un bloque de hierro de 20 cm³ tiene una masa de 156 g: 156 g ÷ 20 cm³ = 7,8 g/cm³. Si lo cortas en dos trozos iguales, cada trozo tiene 78 g y 10 cm³: 78 g ÷ 10 cm³ = 7,8 g/cm³. Si lo cortas en cuatro trozos, cada uno da otra vez 7,8 g/cm³. Al reducir la masa también se reduce el volumen en la misma proporción, así que el cociente no cambia.

CONTRAPUESTO 2: EL OBJETO GRANDE NO ES EL MÁS DENSO

Un trozo grande de corcho puede tener más volumen y hasta más masa que un clavo pequeño de hierro, pero su densidad es mucho menor. Un corcho de 12 g y 50 cm³ tiene d = 0,24 g/cm³, mientras que un clavo de 7,8 g y 1 cm³ tiene d = 7,8 g/cm³. Tener más masa o más volumen no significa tener más densidad: lo que importa es la relación entre ambas magnitudes.

VALORES DE REFERENCIA ÚTILES

Corcho ≈ 0,24 g/cm³; agua ≈ 1,0 g/cm³; hierro ≈ 7,8 g/cm³; aire ≈ 0,0012 g/cm³. Fíjate en que el aire ocupa mucho volumen y tiene muy poca masa por unidad de volumen: su densidad es pequeñísima.

CÓMO RECONOCER EL ERROR

Si al duplicar el tamaño de la muestra tu respuesta indica que la densidad se duplica, estás tratando la densidad como una propiedad extensiva. Corrige tu razonamiento: duplicar masa y volumen a la vez deja el cociente igual.

COMPROBACIÓN RÁPIDA

Antes de responder, calcula m ÷ V para dos muestras del mismo material y compara los resultados. Si obtienes el mismo valor, acabas de confirmar que la densidad identifica a la sustancia y no al tamaño del objeto.
Pista 1: Calcula la densidad de dos muestras del mismo material y compara los dos resultados.
Pista 2: Antes de decidir, pregúntate si lo que cambió fue la cantidad de material o la relación entre masa y volumen.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.
Retroalimentación (SOCRATIC_HINT): Si duplicas la masa de una muestra del mismo material, ¿qué ocurre con su volumen? {guiding_question} Eso te ayudará a entender por qué {concept} se mantiene constante.
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas muy bien: estás distinguiendo el tamaño del objeto de la propiedad intensiva llamada {concept}.
</nodo>
```

---

## CAL-06 (nodo)

```text
<referencia_curricular>
Destreza CN.4.1.3 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 204. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.1.3: Indagar, con uso del microscopio, de las TIC u otros recursos, y describir las características estructurales y funcionales de las células, y clasificarlas por su grado de complejidad, nutrición, tamaño y forma.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Describir la estructura y función de las células y clasificarlas según su complejidad, nutrición, tamaño y forma.
Nivel de Bloom objetivo: Comprender
- N1: La célula como unidad básica de la vida (Recordar; Explicación teórica, Analogía contextual)
- N2: Estructura y función de los componentes celulares (Comprender; Analogía contextual, Evaluación formativa)
- N3: Clasificación celular según complejidad (Comprender; Ejemplo resuelto, Ejercicio de práctica)
- N4: Clasificación celular por nutrición, tamaño y forma (Comprender; Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo: orgánulos y funciones celulares (Comprender; Explicación teórica, Analogía contextual)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.5)
- N5 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N5: Refuerzo: orgánulos y funciones celulares (nivel de Bloom declarado: Comprender)

[N5.A1] Explicación teórica
Cada orgánulo celular tiene una estructura que le permite cumplir una función específica; estructura y función van siempre juntas.

La membrana celular es una barrera selectiva: delimita la célula y regula qué sustancias entran y salen.
El citoplasma es el medio interno donde ocurren muchas reacciones químicas y por donde circulan los materiales; no es un espacio inerte ni vacío.
El núcleo guarda el material genético (ADN) y dirige las actividades de la célula. No es el único orgánulo de la célula eucariota: junto a él trabajan mitocondrias, retículo endoplasmático, ribosomas, vacuolas y, en las células vegetales, cloroplastos.
Las mitocondrias realizan la respiración celular y liberan la energía que la célula necesita a partir de los nutrientes.
El retículo endoplasmático es una red de membranas donde se elaboran, se modifican y se transportan sustancias, como proteínas y lípidos.
Los ribosomas son estructuras pequeñas que ensamblan proteínas.
Las vacuolas almacenan agua, nutrientes y desechos; los cloroplastos, presentes en las células vegetales, captan la luz y realizan la fotosíntesis.

Aclaración importante: las mitocondrias NO se forman en el retículo endoplasmático. Según la teoría endosimbiótica, provienen de bacterias de vida libre que fueron incorporadas por una célula ancestral; por eso tienen doble membrana y su propio ADN, y se multiplican por división propia. El retículo endoplasmático participa en la producción y el transporte de proteínas y lípidos, pero no fabrica mitocondrias.
Pista 1: Piensa en qué necesita la célula para funcionar (energía, proteínas, control, límites) y asigna cada necesidad a un orgánulo.
Pista 2: Si un orgánulo tiene su propio ADN y doble membrana, ¿qué te sugiere eso sobre su origen?
Retroalimentación (SOCRATIC_HINT): Recuerda que el {concept} cumple una función que depende de su estructura. Pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos esta idea: {student_error}. Recuerda la regla: {rule}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: relacionaste correctamente el {concept} con su función dentro de la célula.

[N5.A2] Analogía contextual
Imagina la célula como un colegio que trabaja todo el día y en el que cada espacio tiene un rol claro.

La portería y las rejas son la membrana celular: deciden quién entra y quién sale del colegio.
Los patios y pasillos son el citoplasma: allí circulan las personas y ocurren las actividades; no son espacios vacíos.
La rectoría es el núcleo: guarda los documentos y las normas que orientan todo lo que se hace en el colegio.

El comedor es la mitocondria: entrega la energía que todos necesitan para trabajar. Y el comedor NO lo construye la secretaría: aunque la secretaría (retículo endoplasmático) elabora y reparte documentos y materiales por todo el colegio, cada área tiene su propio origen. De hecho, el comedor llegó a este colegio hace muchísimo tiempo, como una pequeña cocina independiente que se integró al edificio: por eso conserva su propio reglamento y puede abrir por su cuenta. Eso se parece al origen endosimbiótico de las mitocondrias.

La secretaría y el servicio de mensajería son el retículo endoplasmático: preparan y distribuyen lo que otros necesitan. Los talleres de manualidades son los ribosomas, donde se arman las proteínas. La bodega es la vacuola, que guarda materiales. El huerto es el cloroplasto: solo algunos colegios lo tienen, y allí se produce alimento usando la luz del sol.

Pregunta clave: cada rol del colegio existe porque hay una estructura que lo hace posible; si un área deja de funcionar, todo el colegio lo siente.
Pista 1: Para cada orgánulo pregúntate: ¿qué hace y qué parte de su estructura le permite hacerlo?
Pista 2: Ojo con el comedor: que la secretaría reparta materiales no significa que lo haya construido.
Retroalimentación (SOCRATIC_HINT): Piensa en el {concept} como un rol del colegio: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu comparación tiene un error: {student_error}. Ajusta la analogía con esta regla: {rule}
Retroalimentación (GENERAL_ENCOURAGEMENT): Buen trabajo: la analogía te ayuda a recordar que el {concept} cumple una función concreta en la célula.
</nodo>
```

---

## CAL-18 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.21 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.21: Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Resolver inecuaciones de primer grado con una incógnita en el conjunto de los números racionales y representar su conjunto solución en la recta numérica.
Nivel de Bloom objetivo: Aplicar
- N1: Símbolos y relaciones de orden en los racionales (Recordar; Explicación teórica, Analogía contextual)
- N2: Propiedades de las desigualdades y efecto del signo (Comprender; Explicación teórica, Ejemplo resuelto, Evaluación formativa)
- N3: Refuerzo: inversión del signo al multiplicar o dividir por negativo (Comprender; Explicación teórica, Ejemplo resuelto)
- N4: Resolución algebraica de inecuaciones de primer grado en Q (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N5: Representación del conjunto solución en la recta numérica (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N4: prerrequisito
- N2 → N3: rama de remediación (si el dominio es LT 0.5)
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N1: Símbolos y relaciones de orden en los racionales (nivel de Bloom declarado: Recordar)

[N1.A1] Explicación teórica
Los símbolos de desigualdad nos permiten comparar números racionales y expresar relaciones de orden sin decir que son iguales.

Símbolos y lectura:
• < se lee "menor que": 3 < 5 significa que 3 es menor que 5.
• > se lee "mayor que": 5 > 3 significa que 5 es mayor que 3.
• ≤ se lee "menor o igual que": x ≤ 4 admite x = 4 y también valores menores.
• ≥ se lee "mayor o igual que": x ≥ 4 admite x = 4 y también valores mayores.

Diferencia clave: los símbolos < y > son estrictos, excluyen la igualdad; los símbolos ≤ y ≥ son no estrictos, la incluyen. Por eso 4 ≤ 4 es verdadero, mientras que 4 < 4 es falso.

Truco de lectura: el lado abierto del símbolo siempre mira hacia el número mayor, como una boca que quiere comerse lo más grande: 7 > 2 y también 2 < 7 describen la misma relación.

En el conjunto de los números racionales (Q) comparamos también fracciones y decimales. Para comparar 3/4 y 2/3 podemos escribir ambas con el mismo denominador: 3/4 = 9/12 y 2/3 = 8/12; como 9 > 8, entonces 3/4 > 2/3. Con decimales negativos hay que tener cuidado: −2,5 < −1,8 porque −2,5 está más a la izquierda en la recta numérica. Recordemos que en la recta numérica el orden crece de izquierda a derecha: todo número ubicado a la izquierda es menor que cualquiera ubicado a su derecha.

Finalmente, una desigualdad puede escribirse en dos sentidos sin cambiar su significado: a < b equivale a b > a. En cambio, si cambiamos el signo de ambos lados, el sentido se invierte: de 3 < 5 se obtiene −3 > −5.
Pregunta: ¿Cuál de estas afirmaciones sobre los números racionales es verdadera?
  a) 3/4 > 2/3, porque 9/12 > 8/12 al comparar con igual denominador. (marcada como correcta)
     Explicación: Correcto: al escribir ambas fracciones con denominador común se comparan los numeradores y se obtiene 3/4 > 2/3.
  b) −2,5 > −1,8, porque 2,5 es mayor que 1,8.
     Explicación: Se compara el valor absoluto y se olvida que en los negativos el orden se invierte: −2,5 está más a la izquierda, por lo que es menor.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
  c) 4 ≤ 4 es falso, porque el símbolo ≤ exige que el número sea estrictamente menor.
     Explicación: Se confunde ≤ con <: el símbolo ≤ incluye la igualdad, por lo que 4 ≤ 4 sí es verdadero.
     Error conceptual que diagnostica: STRICT_INEQUALITY_CONFUSION
Pista 1: Fíjate hacia qué número apunta la parte abierta del símbolo: siempre hacia el mayor.
Pista 2: Ubica los dos números en la recta numérica: el que está más a la izquierda es el menor.
Pista 3: Recuerda que ≤ y ≥ sí permiten la igualdad, mientras que < y > no.
Retroalimentación (SOCRATIC_HINT): Observa el símbolo de {concept}: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Muy bien! Reconociste correctamente el significado de {concept} en los números racionales.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.

[N1.A2] Analogía contextual
Los símbolos de desigualdad aparecen todo el tiempo en situaciones cotidianas donde comparamos cantidades o establecemos límites.

1) Temperaturas: si en Quito amanece a 9,5 °C y en Cuenca a 7,2 °C, escribimos 9,5 > 7,2 (Quito está más caliente). Si al mediodía ambas suben 3 °C, la comparación no cambia: 12,5 > 10,2.

2) Límites de velocidad: una señal que dice "máximo 50 km/h" se traduce como v ≤ 50. Si dice "mínimo 30 km/h", se escribe v ≥ 30. Aquí vemos la diferencia entre un tope y un piso.

3) Edades: "para ingresar al club se requiere tener al menos 12 años" se escribe como e ≥ 12, mientras que "no se admiten mayores de 15 años" se escribe como e ≤ 15. Incluso pueden combinarse: 12 ≤ e ≤ 15.

4) Dinero y deudas: si debo 8 dólares y mi hermano debe 5, la relación entre las deudas es 8 > 5; pero si miramos los saldos (con signo negativo) tenemos −8 < −5. La comparación se invierte cuando cambia el punto de vista.

5) Pesos y medidas: un paquete de 0,75 kg es más liviano que uno de 1,25 kg, es decir 0,75 < 1,25; y si ambos aumentan 0,5 kg, la relación se conserva.

En todos estos casos, el símbolo elegido depende de si hablamos de un valor estrictamente mayor o menor, o de si el valor del límite también está permitido. Pregúntate siempre: ¿el límite entra o no entra?
Pregunta: Un letrero indica "máximo 45 estudiantes por aula". ¿Qué expresión representa correctamente esta condición?
  a) e ≤ 45, porque el número 45 sí está permitido como máximo.
     Explicación: Correcto: un máximo admite el valor límite, por lo que se usa el símbolo no estricto ≤.
     Error conceptual que diagnostica: INEQUALITY_DIRECTION_REVERSED
  b) e < 45, porque el límite nunca se alcanza.
     Explicación: Se confunde un máximo con una cota estricta: si el máximo es 45, ese valor sí es aceptable y debe usarse ≤.
     Error conceptual que diagnostica: STRICT_INEQUALITY_CONFUSION
  c) e ≥ 45, porque se trata de la cantidad de estudiantes. (marcada como correcta)
     Explicación: Se elige el sentido del símbolo sin interpretar el enunciado: un máximo indica un tope superior, no un mínimo.
Pista 1: Pregúntate si el valor del límite también está permitido antes de elegir entre < y ≤.
Pista 2: Cuando compares números negativos, piensa en deudas o en su posición en la recta numérica.
Retroalimentación (SOCRATIC_HINT): Relaciona la situación con {concept}: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule} y revisa si el límite del problema entra o no entra.
Retroalimentación (GENERAL_ENCOURAGEMENT): ¡Buen trabajo! Interpretar {concept} en situaciones reales te prepara para las inecuaciones.
</nodo>
```

---

## CAL-14 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.21 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.21: Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números racionales, incluyendo denominadores, y comprobar la solución.
Nivel de Bloom objetivo: Aplicar
- N1: Propiedades de la igualdad y equivalencia de ecuaciones (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Resolver ecuaciones de primer grado en Z (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Refuerzo: distributiva completa y manejo de signos (Comprender; Explicación teórica, Ejemplo resuelto)
- N4: Ecuaciones con denominadores en Q (Aplicar; Explicación teórica, Ejemplo resuelto, Ejercicio de práctica)
- N5: Refuerzo: operaciones con fracciones en ecuaciones (Comprender; Explicación teórica, Ejemplo resuelto)
- N6: Comprobar la solución y resolver problemas sencillos (Aplicar; Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: rama de remediación (si el dominio es LT 0.6)
- N2 → N4: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: rama de remediación (si el dominio es LT 0.6)
- N4 → N6: prerrequisito
- N5 → N6: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N2: Resolver ecuaciones de primer grado en Z (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Vamos a resolver paso a paso la ecuación 3(x - 2) = 2x + 5 usando las propiedades de la igualdad que ya conoces (M.4.1.10).

Paso 1. Distributiva completa. El 3 multiplica a TODO el binomio: 3·x - 3·2, es decir, 3x - 6 = 2x + 5. Error típico: escribir 3x - 2 = 2x + 5, que resulta de multiplicar solo el primer término del paréntesis.

Paso 2. Agrupar los términos con x en un mismo miembro. Restamos 2x en los DOS miembros: 3x - 6 - 2x = 2x + 5 - 2x, de donde x - 6 = 5.

Paso 3. Aislar la incógnita. Sumamos 6 en los DOS miembros: x - 6 + 6 = 5 + 6, entonces x = 11.

Paso 4. Comprobar. Primer miembro: 3(11 - 2) = 3·9 = 27. Segundo miembro: 2·11 + 5 = 22 + 5 = 27. Como 27 = 27, la solución x = 11 es correcta.

Segundo ejemplo con signos negativos: -2x + 7 = x - 8.
Restamos x en ambos miembros: -2x - x + 7 = -8, es decir, -3x + 7 = -8.
Restamos 7 en ambos miembros: -3x = -15.
Dividimos entre -3 ambos miembros: x = -15 ÷ (-3) = 5.
Comprobación: -2·5 + 7 = -10 + 7 = -3 y 5 - 8 = -3. ✔

Control de signos: al restar x, el término -2x y el término -x se combinan como -3x (el signo del término que se resta afecta a todos los semejantes); al dividir dos números negativos el cociente es positivo.

En la gráfica puedes observar que la recta y = 3x - 6 y la recta y = 2x + 5 se cruzan exactamente en x = 11: ese punto de corte es la solución de la ecuación.
Pregunta: En el ejemplo 3(x - 2) = 2x + 5, ¿cuál es el primer paso correcto para resolverla?
  a) Aplicar la distributiva a todo el binomio: 3x - 6 = 2x + 5 (marcada como correcta)
     Explicación: Correcto: el 3 multiplica a los dos términos del paréntesis, x y -2, y se obtiene una ecuación equivalente.
  b) Multiplicar solo el primer término: 3x - 2 = 2x + 5
     Explicación: Se aplicó la distributiva de forma incompleta: el 3 también debe multiplicar al -2 del paréntesis.
     Error conceptual que diagnostica: DISTRIBUTIVE_OMISSION_ERROR
  c) Pasar el 2x al primer miembro sumándolo: 3x + 2x = 5 + 6
     Explicación: El término se cambió de miembro sin aplicar la operación inversa: al quitar 2x del segundo miembro hay que restarlo en ambos lados.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  d) Restar 3 en ambos miembros para eliminar el coeficiente
     Explicación: El 3 está multiplicando al paréntesis; la operación inversa de multiplicar es dividir, no restar.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Antes de mover términos, aplica la distributiva a todo el binomio, no solo al primer término.
Pista 2: Después de despejar, sustituye tu valor en la ecuación original: si obtienes lo mismo en ambos miembros, la solución es correcta.
Retroalimentación (SOCRATIC_HINT): Antes de despejar, revisa la distributiva: {rule}. Pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Al sustituir tu valor en la {concept} obtienes la misma cantidad en ambos miembros: esa es la prueba de que la solución es correcta.
Gráfico cartesiano (x vs y): y = 3x - 6: y = 3.0x + -6.0; y = 2x + 5: y = 2.0x + 5.0
  Descripción accesible: Rectas y = 3x - 6 y y = 2x + 5, que se intersecan en el punto (11; 27).

[N2.A2] Ejercicio de práctica
Ejercicio. Resuelve en tu cuaderno la ecuación 2(x + 3) - 4 = 5x - 7 y comprueba tu respuesta.

Guía de trabajo:
1) Aplica la distributiva a todo el binomio: 2·x + 2·3 - 4 = 5x - 7, es decir, 2x + 6 - 4 = 5x - 7.
2) Reduce los términos semejantes del primer miembro antes de transponer.
3) Agrupa las x en un miembro y los números en el otro, aplicando la MISMA operación en los dos lados.
4) Divide entre el coeficiente de x cuidando el signo.
5) Comprueba sustituyendo tu valor en la ecuación original.

Recuerda: en una ecuación de primer grado con coeficientes enteros la solución puede ser un número entero, pero también puede ser una fracción; no la descartes por no ser entera.

En la gráfica se comparan las expresiones de cada miembro: el punto donde se cortan indica el valor de x que hace verdadera la igualdad.
Pregunta: ¿Cuál es la solución de 2(x + 3) - 4 = 5x - 7?
  a) x = 3 (marcada como correcta)
     Explicación: Correcto: 2x + 2 = 5x - 7, luego 9 = 3x y x = 3. Comprobación: 2(6) - 4 = 8 y 5(3) - 7 = 8.
  b) x = 2
     Explicación: Se obtiene al multiplicar solo el primer término del paréntesis (2x + 3 - 4 = 5x - 7); la distributiva debe alcanzar a todo el binomio.
     Error conceptual que diagnostica: DISTRIBUTIVE_OMISSION_ERROR
  c) x = -3
     Explicación: Al resolver 9 = 3x se pierde el signo: dividir 9 entre 3 da 3 positivo, no negativo.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
  d) x = 9/7
     Explicación: Al agrupar se sumó 2x en lugar de restarlo, quedando 9 = 7x; hay que aplicar la operación inversa en ambos miembros.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Aplica la distributiva a todo el binomio y luego reduce 6 - 4 antes de mover términos.
Pista 2: Al pasar un término de un miembro a otro, pregúntate: ¿qué operación inversa debo aplicar en ambos lados?
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.
Retroalimentación (SOCRATIC_HINT): En esta {concept} con coeficientes enteros, ¿qué operación inversa deshace el coeficiente de x? {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Ya tienes el valor de x en la {concept}: sustituye ese valor en la ecuación original para confirmar la igualdad y sigue adelante.
Gráfico cartesiano (x vs y): y = 2x + 2: y = 2.0x + 2.0; y = 5x - 7: y = 5.0x + -7.0
  Descripción accesible: Rectas y = 2x + 2 y y = 5x - 7, que se intersecan en el punto (3; 8).
</nodo>
```

---

## CAL-20 (camino completo)

```text
<referencia_curricular>
Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.21 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.21: Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<camino>
Área: Matemática
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números racionales, incluyendo denominadores, y comprobar la solución.
Nivel de Bloom objetivo: Aplicar

Estructura:
- N1: Propiedades de la igualdad y ecuaciones en Q (Comprender; Explicación teórica, Analogía contextual)
- N2: Ejemplo resuelto: ecuación con denominadores y comprobación (Aplicar; Ejemplo resuelto)
- N3: Práctica: denominadores, distributiva y signos (Aplicar; Ejercicio de práctica)
- N4: Evaluación formativa: ecuación racional con denominadores (Aplicar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito

Nodo N1: Propiedades de la igualdad y ecuaciones en Q (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Una ecuación de primer grado con una incógnita en Q es una igualdad algebraica de la forma ax + b = c, con a, b, c en Q y a distinto de 0. Resolverla consiste en hallar el valor de x que hace verdadera la igualdad. Las propiedades de la igualdad permiten sumar, restar, multiplicar o dividir un mismo número racional (distinto de cero) en ambos miembros y obtener una ecuación equivalente. Cuando hay denominadores, se multiplica toda la ecuación por el mínimo común múltiplo (mcm) de los denominadores para eliminar las fracciones; luego se aplica la propiedad distributiva y se despeja la incógnita. Finalmente, se comprueba reemplazando la solución en la ecuación original.
Pista 1: Si hay denominadores, multiplica toda la ecuación por el mcm; no solo algunos términos.
Pista 2: Al distribuir, multiplica cada término dentro del paréntesis.
Pista 3: Siempre comprueba la solución en la ecuación original.

[N1.A2] Analogía contextual
Imagina una balanza de dos platos que debe permanecer equilibrada. En el plato izquierdo colocas medio bloque de masa desconocida, x/2, más una pesa de 1 kg; en el plato derecho colocas una pesa de 5/2 kg. La igualdad es x/2 + 1 = 5/2. Para dejar sola la incógnita sin romper el equilibrio, primero restas 1 kg en ambos platos: x/2 = 3/2. Luego multiplicas por 2 ambos platos, porque la incógnita está dividida para 2: x = 3. Así, la masa del bloque es 3 kg.
Pista 1: Cada operación que realizas en un plato debe repetirse en el otro.
Pista 2: Multiplicar ambos lados por 2 es como duplicar el contenido de ambos platos.

Nodo N2: Ejemplo resuelto: ecuación con denominadores y comprobación (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
A continuación se resuelve paso a paso la ecuación (x + 1)/3 - x/2 = 1. Primero se identifica el mcm de los denominadores 3 y 2, que es 6, y se multiplican ambos miembros por 6 para eliminar las fracciones. Luego se simplifica, se aplica la propiedad distributiva, se reducen términos semejantes y se despeja la incógnita. Finalmente, se comprueba la solución sustituyéndola en la ecuación original para verificar que ambos lados coinciden.
Pista 1: El mcm debe multiplicar cada término de la ecuación.
Pista 2: Después de distribuir, agrupa los términos con x y los números.

Nodo N3: Práctica: denominadores, distributiva y signos (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejercicio de práctica
En esta práctica resolverás dos ecuaciones de primer grado en Q. La primera incluye coeficientes fraccionarios y requiere operar con fracciones y recíprocos; la segunda involucra la propiedad distributiva con fracciones. En ambos casos debes despejar la incógnita y comprobar la solución sustituyéndola en la ecuación original.
Pista 1: Escribe todos los términos con denominador común cuando sea necesario.
Pista 2: Recuerda que dividir entre una fracción equivale a multiplicar por su recíproco.
Pista 3: Comprueba siempre la solución en la ecuación original.

Nodo N4: Evaluación formativa: ecuación racional con denominadores (nivel de Bloom declarado: Aplicar)

[N4.A1] Evaluación formativa
Resuelve la ecuación (2x - 1)/3 = (x + 2)/2 y selecciona la opción correcta. Luego comprueba tu resultado.
Pregunta: ¿Cuál es la solución de (2x - 1)/3 = (x + 2)/2?
  a) x = 8 (marcada como correcta)
     Explicación: Correcto: al multiplicar en cruz, 2(2x - 1) = 3(x + 2); entonces 4x - 2 = 3x + 6, de donde x = 8. Comprobación: (16 - 1)/3 = 5 y (8 + 2)/2 = 5.
  b) x = 7
     Explicación: Al distribuir 2(2x - 1) como 4x - 1 se omite el producto 2*(-1); luego 4x - 1 = 3x + 6 conduce a x = 7.
     Error conceptual que diagnostica: DISTRIBUTIVE_OMISSION_ERROR
  c) x = 4
     Explicación: Al distribuir 2(2x - 1) se convierte -1 en +1 y se obtiene 4x + 2; luego 4x + 2 = 3x + 6 conduce a x = 4.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
  d) x = 8/7
     Explicación: Al mover 3x al lado izquierdo sin cambiar de signo se obtiene 4x + 3x = 6 + 2, es decir, 7x = 8, por lo que x = 8/7.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
Pista 1: Multiplica en cruz o multiplica ambos miembros por el mcm de 3 y 2.
Pista 2: Distribuye correctamente el 2 y el 3.
Pista 3: Sustituye el valor obtenido en la ecuación original para comprobar.
</camino>
```

---

## CAL-04 (camino completo)

```text
<referencia_curricular>
Destreza M.4.1.8 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.8: Expresar enunciados simples en lenguaje matemático (algebraico) para resolver problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.18 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.18: Calcular potencias de números racionales con exponentes enteros. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<camino>
Área: Matemática
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Traducir enunciados cotidianos a expresiones algebraicas y usarlas para plantear y resolver problemas sencillos.
Nivel de Bloom objetivo: Aplicar

Estructura:
- N1: Comprender variables y expresiones algebraicas (Comprender; Explicación teórica, Analogía contextual)
- N2: Traducir enunciados cotidianos a expresiones algebraicas (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Refuerzo: distinguir suma y yuxtaposición en expresiones (Comprender; Explicación teórica, Analogía contextual)
- N4: Plantear ecuaciones de primer grado desde problemas cotidianos (Aplicar; Ejemplo resuelto, Evaluación formativa)
- N5: Resolver y verificar problemas cotidianos con expresiones algebraicas (Aplicar; Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N4: prerrequisito
- N4 → N5: prerrequisito
- N2 → N3: rama de remediación (si el dominio es LT 0.5)
- N3 → N4: prerrequisito

Nodo N1: Comprender variables y expresiones algebraicas (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Una variable es una letra (por ejemplo x, n o a) que usamos para representar una cantidad que puede cambiar o que todavía no conocemos. No es un número escondido con un valor fijo: es una etiqueta que puede tomar distintos valores según la situación.

Una expresión algebraica es una combinación de números, variables y operaciones. Por ejemplo:
- x + 5: a un número cualquiera le sumamos 5.
- 3x: tres veces un número (el 3 se llama coeficiente y la x, variable).
- 2n + 4: el doble de un número, más 4.

Dos ideas clave para leer expresiones correctamente:
1. Cuando un número y una variable están juntos, sin signo entre ellos (3x, 2n), se están multiplicando. Es una forma corta de escribir 3 · x.
2. Cuando hay una suma o una resta, el signo debe quedar visible: x + 5 no es lo mismo que 5x. En x + 5 sumamos 5; en 5x multiplicamos por 5. Puedes comprobarlo dando un valor: si x = 2, entonces x + 5 = 7, pero 5x = 10.

Además, la variable sirve para escribir una misma expresión que vale para muchos casos: si un lápiz cuesta 1 dólar, el costo de x lápices se escribe x; si cada lápiz cuesta 2 dólares, el costo se escribe 2x, sea cual sea la cantidad de lápices que compres.
Pista 1: Antes de decidir si algo es suma o multiplicación, prueba la expresión con un valor numérico sencillo, como x = 2, y compara los resultados.
Pista 2: Pregúntate qué cantidad de la situación puede cambiar y cuál se mantiene fija: la que cambia suele ser la variable.
Retroalimentación (SOCRATIC_HINT): Cuando trabajes con {concept}, pregúntate: {guiding_question} Ten presente que {rule}.
Retroalimentación (MISCONCEPTION_REMEDIATION): Encontramos esta idea en tu trabajo: {student_error}. Eso indica que conviene repasar {concept}; recuerda que {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Buen avance: explicar {concept} con tus propias palabras es el primer paso para usarlo en problemas.

[N1.A2] Analogía contextual
Imagina una caja transparente con una etiqueta en la tapa: la etiqueta dice x. Dentro de la caja puedes guardar 3 pelotas hoy, 5 mañana o 10 el fin de semana; la etiqueta sigue siendo la misma, pero el contenido cambia. Así funciona una variable: la letra x es la etiqueta, y el valor que representa cambia según la situación.

Ahora piensa en una receta escrita en una tarjeta: '2 panes + 1 vaso de leche'. La tarjeta es una expresión algebraica: 2p + 1l. Si mañana decides hacer el doble de porciones, escribes 2 · (2p + 1l); si agregas un pan extra, escribes 2p + 1l + 1p. La receta no cambia de forma, pero describe muchas meriendas distintas.

Analogía de la alcancía: si cada semana guardas la misma cantidad de monedas, la cantidad guardada depende del número de semanas. Si llamas s al número de semanas y guardas 3 monedas por semana, la expresión 3s describe lo ahorrado. Si además ya tenías 4 monedas al inicio, la expresión correcta es 3s + 4. Ojo: escribir 3s4 juntaría dos operaciones distintas; sumar 4 exige mantener el signo + a la vista.

En los tres casos la idea es la misma: la letra representa una cantidad que varía, el número junto a ella indica cuántas veces se repite (multiplicación) y los signos + o − indican cantidades que se agregan o se quitan.
Pista 1: Piensa en la variable como una etiqueta que no cambia, mientras el valor que guarda sí puede cambiar.
Pista 2: Para descubrir si en una situación hay multiplicación o suma, fíjate si la cantidad se repite varias veces o si solo se agrega una vez.
Retroalimentación (SOCRATIC_HINT): Relaciona {concept} con la caja etiquetada: {guiding_question} Y recuerda que {rule}.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta muestra esto: {student_error}. Vuelve a la analogía de la receta para revisar {concept}: ¿el número se repite varias veces o solo se agrega una vez?
Retroalimentación (CORRECT_REINFORCEMENT): Excelente: usaste la analogía de forma adecuada para interpretar {concept}. Ahora prueba a explicarla a un compañero y pregúntale: {guiding_question}

Nodo N2: Traducir enunciados cotidianos a expresiones algebraicas (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Traducir un enunciado a una expresión algebraica es como traducir de un idioma a otro: cada palabra clave se convierte en un símbolo. Sigue estos cuatro pasos.

Paso 1 — Identifica la variable. Pregúntate: ¿qué cantidad cambia o no conocemos? Casi siempre el enunciado dice «un número», «la edad de Ana» o «el precio de un lápiz». Esa cantidad será la letra: x, n, a.

Paso 2 — Subraya las palabras que indican operaciones:
· «sumado a», «aumentado en», «más» → +
· «restado», «disminuido en», «menos», «se diferencia en» → −
· «el triple», «el doble», «veces» → multiplicación por un número (3x, 2x)
· «la mitad», «el tercio», «repartido entre» → ÷

Paso 3 — Escribe en el orden en que aparecen las operaciones y usa paréntesis cuando una operación afecta a todo un grupo.

Paso 4 — Comprueba con un valor numérico: dale a la variable un número sencillo y verifica que la expresión diga lo mismo que la frase.

EJEMPLO MODELADO 1: «El triple de un número, aumentado en 7».
· Paso 1: «un número» → n.
· Paso 2: «el triple» → 3n; «aumentado en 7» → + 7.
· Paso 3: 3n + 7.
· Paso 4: si n = 4, el triple es 12 y aumentado en 7 da 19; con la expresión, 3 · 4 + 7 = 19. Coincide.

EJEMPLO MODELADO 2 (orden de las operaciones): «A un número le sumamos 5 y luego duplicamos el resultado».
· «un número» → x.
· «le sumamos 5» → x + 5.
· «duplicamos el resultado» → 2(x + 5). El paréntesis es indispensable: 2x + 5 significaría otra cosa (el doble del número, más 5).
· Comprobación con x = 3: la frase da (3 + 5) · 2 = 16; la expresión 2(3 + 5) = 16. En cambio 2x + 5 daría 11, que no corresponde.

EJEMPLO MODELADO 3 (con contexto de compra): «Un cuaderno cuesta 2 dólares y un lápiz cuesta p dólares. ¿Cuánto cuestan 3 cuadernos y 4 lápices?».
· 3 cuadernos → 3 · 2 = 6.
· 4 lápices → 4p.
· Total → 6 + 4p.
· Comprobación con p = 1: 6 + 4 · 1 = 10 dólares.

CUIDADO CON LA SUMA Y LA YUXTAPOSICIÓN:
· «x + 5» y «5x» no son lo mismo: en la primera sumamos 5 al número; en la segunda lo multiplicamos por 5.
· Prueba con x = 10: x + 5 = 15, pero 5x = 50. Si los resultados no coinciden, la traducción cambió de significado.
· La variable se escribe junto al número solo cuando la operación es una multiplicación; si la operación es una suma, el signo + debe quedar visible.

ERRORES FRECUENTES AL TRADUCIR:
· Escribir 5x cuando el enunciado dice «a un número le sumamos 5».
· Olvidar el paréntesis cuando la operación afecta a todo un grupo: 2(x + 5) no es 2x + 5.
· Cambiar el orden: «a 12 le quitamos un número» es 12 − x, no x − 12.
Pista 1: Antes de escribir símbolos, pregúntate qué cantidad del enunciado es la que cambia o no conocemos; esa será tu variable.
Pista 2: Cuando termines de traducir, prueba tu expresión con un número sencillo: si el resultado no coincide con la frase, vuelve al paso 2 y revisa las palabras de operación.
Retroalimentación (SOCRATIC_HINT): Antes de escribir la expresión, pregúntate: {guiding_question} Ten presente que {rule}.
Retroalimentación (MISCONCEPTION_REMEDIATION): Si escribiste {student_error}, revisa el significado de {concept} probando con un valor numérico sencillo.

[N2.A2] Ejercicio de práctica
Practica la traducción de enunciados a expresiones algebraicas. En cada caso, identifica primero la variable, subraya las palabras de operación y solo después escribe la expresión. Al final comprueba tu resultado dándole a la variable un número sencillo.

Enunciados de práctica:
1. «A un número le sumamos 6».
2. «El doble de un número, disminuido en 9».
3. «La mitad del precio de un artículo, más 3 dólares».
4. «A 12 le restamos un número».
5. «La edad de Luis dentro de 5 años», si hoy tiene e años.

Procedimiento sugerido para cada enunciado:
· ¿Cuál es la cantidad que cambia o no conocemos? → esa es la variable.
· ¿Qué palabras indican la operación y en qué orden aparecen? → escribe los símbolos en ese orden.
· ¿Alguna operación afecta a todo un grupo? → usa paréntesis.
· Verifica con un valor: si la expresión y la frase no dan lo mismo, corrígela.

Recuerda la diferencia clave: «x + 6» indica una suma; «6x» indica una multiplicación. No son expresiones equivalentes y no deben confundirse al traducir.

Autoevaluación: elige la expresión que representa correctamente el enunciado 1 y explica por qué las otras dos no sirven.
Pregunta: ¿Qué expresión algebraica representa el enunciado «a un número le sumamos 6»?
  a) n + 6 (marcada como correcta)
     Explicación: Es correcta porque la frase indica una adición: a la cantidad desconocida n se le agrega 6 y el signo + permanece visible.
  b) 6n
     Explicación: Se escribió la suma como si fuera una multiplicación: 6n significa seis veces el número, no el número más 6. Con n = 10, n + 6 = 16 pero 6n = 60.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
  c) n − 6
     Explicación: Se cambió la operación: el enunciado dice «sumamos», no «restamos». La expresión n − 6 representa quitarle 6 al número.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
Pista 1: Fíjate en el verbo del enunciado: «sumamos» pide un signo + visible, mientras que «el doble» o «el triple» piden un coeficiente junto a la variable.
Pista 2: Para descartar una opción, prueba con un número: si la opción da un resultado distinto al de la frase del enunciado, no es la traducción correcta.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: identificaste correctamente {concept}. Comprueba siempre tu expresión con un valor numérico antes de continuar.
Retroalimentación (SOCRATIC_HINT): Vuelve al enunciado y pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta muestra {student_error}. Recuerda que {rule}.

Nodo N3: Refuerzo: distinguir suma y yuxtaposición en expresiones (nivel de Bloom declarado: Comprender)

[N3.A1] Explicación teórica
En el nodo anterior aprendiste a traducir cada palabra de un enunciado a un símbolo. Ahora vamos a detenernos en un detalle que provoca muchos errores: en lenguaje algebraico, escribir un número y una letra juntos (5x) NO significa lo mismo que escribir una suma (5 + x).

Lee la diferencia con calma:
· 5x significa 5 · x, es decir, x + x + x + x + x: la misma cantidad desconocida se repite cinco veces.
· 5 + x significa que a cinco unidades ya conocidas se les añade una cantidad desconocida. No hay multiplicación por ningún número.

¿Por qué no se pueden juntar en 5x? Porque la escritura pegada (yuxtaposición) es una forma abreviada de la multiplicación. Si entre el número y la letra hay un signo + o un signo −, ese signo es parte de la expresión y no puede desaparecer.

Comprobación con un número: si x = 3,
· 5 + x = 5 + 3 = 8
· 5 · x = 5 · 3 = 15
Como 8 no es igual a 15, concluimos que 5 + x ≠ 5x.

Regla para revisar tus traducciones:
· Palabras que indican una suma o una diferencia conservan el signo: «un número aumentado en 5», «la suma de 5 y un número», «5 más que un número», «un número menos 5» → x + 5, x − 5.
· Palabras que indican repetición conservan la multiplicación y sí admiten la escritura pegada: «el quíntuple de un número», «cinco veces un número», «el doble de un número» → 5x, 2n.

Truco de verificación: sustituye la letra por un número sencillo y grande, por ejemplo 10. Si tu expresión da 5 + 10 = 15, pero el enunciado hablaba de cinco veces la cantidad (5 · 10 = 50), entonces la traducción está mal y debes volver a leer las palabras clave.
Pregunta: ¿Cuál expresión traduce correctamente el enunciado «un número aumentado en 5»?
  a) x + 5 (marcada como correcta)
     Explicación: Correcto: las palabras «aumentado en» indican una suma, y el signo + no puede desaparecer al escribir la expresión.
  b) 5x
     Explicación: Se juntó el número con la letra como si hubiera una multiplicación; 5x significa cinco veces la cantidad, no añadirle 5.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
  c) x − 5
     Explicación: Se invirtió la operación: «aumentado en» señala una suma, no una resta.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
Pista 1: Sustituye la letra por el número 2 y compara los resultados de las dos expresiones candidatas.
Pista 2: Pregúntate: ¿el enunciado repite la cantidad varias veces (multiplicar) o le añade una cantidad fija (sumar)?
Retroalimentación (SOCRATIC_HINT): Antes de escribir la expresión para {concept}, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Escribiste {student_error}. Recuerda la regla: {rule}
Retroalimentación (CORRECT_REINFORCEMENT): Tu traducción de {concept} mantiene el signo de la operación. Sigue comprobando con un valor numérico.

[N3.A2] Analogía contextual
Imagina que vas de excursión y llevas una funda abierta con 5 panes. Tu compañera lleva una funda cerrada; no sabes cuántos panes hay dentro, así que llamas p a esa cantidad desconocida.

Cuando juntan la comida sobre la mesa, en total hay 5 panes más los que haya en la funda cerrada: 5 + p. Las dos partes siguen separadas; una es conocida y la otra no.

¿Y cuándo aparecería 5p? Solo si tu compañera llevara cinco fundas cerradas idénticas, cada una con p panes. Entonces sí tendríamos 5 grupos iguales de p panes: 5 · p = 5p.

Fíjate en la diferencia:
· Una funda con 5 panes y otra funda con p panes → 5 + p (suma de dos cantidades distintas).
· Cinco fundas iguales con p panes cada una → 5p (cinco grupos iguales).

La analogía de las cantidades separadas funciona con cualquier contexto cotidiano: si la cantidad desconocida y la conocida se guardan en recipientes distintos y luego se juntan, hay una suma; si se repiten varios recipientes iguales, hay una multiplicación. Antes de escribir tu expresión, dibuja los recipientes: te dirá si el signo + debe quedarse o si de verdad hay grupos iguales.
Pregunta: Ana lleva 5 panes sueltos y una funda cerrada con p panes. ¿Qué expresión representa el total de panes?
  a) 5 + p (marcada como correcta)
     Explicación: Correcto: hay un grupo conocido de 5 y un grupo desconocido de p; al juntarlos se suman y el signo + se conserva.
  b) 5p
     Explicación: Se trató la suma como escritura pegada; 5p exigiría cinco fundas cerradas iguales, no una sola funda más cinco panes sueltos.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
  c) p − 5
     Explicación: Se invirtió la operación y el orden: el total reúne las dos cantidades, no quita los panes sueltos a la funda cerrada.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
Pista 1: Dibuja los recipientes de la analogía: ¿cuántas fundas cerradas hay en el enunciado?
Pista 2: Si la cantidad desconocida aparece una sola vez sumada a un número conocido, ¿puede convertirse en escritura pegada?
Retroalimentación (SOCRATIC_HINT): Para representar {concept} con la analogía de las fundas, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta muestra {student_error}. La regla que necesitas es: {rule}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien: comprobar {concept} con objetos separados te ayuda a decidir entre sumar y multiplicar.

Nodo N4: Plantear ecuaciones de primer grado desde problemas cotidianos (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
Enunciado: «El doble de la edad de Martina más 7 años es igual a 25 años». ¿Cuántos años tiene Martina?

Paso 1. Reconocer la incógnita. La cantidad que no conocemos es la edad de Martina, así que la llamamos x.

Paso 2. Traducir por partes, no de una sola vez:
· «el doble de la edad» se escribe 2x (la edad repetida dos veces, no 2 + x).
· «más 7 años» agrega una suma: 2x + 7.
· «es igual a 25» cierra la igualdad: 2x + 7 = 25. Aquí el signo = no ordena calcular nada; afirma que los dos lados valen lo mismo.

Paso 3. Resolver la ecuación deshaciendo operaciones en orden inverso:
· Resto 7 en los dos lados: 2x + 7 − 7 = 25 − 7, es decir, 2x = 18.
· Divido los dos lados para 2: x = 18 ÷ 2 = 9.

Paso 4. Verificar dentro del contexto: el doble de 9 es 18 y 18 + 7 = 25. Coincide con el enunciado, por lo que la solución x = 9 es válida y Martina tiene 9 años.

Para revisar tu propio trabajo, pregúntate: ¿la ecuación que escribí conserva la suma y la multiplicación del enunciado? ¿Al despejar apliqué la misma operación a los dos lados de la igualdad?

En la gráfica puedes ver la recta y = 2x + 7: el valor y = 25 se alcanza justamente cuando x = 9.
Pregunta: Según el ejemplo, ¿cuál es el primer paso correcto para plantear la ecuación del enunciado?
  a) Asignar una letra a la cantidad desconocida y traducir el enunciado por partes. (marcada como correcta)
     Explicación: Identificar la incógnita y traducir por fragmentos evita mezclar la multiplicación con la suma.
  b) Escribir directamente 9x + 7 = 25 porque la respuesta ya se intuye.
     Explicación: Se une el número con la letra como si el 2 y la x se sumaran, convirtiendo el doble en una multiplicación por 9.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
  c) Escribir 2x − 7 = 25 porque la incógnita debe quedar sola.
     Explicación: Se invierte la operación del enunciado: «más 7» se transforma en una resta antes de plantear la ecuación.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
Pista 1: Antes de escribir símbolos, subraya en el enunciado las palabras que indican multiplicación y las que indican suma.
Pista 2: Si al despejar te queda una suma junto a la incógnita, pregúntate qué operación contraria la deshace y aplícala en los dos lados.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: tradujiste {concept} por partes y mantuviste la igualdad. Ahora pregúntate: {guiding_question}
Retroalimentación (SOCRATIC_HINT): Cuando tu ecuación muestre {student_error}, recuerda que {rule}.
Gráfico cartesiano (edad de Martina (x) vs y = 2x + 7): y = 2x + 7: y = 2.0x + 7.0
  Descripción accesible: Recta creciente que parte de 7 en el eje vertical y llega al valor 25 cuando x es 9.

[N4.A2] Evaluación formativa
Lee el enunciado y elige la ecuación que lo representa: «La suma del triple de un número y 4 es 22».

Para decidir, separa el enunciado en dos partes: primero la cantidad que se repite tres veces (el triple del número) y luego la suma de 4 unidades. La palabra «es» señala la igualdad, no una orden de calcular. No necesitas resolver todavía: el objetivo es comprobar si la ecuación quedó bien planteada.
Pregunta: ¿Qué ecuación representa el enunciado «La suma del triple de un número y 4 es 22»?
  a) 3x + 4 = 22 (marcada como correcta)
     Explicación: El triple del número es 3x y luego se añade 4 unidades: 3x + 4 = 22 respeta el orden del enunciado.
  b) 3 + x + 4 = 22
     Explicación: Se lee «el triple» como una suma de 3 en lugar de una multiplicación por 3, uniendo número y letra con un signo +.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
  c) 3x − 4 = 22
     Explicación: Se cambia la operación del enunciado: la suma de 4 se transforma en resta al plantear la ecuación.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
  d) 3(x + 4) = 22
     Explicación: Se triplica el resultado de sumar 4, cuando el enunciado indica triplicar solo el número y después sumar 4.
     Error conceptual que diagnostica: OPERATION_REVERSAL_ERROR
Pista 1: Identifica primero cuál es la cantidad desconocida y cuántas veces se repite.
Pista 2: Fíjate si el 4 se suma después del triple o si forma parte de lo que se triplica.
Pista 3: El signo = indica que los dos lados de la ecuación valen lo mismo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu ecuación muestra {student_error}. Recuerda que {rule}; revisa el orden en que aparecen las operaciones del enunciado.
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas por buen camino al plantear {concept}. Ahora pregúntate: {guiding_question}
Gráfico cartesiano (número desconocido (x) vs y = 3x + 4): y = 3x + 4: y = 3.0x + 4.0
  Descripción accesible: Recta creciente que parte de 4 en el eje vertical y alcanza el valor 22 cuando x es 6.

Nodo N5: Resolver y verificar problemas cotidianos con expresiones algebraicas (nivel de Bloom declarado: Aplicar)

[N5.A1] Ejercicio de práctica
Resuelve y verifica el siguiente problema cotidiano.

Enunciado: «Un taxi cobra 3 USD de tarifa base y, además, 2 USD por cada kilómetro recorrido. Al final del viaje la cuenta fue de 17 USD». ¿Cuántos kilómetros recorrió el pasajero?

Cómo abordarlo:
1. Identifica la incógnita: el número de kilómetros recorridos; llámalo x.
2. Traduce por partes: «2 USD por cada kilómetro» se escribe 2x; la tarifa base agrega 3, es decir, 2x + 3; «la cuenta fue de 17 USD» cierra la igualdad: 2x + 3 = 17.
3. Resuelve deshaciendo operaciones: resta 3 en los dos lados (2x = 14) y divide los dos lados para 2 (x = 7).
4. Verifica dentro del contexto: 2 · 7 = 14 de recorrido y 14 + 3 = 17 de total. Como coincide con la cuenta del taxi, la solución x = 7 km es válida.

Ahora resuelve tú, con el mismo procedimiento, y comprueba tu respuesta: «Una librería cobra 2 USD por cada cuaderno y 5 USD por el envío. Un pedido costó 21 USD». ¿Cuántos cuadernos se pidieron? (Respuesta esperada: 2x + 5 = 21, luego x = 8 cuadernos; verificación: 2 · 8 + 5 = 21).
Pregunta: En el problema del taxi (tarifa base 3 USD más 2 USD por kilómetro, con una cuenta de 17 USD), ¿cuántos kilómetros se recorrieron?
  a) 7 km (marcada como correcta)
     Explicación: Correcto: de 2x + 3 = 17 se obtiene 2x = 14 y x = 7; al verificar, 2 · 7 + 3 = 17 coincide con la cuenta.
  b) 10 km
     Explicación: Se divide la cuenta total para el costo por kilómetro (17 ÷ 2 ≈ 8,5) o se resta mal la tarifa base; así se olvida que los 3 USD de base también forman parte del total y deben quitarse antes de dividir.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
  c) 20 km
     Explicación: Se suma 3 al total en lugar de restarlo al despejar (2x = 20), un error de transposición que altera el valor de la incógnita y no se comprueba en el contexto.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
Pista 1: Antes de calcular, escribe en palabras qué representa la incógnita y qué operación corresponde a cada frase del enunciado.
Pista 2: Deshaz las operaciones en orden inverso: primero la suma o resta y después la multiplicación o división, aplicándola siempre en los dos lados.
Pista 3: Cuando obtengas un valor, reemplázalo en el enunciado original: si la cuenta no cuadra, revisa la traducción antes que el cálculo.
Retroalimentación (SOCRATIC_HINT): Para trabajar con {concept}, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Tradujiste y verificaste correctamente usando {concept}; ahora intenta explicar con tus palabras por qué la solución tiene sentido en el contexto del problema.
Gráfico cartesiano (kilómetros recorridos (x) vs costo total (USD)): costo = 2x + 3: y = 2.0x + 3.0
  Descripción accesible: Recta creciente del costo del taxi: 2 dólares por kilómetro más 3 de base.

[N5.A2] Evaluación formativa
Resuelve el problema y verifica el resultado dentro de su contexto.

Enunciado: «El triple de un número, disminuido en 4, es igual a 20». ¿Cuál es ese número?

Para responder, traduce el enunciado a una ecuación (3x − 4 = 20), despeja la incógnita aplicando la misma operación en los dos lados y, por último, comprueba sustituyendo el valor hallado en el enunciado original para confirmar que la igualdad se cumple.
Pregunta: Si el triple de un número disminuido en 4 es igual a 20, ¿cuál es el número?
  a) 8 (marcada como correcta)
     Explicación: Correcto: sumando 4 en los dos lados se obtiene 3x = 24 y dividiendo para 3, x = 8; al verificar, 3 · 8 − 4 = 20, así que la solución es válida en el contexto.
  b) 16/3 (aproximadamente 5,33)
     Explicación: Suma 4 en el lado derecho en lugar de sumarla en ambos lados para deshacer la resta (3x = 16); este cambio de signo al transponer produce un valor que no satisface el enunciado.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) 72
     Explicación: Llega a 3x = 24 pero multiplica por 3 en lugar de dividir para 3, aplicando la operación inversa equivocada para aislar la incógnita.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Separa el enunciado en dos partes: lo que se hace con el número y el resultado final al que se llega.
Pista 2: La expresión «disminuido en 4» indica una resta; al despejar, esa resta se deshace con una suma en ambos lados.
Pista 3: Después de obtener el número, sustituye en el enunciado original: el triple del valor menos 4 debe dar exactamente 20.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos este error: {student_error}. Recuerda que {rule} y compruébalo sustituyendo el valor en el enunciado original.
Retroalimentación (SOCRATIC_HINT): Antes de responder, revisa tu ecuación sobre {concept} y pregúntate: {guiding_question}
Gráfico cartesiano (número buscado (x) vs valor de 3x − 4): y = 3x − 4: y = 3.0x + -4.0
  Descripción accesible: Recta y = 3x − 4 que alcanza el valor 20 cuando x es 8.
</camino>
```

---

## CAL-30 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.56 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.56: Resolver y plantear problemas de texto con enunciados que involucren funciones lineales y sistemas de dos ecuaciones lineales con dos incógnitas; e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.55 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 391. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.55: Resolver un sistema de dos ecuaciones lineales con dos incógnitas de manera algebraica, utilizando los métodos de determinante (Cramer), de igualación, y de eliminación gaussiana. Criterio de evaluación CE.M.4.3: Define funciones elementales (función real, función cuadrática), reconoce sus representaciones, propiedades y fórmulas algebraicas, analiza la importancia de ejes, unidades, dominio y escalas, y resuelve problemas que pueden ser modelados a través de funciones elementales; propone y resuelve problemas que requieran el planteamiento de sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado; juzga la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Plantear y resolver problemas de texto mediante sistemas de dos ecuaciones lineales con dos incógnitas, interpretando y juzgando la validez de la solución en contexto.
Nivel de Bloom objetivo: Analizar
- N1: Definir variables y relaciones en problemas de texto (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Plantear sistemas de dos ecuaciones lineales desde un enunciado (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Resolver sistemas lineales por igualación, eliminación y Cramer (Aplicar; Explicación teórica, Ejemplo resuelto, Ejercicio de práctica)
- N4: Remediar errores de signo y eliminación al resolver sistemas (Comprender; Explicación teórica, Ejercicio de práctica, Evaluación formativa)
- N5: Interpretar y juzgar la validez de soluciones en contexto (Analizar; Analogía contextual, Evaluación formativa, Ejercicio de práctica)
- N6: Analizar problemas completos con sistemas de ecuaciones (Analizar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N5: prerrequisito
- N5 → N6: prerrequisito
- N3 → N4: rama de remediación (si el dominio es LT 0.5)
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N4: Remediar errores de signo y eliminación al resolver sistemas (nivel de Bloom declarado: Comprender)

[N4.A1] Explicación teórica
Cuando resuelves un sistema por eliminación (reducción), la mayor fuente de errores no está en las operaciones, sino en los signos. Estas son las reglas que debes revisar antes de operar (M.4.1.55).

Regla 1. Alinea los términos. Escribe las dos ecuaciones en la forma ax + by = c, con la x primero, la y después y la constante al final. Si las variables no están alineadas, eliminarás términos que no son semejantes.

Regla 2. Mira los coeficientes antes de decidir. Si los coeficientes de una incógnita son opuestos (por ejemplo +2y y -2y), SUMA las ecuaciones: los términos se anulan. Si son iguales (por ejemplo +2y y +2y), RESTA una ecuación de la otra para que se anulen.

Regla 3. Restar es multiplicar por -1 toda la ecuación. Al restar, el signo menos afecta a TODOS los términos, no solo al primero. Así, restar (2x + 3y = 12) significa operar con (-2x - 3y = -12). El error típico es cambiar el signo solo de la x y dejar la y con el signo anterior: eso produce un valor que no satisface el sistema original.

Regla 4. Cuidado al distribuir un factor negativo. -3(x - 4y) = -3x + 12y, porque (-3)·(-4y) = +12y. La regla de los signos se aplica a cada producto.

Regla 5. No termines a medias. Después de hallar una incógnita, sustituye su valor en cualquiera de las ecuaciones originales para obtener la otra y escribe el par ordenado completo (x, y).

Ejemplo de control: en el sistema 5x + 2y = 16 y 3x - 2y = 0, los coeficientes de y son opuestos, entonces se suma: (5x + 2y) + (3x - 2y) = 16 + 0, es decir 8x = 16, de donde x = 2. Al sustituir: 5(2) + 2y = 16, 10 + 2y = 16, y = 3. Verificación en la segunda ecuación: 3(2) - 2(3) = 6 - 6 = 0, correcto. El par (2, 3) satisface ambas ecuaciones.

Ejemplo de alerta: en el sistema 4x + 5y = 26 y 4x - 2y = 12, los coeficientes de x son iguales, así que conviene restar. Al restar cambia el signo de los tres términos de la segunda ecuación: (4x + 5y) - (4x - 2y) = 26 - 12 produce 5y + 2y = 14, o sea 7y = 14. Si en tu hoja aparece 5y - 2y = 14, olvidaste distribuir el signo menos en el término de y.

Hábito final: antes de dar la respuesta, sustituye el par ordenado en las dos ecuaciones originales. Si falla una sola, el error está en un signo, no en el método.
Pista 1: Alinea las variables antes de decidir si sumas o restas.
Pista 2: Restar una ecuación equivale a multiplicar todos sus términos por -1.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu resultado sugiere que {student_error}. Antes de continuar, aplica esta regla: {rule}.
Gráfico cartesiano (x vs y): y = 6 - 1,5x: y = -1.5x + 6.0; y = 2,5x - 2: y = 2.5x + -2.0
  Descripción accesible: Dos rectas que se cortan en el punto (2, 3), solución del sistema de ecuaciones lineales.

[N4.A2] Ejercicio de práctica
Situación: en la papelería del colegio, 3 cuadernos y 4 lápices cuestan 18 dólares; 3 cuadernos y 1 lápiz cuestan 9 dólares. ¿Cuánto cuesta cada cuaderno y cada lápiz?

Modelo (ya planteado en el nodo anterior): sea x el precio de un cuaderno y y el precio de un lápiz.
3x + 4y = 18
3x + y = 9

Tu tarea es resolverlo por eliminación y dejar constancia del control de signos.

Paso 1. Alinea y observa: ¿qué incógnita aparece con el mismo coeficiente en las dos ecuaciones?
Paso 2. Decide la operación: si los coeficientes son iguales y del mismo signo, resta una ecuación de la otra para que ese término se anule.
Paso 3. Escribe con cuidado la resta, aplicando el signo menos a los tres términos de la segunda ecuación: (3x + 4y) - (3x + y) = 18 - 9. Comprueba que obtienes 3y = 9.
Paso 4. Halla el valor de y y sustitúyelo en una ecuación original para hallar x. No cierres el ejercicio con una sola incógnita: el resultado es un par ordenado.
Paso 5. Verifica el par en AMBAS ecuaciones originales, incluida la que no usaste para sustituir.

Registro solicitado en tu cuaderno:
(a) la resta completa, término por término;
(b) el par ordenado obtenido;
(c) la verificación en las dos ecuaciones;
(d) una frase que explique por qué al restar cambió el signo del término en y.

Segundo control corto: en el sistema 2x + 3y = 13 y 5x - 3y = 22, ¿sumarías o restarías? Justifica mirando los coeficientes de y antes de operar.
Pista 1: Fíjate en el coeficiente de x: es el mismo número con el mismo signo en las dos ecuaciones, así que conviene restar.
Pista 2: Al restar, el signo menos se aplica a los tres términos de la segunda ecuación, no solo al primero.
Pista 3: Comprueba tu par ordenado en la ecuación que no usaste para despejar: si falla, revisa un signo.
Retroalimentación (SOCRATIC_HINT): Estás practicando {concept}. Antes de operar, pregúntate: {guiding_question}.
Gráfico cartesiano (x (precio del cuaderno) vs y (precio del lápiz)): 3x + 4y = 18: y = -0.75x + 4.5; 3x + y = 9: y = -3.0x + 9.0
  Descripción accesible: Dos rectas que se cortan en el punto (2, 3) sobre ejes con escalas de precio.

[N4.A3] Evaluación formativa
Comprueba si controlas los signos al eliminar y si completas el par ordenado. Considera el sistema 4x + 5y = 26 y 4x - 2y = 12.
Pregunta: Al resolver el sistema 4x + 5y = 26 y 4x - 2y = 12 por eliminación, ¿cuál es la conclusión correcta?
  a) Restando se obtiene 7y = 14, es decir y = 2; al sustituir resulta x = 4 y el par (4, 2) satisface las dos ecuaciones. (marcada como correcta)
     Explicación: Correcto: al restar se distribuye el signo menos en 5y - (-2y) = 7y y en 26 - 12 = 14; luego y = 2, x = 4 y la verificación confirma el par ordenado completo.
  b) Con y = 2 es suficiente; no hace falta calcular x porque el sistema ya está resuelto.
     Explicación: La solución de un sistema es un par ordenado: si no se halla la segunda incógnita, no se sabe qué punto satisface ambas ecuaciones.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
  c) Al restar se obtiene 7y = 38, porque los lados derechos se suman para eliminar la x.
     Explicación: Si se restan las ecuaciones, también se restan los lados derechos (26 - 12). Sumar 26 + 12 corresponde a haber sumado las ecuaciones, operación que aquí no elimina la x.
     Error conceptual que diagnostica: ADD_INSTEAD_OF_SUBTRACT
  d) Al restar se obtiene 3y = 14, porque el signo menos solo cambia el signo del término en x.
     Explicación: Restar una ecuación es multiplicarla entera por -1: el signo cambia en todos sus términos, incluido -2y, que se convierte en +2y al restar.
     Error conceptual que diagnostica: INCOMPLETE_NEGATIVE_DISTRIBUTION
Pista 1: Los coeficientes de x son iguales y del mismo signo: para anularlos hay que restar.
Pista 2: Al restar, aplica el signo menos a los tres términos de la segunda ecuación y luego despeja.
Pista 3: No cierres el ejercicio con una sola incógnita: sustituye y verifica en las dos ecuaciones.
Retroalimentación (CORRECT_REINFORCEMENT): Si verificaste tu par en las dos ecuaciones, ya manejas con seguridad {concept}. Ahora pregúntate: {guiding_question}.
Gráfico cartesiano (x vs y): 4x + 5y = 26: y = -0.8x + 5.2; 4x - 2y = 12: y = 2.0x + -6.0
  Descripción accesible: Dos rectas que se cortan en el punto (4, 2), solución del sistema de ecuaciones lineales.
</nodo>
```

---

## CAL-22 (camino completo)

```text
<referencia_curricular>
Destreza CN.4.1.3 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 204. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.1.3: Indagar, con uso del microscopio, de las TIC u otros recursos, y describir las características estructurales y funcionales de las células, y clasificarlas por su grado de complejidad, nutrición, tamaño y forma.
</referencia_curricular>

<camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Describir la estructura y función de las células y clasificarlas según su complejidad, nutrición, tamaño y forma.
Nivel de Bloom objetivo: Comprender

Estructura:
- N1: La Célula: Unidad Básica de la Vida (Comprender; Explicación teórica)
- N2: Analogía: La Célula como una Fábrica (Comprender; Analogía contextual)
- N3: Ejemplo Guiado: Clasificando una Célula (Comprender; Ejemplo resuelto)
- N4: Ejercicio Práctico: Identifica el Tipo de Célula (Comprender; Ejercicio de práctica)
- N5: Evaluación Formativa: Estructura y Clasificación Celular (Comprender; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito

Nodo N1: La Célula: Unidad Básica de la Vida (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
La célula es la unidad estructural y funcional de todos los seres vivos. Está formada por una membrana celular que la delimita, un citoplasma donde ocurren las reacciones químicas, y material genético (ADN). En las células más complejas, el ADN está encerrado en un núcleo. Además, poseen orgánulos como mitocondrias (producción de energía), retículo endoplasmático (síntesis de proteínas y lípidos), entre otros. Las células se clasifican según su complejidad en procariotas (sin núcleo definido) y eucariotas (con núcleo definido y orgánulos membranosos). Según su nutrición, pueden ser autótrofas (producen su propio alimento) o heterótrofas (lo obtienen de otros). También varían en tamaño y forma según su función.
Pista 1: Recuerda que el núcleo es solo uno de los orgánulos de la célula eucariota.
Pista 2: Las mitocondrias tienen su propio ADN y se cree que provienen de bacterias ancestrales.
Retroalimentación (MISCONCEPTION_REMEDIATION): Parece que confundiste {concept}. Recuerda que {rule}. ¿Podrías explicar {guiding_question}?
Retroalimentación (CORRECT_REINFORCEMENT): ¡Muy bien! Has comprendido que {concept} y aplicado correctamente {rule}.

Nodo N2: Analogía: La Célula como una Fábrica (nivel de Bloom declarado: Comprender)

[N2.A1] Analogía contextual
Imagina una fábrica: la membrana celular es la puerta de entrada que controla lo que entra y sale; el núcleo es la oficina del gerente que contiene los planos (ADN) para producir; las mitocondrias son los generadores de energía; los ribosomas son los obreros que ensamblan las proteínas; el retículo endoplasmático es la línea de montaje; y el aparato de Golgi es el departamento de empaquetado y envío. Así como una fábrica tiene diferentes áreas para funciones específicas, la célula tiene orgánulos especializados.
Pista 1: Relaciona cada orgánulo con una parte de la fábrica.
Pista 2: Piensa en cómo la fábrica necesita energía y instrucciones para funcionar.
Retroalimentación (MISCONCEPTION_REMEDIATION): En la analogía, {student_error} no corresponde correctamente. Recuerda que {rule}. ¿Qué parte de la fábrica representaría {concept}?

Nodo N3: Ejemplo Guiado: Clasificando una Célula (nivel de Bloom declarado: Comprender)

[N3.A1] Ejemplo resuelto
Observemos una célula con núcleo definido, mitocondrias y cloroplastos. Paso 1: Identificamos la presencia de núcleo → es eucariota. Paso 2: Tiene cloroplastos → realiza fotosíntesis, por lo tanto es autótrofa. Paso 3: Su forma es rectangular y rígida (pared celular) → típica de célula vegetal. Conclusión: es una célula eucariota, autótrofa, de forma rectangular, probablemente vegetal.
Pista 1: Revisa la presencia de núcleo para determinar si es procariota o eucariota.
Pista 2: La presencia de cloroplastos indica nutrición autótrofa.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos un error en {student_error}. Recuerda que {rule}. Vuelve a revisar {guiding_question}.

Nodo N4: Ejercicio Práctico: Identifica el Tipo de Célula (nivel de Bloom declarado: Comprender)

[N4.A1] Ejercicio de práctica
Observa la siguiente descripción: 'Célula sin núcleo definido, con pared celular y que obtiene su alimento de materia orgánica en descomposición'. ¿Cómo clasificarías esta célula según su complejidad y nutrición?
Pista 1: Sin núcleo definido → procariota.
Pista 2: Obtiene alimento de materia orgánica → heterótrofa.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu respuesta sugiere que confundiste {concept}. Recuerda que {rule}. ¿Podrías intentarlo de nuevo considerando {guiding_question}?

Nodo N5: Evaluación Formativa: Estructura y Clasificación Celular (nivel de Bloom declarado: Comprender)

[N5.A1] Evaluación formativa
Responde la siguiente pregunta para verificar tu comprensión.
Pregunta: ¿Cuál de las siguientes afirmaciones sobre la célula eucariota es correcta?
  a) Posee un núcleo definido y diversos orgánulos membranosos, como mitocondrias y retículo endoplasmático. (marcada como correcta)
     Explicación: Correcto: la célula eucariota se caracteriza por tener un núcleo que encierra el ADN y un sistema de orgánulos membranosos que cumplen funciones específicas.
  b) Contiene únicamente el núcleo como orgánulo, sin otras estructuras membranosas.
     Explicación: Error conceptual: las células eucariotas poseen numerosos orgánulos además del núcleo, como mitocondrias, retículo endoplasmático, aparato de Golgi, etc.
     Error conceptual que diagnostica: EUKARYOTE_ONLY_NUCLEUS
  c) Las mitocondrias se sintetizan en el retículo endoplasmático.
     Explicación: Error conceptual: las mitocondrias no se sintetizan en el retículo endoplasmático; según la teoría endosimbiótica, provienen de bacterias ancestrales que fueron englobadas por células primitivas.
     Error conceptual que diagnostica: MITOCHONDRIA_FROM_ER
Pista 1: Revisa las características de las células eucariotas.
Pista 2: Recuerda el origen de las mitocondrias según la teoría endosimbiótica.
Retroalimentación (MISCONCEPTION_REMEDIATION): Has elegido una opción que refleja {student_error}. Recuerda que {rule}. Te invitamos a revisar {guiding_question}.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Excelente! Has comprendido correctamente {concept} y aplicado {rule}.
</camino>
```

---

## CAL-17 (nodo)

```text
<referencia_curricular>
Destreza CN.4.2.3 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 205. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.2.3: Explicar, con apoyo de modelos, el sistema inmunitario, identificar las clases de barreras inmunológicas, interpretar los tipos de inmunidad que presenta el ser humano e infiere sobre la importancia de la vacunación. [sic: el texto oficial usa 'infiere'.]
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Explicar el sistema inmunitario, las barreras de defensa y la importancia de la vacunación para la inmunidad activa.
Nivel de Bloom objetivo: Comprender
- N1: Barreras de Defensa del Cuerpo Humano (Comprender; Explicación teórica, Analogía contextual)
- N2: Inmunidad Innata y Adaptativa (Comprender; Explicación teórica, Ejemplo resuelto)
- N3: Inmunidad Activa y Pasiva (Comprender; Ejemplo resuelto, Ejercicio de práctica)
- N4: Vacunación e Inmunidad Activa Artificial (Comprender; Explicación teórica, Evaluación formativa)
- N5: Importancia de la Vacunación y Memoria Inmunológica (Comprender; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N5: Importancia de la Vacunación y Memoria Inmunológica (nivel de Bloom declarado: Comprender)

[N5.A1] Evaluación formativa
Responde la siguiente pregunta para reflexionar sobre la importancia de la vacunación y la memoria inmunológica.
Pregunta: ¿Por qué una vacuna puede tardar semanas en proteger completamente?
  a) Porque el sistema inmunitario necesita tiempo para producir anticuerpos y células de memoria tras reconocer el antígeno. (marcada como correcta)
     Explicación: Correcto: la inmunidad activa requiere que el sistema inmunitario reconozca el antígeno y desarrolle una respuesta con memoria, lo que lleva días o semanas.
  b) Porque el sistema inmunitario necesita tiempo para producir anticuerpos y células de memoria tras reconocer el antígeno.
     Explicación: La vacuna no contiene anticuerpos listos; contiene antígenos que estimulan la producción propia de anticuerpos. Confundes inmunidad activa con pasiva.
     Error conceptual que diagnostica: VACCINE_PASSIVE_IMMUNITY
  c) Porque la vacuna reemplaza al sistema inmunitario y debe aprender a defender el cuerpo.
     Explicación: La vacuna no reemplaza al sistema inmunitario, sino que lo activa. La demora se debe a la respuesta adaptativa, no a un aprendizaje del reemplazo.
     Error conceptual que diagnostica: VACCINE_REPLACES_IMMUNE_SYSTEM
Pista 1: Piensa en el tiempo que necesita el sistema inmunitario para producir anticuerpos y células de memoria.
Pista 2: Recuerda que la vacuna no transfiere defensas ya hechas ni sustituye al sistema inmunitario.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos {student_error}. Recuerda que {rule}. Para aclarar tu idea, pregúntate: {guiding_question}.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Excelente! Explicaste {concept} aplicando correctamente {rule}.
</nodo>
```

---

## CAL-13 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.8 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.8: Experimentar y explicar la relación entre masa y fuerza y la respuesta de un objeto en forma de aceleración.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 9.º de EGB Superior
Objetivo de aprendizaje: Explicar experimentalmente la relación entre masa, fuerza y aceleración, distinguiendo fuerza neta de fuerza aplicada.
Nivel de Bloom objetivo: Aplicar
- N1: Fuerza y Fuerza Neta (Comprender; Explicación teórica, Analogía contextual)
- N2: Segunda Ley de Newton: Masa, Fuerza y Aceleración (Aplicar; Ejemplo resuelto)
- N3: Practicando con Fuerza Neta y Aceleración (Aplicar; Ejercicio de práctica)
- N4: Evaluación Formativa: Fuerza Neta vs Fuerza Aplicada (Aplicar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Practicando con Fuerza Neta y Aceleración (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejercicio de práctica
Ejercicio: Un bloque de 5 kg es empujado con una fuerza aplicada de 30 N hacia la derecha, mientras que la fricción ejerce 10 N hacia la izquierda. Calcula la fuerza neta y la aceleración del bloque.
Pista 1: Calcula primero la fuerza neta restando las fuerzas opuestas.
Pista 2: Luego usa a = F_neta / m.
Pista 3: Recuerda que la masa es 5 kg, no el peso.
Retroalimentación (SOCRATIC_HINT): Para resolver, primero encuentra {concept}. Luego aplica {rule}. Si te equivocas con {student_error}, pregúntate: {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): ¡Vas bien! Sigue paso a paso y recuerda que {concept} es clave para resolver el ejercicio.
</nodo>
```

---

## CAL-16 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.9 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.9: Experimentar con la densidad de objetos sólidos, líquidos y gaseosos, al pesar, medir y registrar los datos de masa y volumen, y comunicar los resultados.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Explicar la densidad como propiedad intensiva a partir de mediciones de masa y volumen en sólidos, líquidos y gases, comunicando los resultados obtenidos.
Nivel de Bloom objetivo: Aplicar
- N1: ¿Qué es la densidad y por qué es una propiedad intensiva? (Comprender; Explicación teórica)
- N2: Analogías: el color de una tela y el bus lleno de pasajeros (Comprender; Analogía contextual)
- N3: Ejemplo resuelto: medir masa y volumen para calcular la densidad (Aplicar; Ejemplo resuelto)
- N4: Práctica guiada: densidad de un líquido y de un gas (Aplicar; Ejercicio de práctica)
- N5: Evaluación formativa: densidad intensiva vs. cantidad de materia (Analizar; Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N1 → N3: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
- N2 → N5: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N3: Ejemplo resuelto: medir masa y volumen para calcular la densidad (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejemplo resuelto
PROBLEMA: En el laboratorio se mide una piedra pequeña. La balanza registra una masa de 60 g. Para el volumen se usa una probeta con 50 mL de agua; al sumergir la piedra, el nivel sube a 75 mL. ¿Cuál es la densidad de la piedra? PASO 1 — Organizar los datos: m = 60 g; volumen inicial = 50 mL; volumen final = 75 mL. PASO 2 — Calcular el volumen del sólido por desplazamiento de agua: V = 75 mL − 50 mL = 25 mL = 25 cm³ (el sólido desaloja su propio volumen). PASO 3 — Aplicar la fórmula d = m / V: d = 60 g ÷ 25 cm³. PASO 4 — Calcular y escribir unidades: d = 2,4 g/cm³. PASO 5 — Comunicar y comparar: 2,4 g/cm³ corresponde a un material rocoso como el hormigón o ciertas piedras; es mayor que la densidad del agua (1 g/cm³), por eso la piedra se hunde. VERIFICACIÓN CLAVE: si hubiéramos partido la piedra en dos mitades, cada mitad tendría 30 g y 12,5 cm³, y su densidad seguiría siendo 60/25 = 30/12,5 = 2,4 g/cm³. La densidad es intensiva: la razón se conserva aunque cambie el tamaño de la muestra.
Pista 1: En sólidos irregulares, el volumen se obtiene por diferencia: V = V(final) − V(inicial) de la probeta.
Pista 2: 1 mL = 1 cm³, así que puedes usar mL directamente cuando trabajas en g/cm³.
Pista 3: Antes de dividir, verifica que la masa y el volumen correspondan a la MISMA muestra.
Retroalimentación (MISCONCEPTION_REMEDIATION): Tu procedimiento contiene {student_error}. Repasa la regla: {rule}. Antes de volver a calcular, respóndete: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): ¡Correcto! Obtuviste el mismo valor que el ejemplo porque aplicaste {rule} y respetaste las unidades de {concept}.
</nodo>
```

---

## CAL-02 (nodo)

```text
<referencia_curricular>
Destreza CN.4.4.10 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 209. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.4.10: Investigar en forma documental sobre el cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formular hipótesis sobre sus causas y registrar evidencias sobre la actividad humana y el impacto de esta en el clima.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 10.º de EGB Superior
Objetivo de aprendizaje: Investigar las causas y evidencias del cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo.
Nivel de Bloom objetivo: Analizar
- N1: Evidencias del cambio climático (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: Causas humanas y gases de efecto invernadero (Comprender; Explicación teórica, Evaluación formativa)
- N3: Interpretación de datos climáticos (Aplicar; Ejemplo resuelto, Ejercicio de práctica, Evaluación formativa)
- N4: Efectos en casquetes polares, nevados y capas de hielo (Analizar; Explicación teórica, Analogía contextual, Ejercicio de práctica)
- N5: Análisis causa-efecto y formulación de hipótesis (Analizar; Ejercicio de práctica, Evaluación formativa)
- N6: Refuerzo: causas del cambio climático y el ozono (Comprender; Explicación teórica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N4 → N5: prerrequisito
- N2 → N6: rama de remediación (si el dominio es LT 0.5)
- N6 → N3: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N2: Causas humanas y gases de efecto invernadero (nivel de Bloom declarado: Comprender)

[N2.A1] Explicación teórica
El efecto invernadero es un proceso natural que mantiene la Tierra habitable. La radiación solar llega a la superficie, esta se calienta y devuelve energía hacia el espacio en forma de radiación infrarroja. Los gases de efecto invernadero (vapor de agua, dióxido de carbono, metano, óxido nitroso) absorben parte de esa energía y la reemiten en todas direcciones, incluida la superficie. Sin ellos, la temperatura media del planeta sería decenas de grados menor.

El problema aparece cuando la actividad humana aumenta demasiado la concentración de esos gases. Desde la Revolución Industrial, el CO2 atmosférico pasó de unas 280 a más de 420 partes por millón. Las principales causas humanas son: la quema de combustibles fósiles (petróleo, carbón y gas natural) para transporte, electricidad e industria; la deforestación, que elimina árboles capaces de capturar CO2; la agricultura y la ganadería, que liberan metano; algunos procesos industriales como la producción de cemento; y la descomposición de residuos en rellenos sanitarios.

Es clave no confundir dos problemas distintos. El agujero de la capa de ozono es el adelgazamiento del ozono estratosférico, provocado principalmente por los clorofluorocarbonos (CFC) de refrigerantes y aerosoles; su función es filtrar la radiación ultravioleta. Su influencia sobre el calentamiento global actual es pequeña comparada con la de los gases de efecto invernadero acumulados por la actividad humana. Por eso, cuidar la capa de ozono no resuelve por sí solo el cambio climático, ni el exceso de CO2 es la causa directa del agujero de ozono.

Otra idea errónea frecuente es creer que el efecto invernadero es 'malo' en sí mismo. Es necesario: lo que cambió es su intensidad por la acumulación de gases. Tampoco se debe atribuir el calentamiento actual solo a ciclos naturales del Sol: las mediciones muestran que los factores naturales no explican la subida sostenida de temperatura de las últimas décadas, mientras que sí lo hacen las emisiones humanas. Este nodo se apoya en las evidencias revisadas antes: las tendencias de largo plazo que registran la temperatura, el nivel del mar y la concentración de gases.
Pista 1: Piensa en qué diferencia existe entre un proceso natural necesario y su intensificación por actividades humanas.
Pista 2: Pregúntate qué gas destruye el ozono y cuál retiene calor: no son los mismos.
Retroalimentación (SOCRATIC_HINT): Estás trabajando con {concept}. Antes de responder, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: relacionaste {concept} con las causas humanas y no lo confundiste con el agujero de ozono.

[N2.A2] Evaluación formativa
Responde la siguiente pregunta para comprobar si distingues el efecto invernadero del agujero de ozono y si reconoces cuál es la causa principal del calentamiento global actual. Lee con atención todas las opciones antes de elegir.
Pregunta: ¿Cuál afirmación explica mejor la relación entre el agujero de ozono y el calentamiento global actual?
  a) El agujero de ozono, causado por los CFC, tiene un efecto pequeño sobre el clima; la mayor parte del calentamiento actual se debe al aumento de gases de efecto invernadero por actividades humanas. (marcada como correcta)
     Explicación: Es correcta porque separa ambos problemas: el ozono filtra radiación ultravioleta y los gases de efecto invernadero retienen calor; la influencia del agujero de ozono sobre el clima es pequeña frente a las emisiones humanas de CO2, metano y óxido nitroso.
  b) El agujero de ozono es la causa principal del calentamiento global, porque al abrirse deja entrar más radiación solar hacia la superficie.
     Explicación: Confunde los dos fenómenos: el agujero de ozono permite el paso de más radiación ultravioleta, no de más calor, y su papel en el calentamiento actual es pequeño comparado con los gases de efecto invernadero.
     Error conceptual que diagnostica: OZONE_HOLE_CAUSES_CLIMATE
  c) El efecto invernadero es un problema causado únicamente por los CFC de refrigerantes y aerosoles.
     Explicación: Atribuye al efecto invernadero las sustancias que dañan la capa de ozono. El efecto invernadero depende del CO2, metano, óxido nitroso y vapor de agua; los CFC son responsables del agujero de ozono.
     Error conceptual que diagnostica: GREENHOUSE_EFFECT_ATTRIBUTED_TO_CFC_ONLY
  d) El calentamiento actual se explica solo por ciclos naturales del Sol, sin relación con la actividad humana.
     Explicación: Los factores naturales no explican la subida sostenida de temperatura de las últimas décadas; las mediciones de concentración de gases y de temperatura coinciden con el aumento de emisiones humanas.
     Error conceptual que diagnostica: NATURAL_CYCLES_ONLY
Pista 1: Recuerda qué sustancias destruyen el ozono estratosférico y qué gases retienen la radiación infrarroja.
Pista 2: Piensa qué evidencia sostiene que el calentamiento actual no se explica solo por causas naturales.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}. Vuelve a leer las opciones y compáralas con esa idea.
Retroalimentación (SOCRATIC_HINT): Para responder sobre {concept}, pregúntate: {guiding_question}
</nodo>
```

---

## CAL-15 (nodo)

```text
<referencia_curricular>
Destreza CN.4.3.9 (Currículo Nacional de Educación General Básica Superior, Ciencias Naturales (MINEDUC, 2019), p. 207. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño CN.4.3.9: Experimentar con la densidad de objetos sólidos, líquidos y gaseosos, al pesar, medir y registrar los datos de masa y volumen, y comunicar los resultados.
</referencia_curricular>

<resumen_del_camino>
Área: Ciencias Naturales
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Explicar la densidad como propiedad intensiva a partir de mediciones de masa y volumen en sólidos, líquidos y gases.
Nivel de Bloom objetivo: Aplicar
- N1: Medición de masa y volumen (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N2: La densidad como propiedad intensiva (Comprender; Explicación teórica, Analogía contextual, Evaluación formativa)
- N3: Cálculo de densidad a partir de masa y volumen (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N4: Densidad en sólidos, líquidos y gases (Aplicar; Ejercicio de práctica, Evaluación formativa)
- N5: Refuerzo: la densidad no depende del tamaño (Comprender; Analogía contextual, Explicación teórica)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
- N2 → N5: rama de remediación (si el dominio es LT 0.6)
</resumen_del_camino>

<nodo>
Nodo N3: Cálculo de densidad a partir de masa y volumen (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejemplo resuelto
PROBLEMA: Una muestra de metal tiene una masa de 78 g y ocupa un volumen de 10 cm³. ¿Cuál es su densidad?

PASO 1. Identificar los datos con sus unidades: masa m = 78 g; volumen V = 10 cm³.

PASO 2. Elegir la relación entre las magnitudes: la densidad es la masa contenida en cada unidad de volumen, por eso d = m ÷ V.

PASO 3. Sustituir los datos: d = 78 g ÷ 10 cm³.

PASO 4. Dividir y arrastrar las unidades: 78 ÷ 10 = 7,8; y g ÷ cm³ = g/cm³. Entonces d = 7,8 g/cm³.

PASO 5. Interpretar el resultado: cada 1 cm³ de ese metal tiene 7,8 g de masa. Comparando con los valores conocidos (hierro ≈ 7,8 g/cm³), la muestra podría ser hierro.

EQUIVALENCIA DE UNIDADES: 1 cm³ = 1 mL, por lo que 7,8 g/cm³ es lo mismo que 7,8 g/mL. En cambio, si la masa viniera en kg habría que convertirla a g antes de dividir (por ejemplo, 0,6 kg = 600 g).

LA MISMA FÓRMULA AL REVÉS: si un líquido tiene densidad 0,8 g/mL y tomamos 25 mL, la masa se obtiene multiplicando: m = d × V = 0,8 g/mL × 25 mL = 20 g. Y si conocemos la masa y la densidad, el volumen es V = m ÷ d.

CUIDADO CON: invertir el cociente y dividir volumen entre masa; sumar masa y volumen en lugar de dividir; olvidar las unidades en el resultado.
Pregunta: En el ejemplo, la densidad del metal es 7,8 g/cm³. ¿Cómo se interpreta ese valor?
  a) Cada 1 cm³ de ese metal tiene una masa de 7,8 g. (marcada como correcta)
     Explicación: Correcto: la densidad indica la masa por unidad de volumen, es decir, 7,8 g por cada cm³.
  b) Ese metal siempre tiene 7,8 g de masa, sin importar su tamaño.
     Explicación: Confunde una propiedad intensiva con la masa total: la masa cambia con el tamaño de la muestra, la densidad no.
     Error conceptual que diagnostica: DENSITY_EXTENSIVE
  c) Cada 1 g de ese metal ocupa un volumen de 7,8 cm³.
     Explicación: Invierte la relación: se obtuvo dividiendo volumen entre masa en lugar de masa entre volumen.
     Error conceptual que diagnostica: INVERTED_FORMULA
Pista 1: Antes de operar, pregúntate qué significa densidad: ¿cuánta masa hay en cada unidad de volumen?
Pista 2: Verifica las unidades: si la masa está en kg y el volumen en cm³, primero convierte para que el resultado sea coherente.
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisa el paso en el que {student_error}. Recuerda que {rule}.
Retroalimentación (SOCRATIC_HINT): Antes de dividir, pregúntate: {guiding_question}

[N3.A2] Ejercicio de práctica
Aplica la relación d = m ÷ V en estos datos de laboratorio. En todos los casos escribe el resultado con sus unidades y explica qué sustancia podría ser.

1) Masa = 54 g; volumen = 20 cm³. Pista de comparación: aluminio ≈ 2,7 g/cm³.
2) Masa = 45 g; volumen = 50 mL. Pista de comparación: aceite ≈ 0,9 g/mL.
3) Un cubo de 3 cm de arista tiene masa 216 g (recuerda que el volumen del cubo es arista × arista × arista).
4) Masa = 0,6 kg; volumen = 200 cm³. Ojo: convierte la masa a gramos antes de dividir.
5) Reto inverso: un líquido tiene densidad 1,2 g/mL. ¿Qué volumen ocupan 30 g?

PROCEDIMIENTO SUGERIDO PARA CADA EJERCICIO: (a) anota masa y volumen con unidades; (b) si las unidades no son compatibles, convierte; (c) divide masa entre volumen; (d) escribe la unidad compuesta (g/cm³ o g/mL); (e) interpreta el valor comparándolo con sustancias conocidas.

AUTOEVALUACIÓN: si en algún ejercicio obtuviste un número mayor que la masa o un resultado sin unidades, revisa si invertiste el cociente o si olvidaste las unidades.
Pregunta: Un líquido tiene 45 g de masa y ocupa 50 mL. ¿Cuál es su densidad?
  a) 0,9 g/mL (marcada como correcta)
     Explicación: Correcto: 45 g ÷ 50 mL = 0,9 g/mL, un valor compatible con el aceite.
  b) 1,11 g/mL
     Explicación: Dividió volumen entre masa; la densidad se obtiene con la masa en el numerador.
     Error conceptual que diagnostica: INVERTED_FORMULA
  c) 95 g/cm³
     Explicación: Sumó masa y volumen en lugar de dividirlos, tratando magnitudes distintas como si fueran comparables.
     Error conceptual que diagnostica: MASS_VOLUME_CONFUSION
Pista 1: ¿Dividiste masa entre volumen, o volumen entre masa? Compara el resultado con los valores conocidos de la lista.
Pista 2: En el ejercicio 4, ¿qué debes hacer antes de dividir si la masa está en kilogramos?
Retroalimentación (SOCRATIC_HINT): Fíjate en el resultado que obtuviste: {student_error}. ¿Qué te sugiere eso sobre {concept}?
Retroalimentación (CORRECT_REINFORCEMENT): Tu cálculo de {concept} coincide con el valor esperado. Ahora pregúntate: {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Un buen cálculo en ciencias siempre incluye unidades. Sigue practicando {concept} paso a paso.
</nodo>
```

---

## CAL-19 (nodo)

```text
<referencia_curricular>
Destreza M.4.1.10 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 388. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.10: Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.18 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.18: Calcular potencias de números racionales con exponentes enteros. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.

Destreza M.4.1.20 (Currículo Nacional de Educación General Básica Superior, Matemática (MINEDUC, 2019), p. 389. https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf):
Destreza con Criterio de Desempeño M.4.1.20: Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. Criterio de evaluación CE.M.4.1: Emplea las relaciones de orden, las propiedades algebraicas (adición y multiplicación), las operaciones con distintos tipos de números (Z, Q, I) y expresiones algebraicas, para afrontar inecuaciones y ecuaciones con soluciones de diferentes campos numéricos, y resolver problemas de la vida real, seleccionando la forma de cálculo apropiada e interpretando y juzgando las soluciones obtenidas dentro del contexto del problema; analiza la necesidad del uso de la tecnología.
</referencia_curricular>

<resumen_del_camino>
Área: Matemática
Grado: 8.º de EGB Superior
Objetivo de aprendizaje: Resolver ecuaciones de primer grado con una incógnita en el conjunto de los números enteros en situaciones cotidianas y verificar la solución.
Nivel de Bloom objetivo: Aplicar
- N1: Comprendiendo la Igualdad y las Ecuaciones (Comprender; Explicación teórica, Analogía contextual)
- N2: Resolviendo Ecuaciones de Suma y Resta (Aplicar; Ejemplo resuelto, Ejercicio de práctica)
- N3: Resolviendo Ecuaciones de Multiplicación y División (Aplicar; Ejemplo resuelto, Evaluación formativa)
- N4: Verificación de Soluciones y Problemas Cotidianos (Aplicar; Ejercicio de práctica, Evaluación formativa)
Conexiones:
- N1 → N2: prerrequisito
- N2 → N3: prerrequisito
- N3 → N4: prerrequisito
</resumen_del_camino>

<nodo>
Nodo N1: Comprendiendo la Igualdad y las Ecuaciones (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Una ecuación es una igualdad matemática que contiene una o más incógnitas. Resolver una ecuación de primer grado con una incógnita significa encontrar el valor de la incógnita que hace que la igualdad sea verdadera. Por ejemplo, en la ecuación x + 3 = 8, el valor x = 5 es la solución porque 5 + 3 = 8. Las ecuaciones se pueden resolver aplicando las propiedades de la igualdad: si sumamos, restamos, multiplicamos o dividimos por un mismo número (distinto de cero) en ambos lados de la ecuación, la igualdad se mantiene. Esto es útil para despejar la incógnita.
Pista 1: Recuerda que una ecuación es como una balanza en equilibrio.
Pista 2: Cualquier operación que apliques a un lado debes aplicarla también al otro lado.
Retroalimentación (SOCRATIC_HINT): Parece que necesitas repasar el concepto de igualdad. Recuerda: {rule}. Por ejemplo, si tienes {concept}, ¿qué operación aplicarías en ambos lados para mantener el equilibrio? {guiding_question}

[N1.A2] Analogía contextual
Imagina una balanza de dos platos en equilibrio. En el plato izquierdo hay una caja con x manzanas y 3 manzanas sueltas; en el derecho hay 8 manzanas. La balanza representa la ecuación x + 3 = 8. Para encontrar cuántas manzanas hay en la caja, debes quitar 3 manzanas de ambos platos para mantener el equilibrio. Así, x + 3 - 3 = 8 - 3, lo que da x = 5. Esta analogía muestra cómo las operaciones inversas nos ayudan a despejar la incógnita.
Pista 1: Piensa en la ecuación como una balanza: lo que haces a un lado, lo haces al otro.
Pista 2: Para deshacer una suma, resta; para deshacer una resta, suma.
Retroalimentación (MISCONCEPTION_REMEDIATION): Olvidaste mantener el equilibrio. Si aplicas {student_error} en un solo lado, la balanza se desequilibra. Recuerda: {rule}. {guiding_question}
</nodo>
```
