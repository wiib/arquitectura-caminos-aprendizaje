# Revisión de errores de corrección (§6.3)

25 casos. Para cada uno, decida en la hoja si el artefacto indicado tiene un error matemático o científico: `error`, `sin_error` o `dudoso` (los dudosos los deciden ambos integrantes), con un motivo de una línea. Las marcas de los jueces orientan; no deciden.

## R001 · artefacto N2.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Para x + 2 < 6, al restar 2 se obtiene x < 4, por lo que el conjunto solución es (-∞; 4) en Q, con el 4 excluido. Los valores 2 y 3 cumplen. El 4 no cumple porque 4 + 2 = 6 no es menor que 6. Para x + 2 = 6 la única solución es x = 4.. Detalle: Las afirmaciones sobre la solución de x + 2 < 6, la exclusión del 4, la ecuación x + 2 = 6 y los ejemplos 2, 3, -1 y 0 son correctas. Sin embargo, la Figura 1 indica «Intervalo x < 4: [-1; 4)», lo que es falso como conjunto solución: el intervalo correcto es (-∞; 4), como señala el propio texto. La figura sugiere que -1 es cota inferior de la solución, lo que enseña algo incorrecto aunque se trate de un recorte visual de la recta.
- Solución propia: x + 2 < 6 equivale a x < 4; el conjunto solución es {x ∈ Q | x < 4}, que en intervalo es (-∞; 4), con el 4 excluido. Los ejemplos -1, 0, 2, 3 y 3,9 cumplen. En x + 2 = 6 la única solución es x = 4.. Detalle: Los cálculos y afirmaciones del texto son correctos (x = 4 para la ecuación, 4 excluido en x < 4, 4 incluido en x ≤ 4, y la notación {x ∈ Q | x < 4} y (-∞; 4)). Sin embargo, la Figura 1 rotula «Intervalo x < 4: [-1; 4)», lo que presenta como conjunto solución un intervalo acotado por -1 y con -1 incluido. Esto contradice el texto, que indica (-∞; 4). La recta mostrada es solo una ventana de visualización, pero el rótulo enseña algo falso sobre el conjunto solución. Además, las retroalimentaciones contienen marcadores sin completar ({concept}, {guiding_question}), que no son errores matemáticos pero impiden usar el material tal como está.
- Solución propia: x + 2 = 6 tiene solución única x = 4. La inecuación x + 2 < 6 equivale a x < 4, con conjunto solución {x ∈ Q | x < 4}, que en la recta numérica se representa como (-∞; 4) y no como [-1; 4). Los valores -1, 0, 2, 3 y 3,9 cumplen la desigualdad. El 4 no pertenece al conjunto porque 4 + 2 = 6 no es menor que 6.. Detalle: Los cálculos del texto son correctos (x = 4; 4 + 2 = 6 no es menor que 6; los ejemplos -1, 0, 2, 3 y 3,9 cumplen x + 2 < 6). Sin embargo, la Figura 1 rotula el «Intervalo x < 4» como [-1; 4). Esto enseña algo falso: el conjunto solución no está acotado por -1, pues incluye todos los racionales menores que 4 (por ejemplo, -10). Además contradice el propio texto, que indica (-∞; 4). El error está en la representación gráfica y no en el cálculo, pero el estudiante podría concluir que -1 es un límite del conjunto solución.

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Inecuación, desigualdad y conjunto solución (nivel de Bloom declarado: Comprender)

[N2.A1] Explicación teórica
Hasta ahora trabajaste con igualdades y con el orden entre números racionales. Ahora combinaremos ambas ideas: una expresión algebraica que, en lugar de afirmar que dos cantidades son iguales, afirma que una es menor o mayor que la otra.

Una inecuación de primer grado con una incógnita es una desigualdad entre expresiones algebraicas en la que la incógnita aparece con exponente 1, por ejemplo x + 2 < 6 o 3x ≤ 12. Los símbolos de desigualdad son < (menor que), > (mayor que), ≤ (menor o igual que) y ≥ (mayor o igual que). Una desigualdad, en cambio, es simplemente la comparación entre dos cantidades, tenga o no incógnita: 3 < 5 es una desigualdad verdadera que no es una inecuación. El conjunto solución de una inecuación es el conjunto de todos los números racionales que, al reemplazar a la incógnita, hacen verdadera la desigualdad.

La recta va de -1 a 7. La zona sombreada reúne todos los números menores que 4; el extremo 4 queda abierto porque la desigualdad es estricta. Los puntos 2 y 3 aparecen rellenos como ejemplos de valores que pertenecen al conjunto solución.

La diferencia esencial con una ecuación está en el tamaño de la respuesta. En la ecuación x + 2 = 6 hay un solo valor que cumple la igualdad: x = 4. En la inecuación x + 2 < 6 hay infinitos valores que cumplen: -1, 0, 2, 3, 3,9... y todos los racionales menores que 4. Por eso el conjunto solución se describe con una condición ({x ∈ Q | x < 4}), con un intervalo ((-∞; 4)) o con una zona sombreada en la recta numérica, y no con un único número. Además, el símbolo del borde importa: en x < 4 el 4 no pertenece al conjunto solución porque 4 + 2 = 6 no es menor que 6, mientras que en x ≤ 4 el 4 sí pertenece. Comprobar un valor siempre es válido: basta sustituirlo en la expresión original y ver si la desigualdad resulta verdadera.

Una inecuación no se resuelve buscando un número, sino describiendo un conjunto: su conjunto solución. Ese conjunto puede ser infinito, se expresa con una condición, un intervalo o una zona en la recta numérica, y el extremo entra o no según el símbolo sea ≤ o <.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -1 a 7, marcas cada 1
    Punto «2 cumple» en 2 (lleno, incluido)
    Punto «3 cumple» en 3 (lleno, incluido)
    Intervalo «x < 4»: [-1; 4)
Pista 1: Pregúntate cuántos valores cumplen la desigualdad: ¿uno solo o muchos?
Pista 2: Antes de decidir si el extremo entra en el conjunto solución, sustitúyelo en la expresión original.
Retroalimentación (SOCRATIC_HINT): Si el concepto es {concept}, pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: reconoces que {concept} describe un conjunto de valores y no un único valor.

[N2.A2] Evaluación formativa
En una tienda, el precio de un cuaderno es de 3 dólares y dispones de 12 dólares como máximo. La situación se escribe con la inecuación 3x ≤ 12, donde x es la cantidad de cuadernos que puedes comprar. Antes de responder, recuerda que una inecuación no tiene una solución única, sino un conjunto solución.

Para describir ese conjunto solución revisa dos cosas: qué valores hacen verdadera la desigualdad y si el valor del borde cumple o no la condición, según el símbolo sea ≤ o <.

¿Cuál es el conjunto solución de la inecuación 3x ≤ 12?
Pregunta: ¿Cuál es el conjunto solución de la inecuación 3x ≤ 12?
  a) Todos los números racionales menores o iguales que 4, incluido el 4. (marcada como correcta)
     Explicación: Correcto: al dividir ambos miembros entre 3 se obtiene x ≤ 4, y como la desigualdad no es estricta el 4 sí pertenece al conjunto solución.
  b) Solamente el número 4, porque al despejar se obtiene 4.
     Explicación: Se resuelve la inecuación como si fuera una ecuación y se devuelve un único valor; en realidad infinitos números racionales cumplen 3x ≤ 12.
     Error conceptual que diagnostica: INEQUALITY_AS_EQUATION
  c) Todos los números racionales menores que 4, sin incluir el 4.
     Explicación: Se confunde ≤ con <: al probar el 4 se obtiene 12 ≤ 12, que es verdadero, así que el 4 sí pertenece al conjunto solución.
     Error conceptual que diagnostica: STRICT_VS_NONSTRICT_CONFUSION
  d) Todos los números racionales mayores que 4.
     Explicación: Se invierte la dirección de la desigualdad: un valor como 5 da 15 ≤ 12, que es falso, por lo que queda fuera del conjunto solución.
     Error conceptual que diagnostica: REVERSED_ORDER_DIRECTION
Pista 1: Comprueba si el número 4 cumple la desigualdad antes de decidir si entra en el conjunto.
Pista 2: Pregúntate si hay un solo número que cumple 3x ≤ 12 o si hay muchos.
Retroalimentación (MISCONCEPTION_REMEDIATION): Notamos que {student_error}. Recuerda que {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas bien al detenerte a pensar en {concept}; prueba un valor y vuelve a decidir.
```

## R002 · artefacto N4.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: x - x/2 - x/3 = 5 implica x/6 = 5, por lo que x = 30. Comprobación: 30 - 15 - 10 = 5.. Detalle: La solución x = 30 y su comprobación en la opción a) son correctas. Sin embargo, la explicación del distractor b) afirma que 5 dividido entre 2/5 da 6, pero el resultado real es 12,5. Esa afirmación numérica es falsa.
- Solución propia: x - x/2 - x/3 = x/6 = 5, por tanto x = 30. Comprobación: 30 - 15 - 10 = 5. La opción a) es correcta. Para la opción b), 1/2 + 1/3 = 5/6 y 5 ÷ (2/5) = 12.5, no 6. Para la opción c), 1 - 1/2 - 1/3 = 1/6, positivo, y con x = -30 el lado izquierdo da -5, no 5.. Detalle: La respuesta marcada como correcta (x = 30) y su comprobación son correctas. Sin embargo, la explicación del distractor b) afirma que 5 entre 2/5 da 6, lo cual es falso (da 12.5). La explicación del distractor c) afirma que 1 - 1/2 - 1/3 produce un coeficiente negativo, lo cual también es falso (el coeficiente es 1/6). El material enseña dos afirmaciones aritméticas incorrectas en la retroalimentación de distractores.
- Solución propia: x - x/2 - x/3 = 5 se reduce a x/6 = 5, luego x = 30. Comprobación: 30 - 15 - 10 = 5. La opción a) es correcta.. Detalle: La respuesta correcta (x = 30) y su comprobación son válidas. Sin embargo, la opción b) afirma que 5 dividido entre 2/5 da 6, cuando en realidad da 12.5. El material presenta una cuenta falsa como resultado de un razonamiento erróneo. No altera la opción marcada como correcta, pero enseña un dato incorrecto.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Comprobación de la solución y resolución de problemas (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejercicio de práctica
Mateo destina la mitad de su presupuesto semanal a la compra de alimentos y la tercera parte a materiales de estudio. Tras realizar ambos gastos, le sobran exactamente 5 dólares. Esta situación se modela con la ecuación x - (1/2)x - (1/3)x = 5, donde x representa el presupuesto total en dólares. Resuelve la ecuación para hallar x y verifica cuál de las opciones muestra la solución con su comprobación correcta.

¿Cuál es el valor del presupuesto total x y su comprobación numérica correcta?
Pregunta: ¿Cuál es el valor del presupuesto total x y su comprobación numérica correcta?
  a) x = 30 dólares, porque 30 - (1/2)(30) - (1/3)(30) = 30 - 15 - 10 = 5. (marcada como correcta)
     Explicación: Es correcto. Al restar las fracciones con común denominador 6 se obtiene (1/6)x = 5, por lo que x = 30. Al sustituir 30 en la ecuación original, se comprueba que 30 - 15 - 10 = 5.
  b) x = 6 dólares, porque al sumar 1/2 con 1/3 se obtiene 2/5 y al dividir 5 entre esa cantidad da 6.
     Explicación: Comete el error de sumar fracciones sumando directamente numeradores y denominadores (1+1)/(2+3) en lugar de utilizar el mínimo común denominador.
     Error conceptual que diagnostica: FRACTION_OPERATION_ERROR
  c) x = -30 dólares, porque al operar los términos con x en el lado izquierdo el resultado queda con signo negativo.
     Explicación: Comete un error de signo al calcular 1 - 1/2 - 1/3, interpretando incorrectamente que la resta resulta en un coeficiente negativo para la incógnita.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
Pista 1: Encuentra el mínimo común denominador entre 2 y 3 para reducir los términos semejantes con x.
Pista 2: Para verificar tu resultado, sustituye el valor numérico obtenido en el lugar de x en la ecuación original y comprueba que ambos lados sean iguales.
Retroalimentación (SOCRATIC_HINT): Para comprobar tu solución en relación con {concept}, aplica la siguiente pregunta guía: {guiding_question}

[N4.A2] Evaluación formativa
Se plantea la siguiente ecuación lineal en los números racionales: (x + 1)/2 - (x - 3)/3 = 4. Para resolverla y comprobar su validez, se debe determinar el valor de x en Q y verificar la igualdad numérica sustituyendo dicho valor en la expresión original.

¿Cuál es la solución correcta de la ecuación y su respectiva comprobación numérica?
Pregunta: ¿Cuál es la solución correcta de la ecuación y su respectiva comprobación numérica?
  a) x = 15, ya que al sustituir se tiene (15 + 1)/2 - (15 - 3)/3 = 16/2 - 12/3 = 8 - 4 = 4. (marcada como correcta)
     Explicación: Es correcto. Al multiplicar toda la ecuación por el mcm 6 se obtiene 3(x + 1) - 2(x - 3) = 24. Distribuyendo adecuadamente: 3x + 3 - 2x + 6 = 24, lo que da x + 9 = 24 y x = 15. La sustitución confirma la igualdad 4 = 4.
  b) x = 27, ya que al eliminar denominadores resulta 3x + 3 - 2x - 6 = 24, produciendo x - 3 = 24.
     Explicación: Comete el error de no distribuir el signo negativo al segundo término del binomio: calculó -2 * (-3) como -6 en lugar de +6.
     Error conceptual que diagnostica: DISTRIBUTIVE_OMISSION_ERROR
  c) x = -5, ya que al multiplicar los numeradores por 3 y 2 se mantiene el miembro derecho igual a 4, obteniendo x + 9 = 4.
     Explicación: Comete el error de multiplicar solo el miembro izquierdo por el mínimo común múltiplo (6), olvidando multiplicar también el término del miembro derecho (4 * 6 = 24).
     Error conceptual que diagnostica: FRACTION_OPERATION_ERROR
Pista 1: Recuerda multiplicar todos los términos de ambos lados de la igualdad por el mínimo común múltiplo de los denominadores (mcm = 6).
Pista 2: Ten especial cuidado con el signo menos delante de la segunda fracción: afecta a los dos términos de su numerador al aplicar la propiedad distributiva.
Retroalimentación (MISCONCEPTION_REMEDIATION): Se ha detectado el siguiente error: {student_error}. Recuerda aplicar la regla: {rule}
```

## R003 · artefacto N4.A2

**Verificación determinista:** no coincide (ecuación 60=10 y: esperado 6, marcado 10)

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Comprobación e interpretación de soluciones (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
Resuelve la ecuación x/3 + 1/2 = 5/6 y comprueba que la solución satisface la ecuación original. La comprobación no es un trámite: es la parte del proceso que confirma si el despeje fue correcto.

El diagrama muestra cuatro pasos encadenados: sustituir la solución en la ecuación original, calcular el miembro izquierdo, calcular el miembro derecho y comparar ambos valores. Si coinciden, la solución es válida; si no coinciden, hay que revisar el despeje y las operaciones.

Eliminar denominadores: El mcm de 3, 2 y 6 es 6. Multiplicamos cada término completo por 6 para obtener una ecuación equivalente sin denominadores.
2x + 3 = 5
Despejar la incógnita: Restamos 3 en ambos miembros y luego dividimos entre 2.
2x = 2, entonces x = 1
Sustituir en la ecuación original: Reemplazamos x por 1 en la ecuación tal como estaba escrita, no en la versión sin denominadores.
1/3 + 1/2
Calcular cada miembro por separado: Usamos denominador común 6 en el miembro izquierdo; el derecho ya está en sextos.
2/6 + 3/6 = 5/6
Comparar los dos valores: El miembro izquierdo da 5/6 y el derecho también es 5/6, así que la igualdad se cumple.
Resultado: x = 1, comprobado: 1/3 + 1/2 = 5/6.

Un error frecuente es comprobar en la ecuación ya transformada: se reemplaza x = 1 en 2x + 3 = 5 y se obtiene 5 = 5, lo cual siempre sale bien aunque el despeje tenga errores. La comprobación solo tiene valor si se hace en la ecuación original.

Resolver te da una candidata a solución; comprobar la confirma. Siempre se sustituye en la ecuación original, se calculan los dos miembros por separado y se comparan: si son iguales, la solución es válida.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (bifurcación):
    [inicio] Sustituir la solución en la ecuación original
    [paso] Calcular el miembro izquierdo
    [paso] Calcular el miembro derecho
    [decisión] ¿Coinciden los dos valores?
    [fin] La solución es válida
    [fin] Revisar el despeje y las operaciones
    «Sustituir la solución en la ecuación original» → «Calcular el miembro izquierdo»
    «Calcular el miembro izquierdo» → «Calcular el miembro derecho»
    «Calcular el miembro derecho» → «¿Coinciden los dos valores?»
    «¿Coinciden los dos valores?» → «La solución es válida» (Sí)
    «¿Coinciden los dos valores?» → «Revisar el despeje y las operaciones» (No)
Pista 1: Al comprobar, usa la ecuación tal como te la dieron, con sus denominadores.
Retroalimentación (SOCRATIC_HINT): Para validar {concept}, pregúntate: {guiding_question}

[N4.A2] Ejercicio de práctica
Ana compró 3 cuadernos iguales y pagó con un billete de 10 dólares. Le devolvieron 1,60 dólares. Si cada cuaderno cuesta x dólares, la situación se escribe como 3x + 1,60 = 10. Resuelve la ecuación y elige la opción que muestre la solución con su comprobación correcta.

¿Cuál es la solución de 3x + 1,60 = 10 y su comprobación correcta en la ecuación original?
Pregunta: ¿Cuál es la solución de 3x + 1,60 = 10 y su comprobación correcta en la ecuación original?
  a) x = 2,80, porque 3x = 8,40; al comprobar, 3(2,80) + 1,60 = 8,40 + 1,60 = 10. (marcada como correcta)
     Explicación: Se resta 1,60 en ambos miembros y luego se divide entre 3; la sustitución en la ecuación original reproduce la igualdad.
  b) x = 3,33, porque 3x = 10; al comprobar, 3(3,33) = 9,99, que es casi 10.
     Explicación: Se ignoró el término constante: no se restó el cambio de 1,60 antes de dividir, y la comprobación se hizo en una ecuación incompleta en lugar de la original.
     Error conceptual que diagnostica: OMITTED_CONSTANT_TERM
  c) x = 3,87, porque 3x = 11,60; al comprobar, 3(3,87) - 1,60 = 10,01.
     Explicación: Se sumó el cambio en vez de restarlo al pasar el término al otro miembro, y además se cambió el signo del término al comprobar.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  d) x = 2,80, pero al comprobar solo se calcula 3(2,80) = 8,40, que no es 10, así que el problema no tiene solución.
     Explicación: La comprobación está incompleta: se olvidó sumar el término constante del miembro izquierdo y se comparó con el miembro derecho sin terminar el cálculo.
     Error conceptual que diagnostica: INCOMPLETE_VERIFICATION
Pista 1: Antes de dividir, deja solo el término con x: separa el cambio recibido.
Pista 2: En la comprobación, sustituye el valor en la ecuación original y calcula cada miembro completo, sin saltarte ningún término.
Retroalimentación (MISCONCEPTION_REMEDIATION): Vemos que {student_error}. Recuerda que {rule}.
Retroalimentación (SOCRATIC_HINT): Si sustituyes en {concept}, {guiding_question}
```

## R004 · artefacto N3.A2

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: x = 10 y y = 8. Con x + y = 18 se obtiene y = 18 - x; sustituyendo en 10x + 5y = 140: 10x + 90 - 5x = 140, luego 5x = 50, x = 10 e y = 8. Comprobación: 10 + 8 = 18 y 100 + 40 = 140.. Detalle: La opción marcada como correcta (a) es correcta y es la única que la cumple. En la opción c, el sistema 5x + 10y = 140 se presenta con el par (10, 8), pero ese par no lo satisface: 5·10 + 10·8 = 130 ≠ 140. Su solución real es (8, 10). La explicación de la opción c atribuye el error solo a la asignación de precios, de modo que el estudiante recibe como válido un par que no resuelve el sistema propuesto. Además, la retroalimentación MISCONCEPTION_REMEDIATION contiene marcadores sin sustituir ({student_error}, {concept}, {rule}).
- Solución propia: x + y = 18 y 10x + 5y = 140. Despejando y = 18 - x, se obtiene 10x + 90 - 5x = 140, luego 5x = 50, x = 10 e y = 8. Comprobación: 10(10) + 5(8) = 140 y 10 + 8 = 18. Solución: (10, 8).. Detalle: La respuesta marcada como correcta (a) es correcta. En la opción b, el par (10, 8) no satisface x + y = 140 ni 10x + 5y = 18. En la opción c, el par (10, 8) tampoco satisface 5x + 10y = 140, porque 5(10) + 10(8) = 130 ≠ 140; la solución real de ese sistema sería (8, 10). Además, los pares de b y c son copias del par correcto, sin verificar contra su propio sistema, lo que enseña algo falso si el estudiante resuelve esas opciones. Los errores afectan a distractores, no a la clave.

**Nodo (tal como lo vio el juez):**

```text
Nodo N3: Plantear y resolver problemas de texto (nivel de Bloom declarado: Aplicar)

[N3.A1] Ejercicio de práctica
En una función escolar se vendieron 15 entradas entre adultos y estudiantes. Cada entrada de adulto costó 8 dólares y cada entrada de estudiante, 5 dólares. La recaudación total fue de 99 dólares. Define x como el número de entradas de adulto e y como el número de entradas de estudiante. ¿Qué sistema representa la situación y cuál es su solución?

Elige el sistema y el par ordenado (x, y) que corresponden al problema.
Pregunta: Elige el sistema y el par ordenado (x, y) que corresponden al problema.
  a) x + y = 15; 8x + 5y = 99; (x, y) = (8, 7) (marcada como correcta)
     Explicación: Correcto: la primera ecuación representa las 15 entradas y la segunda, la recaudación. Con 8 entradas de adulto y 7 de estudiante se cumplen ambas condiciones.
  b) x + y = 99; 8x + 5y = 15; (x, y) = (8, 7)
     Explicación: Se intercambiaron los totales: 15 corresponde a la cantidad de entradas y 99 a la recaudación en dólares.
     Error conceptual que diagnostica: TOTALS_CONTEXT_SWAP
  c) x + y = 15; 5x + 8y = 99; (x, y) = (7, 8)
     Explicación: Los precios se asociaron al tipo de entrada equivocado: x representa entradas de adulto, cuyo precio es 8 dólares.
     Error conceptual que diagnostica: VARIABLE_PRICE_MISMATCH
Pista 1: Primero expresa la cantidad total de entradas. Después relaciona cada tipo de entrada con su precio para representar la recaudación.
Retroalimentación (SOCRATIC_HINT): Para representar {concept}, revisa qué cantidad representa cada variable. ¿Qué condición del enunciado expresa {guiding_question}?

[N3.A2] Evaluación formativa
Un museo recibió a 18 visitantes adultos y jóvenes. La entrada de adulto cuesta 10 dólares y la de joven, 5 dólares. En total se recaudaron 140 dólares. Sea x el número de adultos e y el número de jóvenes.

¿Qué opción plantea un sistema adecuado y da la cantidad de visitantes de cada tipo?
Pregunta: ¿Qué opción plantea un sistema adecuado y da la cantidad de visitantes de cada tipo?
  a) x + y = 18; 10x + 5y = 140; (x, y) = (10, 8) (marcada como correcta)
     Explicación: Correcto: x + y representa los 18 visitantes y 10x + 5y representa los 140 dólares recaudados. El par (10, 8) satisface ambas ecuaciones.
  b) x + y = 140; 10x + 5y = 18; (x, y) = (10, 8)
     Explicación: Esta opción intercambia la cantidad de visitantes con la recaudación; las ecuaciones no representan las condiciones dadas.
     Error conceptual que diagnostica: COUNT_AND_REVENUE_CONFUSION
  c) x + y = 18; 5x + 10y = 140; (x, y) = (10, 8)
     Explicación: Los precios están asignados a la variable equivocada: x representa adultos, cuya entrada cuesta 10 dólares.
     Error conceptual que diagnostica: VARIABLE_PRICE_MISMATCH
Pista 1: Identifica qué ecuación expresa el número total de visitantes y cuál expresa el dinero recaudado.
Pista 2: Comprueba que el par propuesto cumpla las dos condiciones del enunciado.
Retroalimentación (MISCONCEPTION_REMEDIATION): Observa si {student_error} representa correctamente {concept}. ¿Qué indica {rule} sobre las cantidades del problema?
```

## R005 · artefacto N4.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: x - 3/4 = 5/6 implica x = 5/6 + 3/4 = 10/12 + 9/12 = 19/12. Comprobación: 19/12 - 3/4 = 19/12 - 9/12 = 10/12 = 5/6. La opción a) es correcta. Las opciones b) y c) dan x = 1/12, que corresponde a 5/6 - 3/4 (dirección de la operación invertida), no a una resta de numeradores y denominadores por separado.. Detalle: La respuesta marcada como correcta (x = 19/12) y su comprobación son exactas. La opción c) es correcta en su aritmética (1/12 + 3/4 = 5/6) y su diagnóstico OPERATION_DIRECTION_ERROR es coherente. El error está en la explicación de la opción b): afirma que 1/12 surge de restar numeradores y denominadores por separado, pero (5-3)/(6-4) = 1 y (1-3)/(12-4) = -1/4, ninguno de los cuales da 1/12. El valor 1/12 proviene de calcular 5/6 - 3/4, así que el diagnóstico FRACTION_OPERATION_ERROR describe un mecanismo falso.
- Solución propia: Despejando: x = 5/6 + 3/4 = 10/12 + 9/12 = 19/12 de litro. Comprobación: 19/12 - 3/4 = 19/12 - 9/12 = 10/12 = 5/6. La clave a) es correcta. El valor x = 1/12 de los distractores b) y c) corresponde a 5/6 - 3/4, es decir, a restar 3/4 en lugar de sumarlo.. Detalle: La respuesta marcada como correcta (a) es válida y su comprobación es correcta. Sin embargo, la explicación del distractor b) afirma que 1/12 - 3/4 se obtuvo restando numeradores y denominadores por separado. Ese procedimiento daría (1-3)/(12-4) = -1/4, no 1/12, así que la explicación enseña un origen falso del error. El error real es la dirección de la operación (5/6 - 3/4), que es lo que diagnostica c) como OPERATION_DIRECTION_ERROR. Además, b) y c) comparten el mismo valor x = 1/12 y el mismo error de origen, de modo que no son distractores independientes.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución y comprobación de soluciones (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejercicio de práctica
Un tanque tenía cierta cantidad de agua. Se retiraron 3/4 de litro y quedaron 5/6 de litro. Si x representa la cantidad inicial, la situación se expresa con x - 3/4 = 5/6. ¿Qué cantidad había al inicio y cómo se comprueba?

Elige la respuesta que resuelve la ecuación y comprueba la solución en la ecuación original.
Pregunta: Elige la respuesta que resuelve la ecuación y comprueba la solución en la ecuación original.
  a) x = 19/12; al comprobar: 19/12 - 3/4 = 19/12 - 9/12 = 10/12 = 5/6. (marcada como correcta)
     Explicación: Correcto: se suma 3/4 a ambos miembros y la sustitución satisface la ecuación original.
  b) x = 1/12; al comprobar: 1/12 - 3/4 = 5/6.
     Explicación: La resta de fracciones se hizo como si se restaran numeradores y denominadores por separado; además, la sustitución no da 5/6.
     Error conceptual que diagnostica: FRACTION_OPERATION_ERROR
  c) x = 1/12; al comprobar: 1/12 + 3/4 = 5/6.
     Explicación: Se sumaron las cantidades para comprobar, aunque la ecuación indica que a la cantidad inicial se le resta 3/4.
     Error conceptual que diagnostica: OPERATION_DIRECTION_ERROR
Pista 1: Para dejar sola la cantidad inicial, ¿qué operación deshace la resta de 3/4? Comprueba el valor sustituyéndolo en la ecuación original.

[N4.A2] Evaluación formativa
Dos envases iguales y un cargo de 1/3 de dólar cuestan en total 5/3 de dólar. Si x es el precio de cada envase, la situación se representa con 2x + 1/3 = 5/3.

¿Cuál opción presenta el precio de cada envase y una comprobación correcta en la ecuación original?
Pregunta: ¿Cuál opción presenta el precio de cada envase y una comprobación correcta en la ecuación original?
  a) x = 2/3 de dólar; 2(2/3) + 1/3 = 4/3 + 1/3 = 5/3. (marcada como correcta)
     Explicación: Correcto: se resta 1/3 a ambos miembros, se divide entre 2 y la sustitución confirma la igualdad.
  b) x = 5/6 de dólar; 2(5/6) + 1/3 = 5/3.
     Explicación: Se dividió el total entre 2 sin descontar primero el cargo de 1/3; la sustitución tampoco produce 5/3.
     Error conceptual que diagnostica: INCOMPLETE_ISOLATION
  c) x = 4/3 de dólar; 2(4/3) + 1/3 = 5/3.
     Explicación: Se restó 1/3 al total, pero no se dividió entre 2 para encontrar el precio de un solo envase.
     Error conceptual que diagnostica: INCOMPLETE_ISOLATION
  d) x = 2/3 de dólar; 2(2/3) - 1/3 = 5/3.
     Explicación: El valor de x es correcto, pero la comprobación cambia el signo del cargo y no sustituye la expresión original.
     Error conceptual que diagnostica: SUBSTITUTION_SIGN_ERROR
Pista 1: Aísla primero el término que contiene x, manteniendo la igualdad; después comprueba usando la expresión original, incluido el cargo.
```

## R006 · artefacto N4.A4

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: (4x + 3y) - (4x - y) = 18 - 6 da 4x + 3y - 4x + y = 12, es decir 4y = 12, y = 3. Con 4x - y = 6 se obtiene x = 9/4. Comprobación: 4(9/4) + 3(3) = 18.. Detalle: La opción correcta a) es válida: el error del estudiante es escribir -y en lugar de +y al restar -y, y la resta correcta es 4y = 12. Las opciones b) (8x + 2y = 24) y c) (18 - 6 = 12) están bien calculadas. Sin embargo, la Pista 2 afirma que el estudiante obtuvo «4y = 12», pero la línea que escribió el estudiante (4x + 3y - 4x - y = 12) se reduce a 2y = 12; la descripción del trabajo del estudiante es inexacta. No cambia la solución del ejercicio, pero sí misrepresenta el procedimiento que se pretende corregir.
- Solución propia: Restando la segunda ecuación a la primera: 4x + 3y - 4x + y = 18 - 6, es decir 4y = 12, y = 3; en 4x - y = 6, 4x = 9, x = 9/4; par (9/4, 3). El error del estudiante es el signo de la y al restar: -(-y) = +y, no -y.. Detalle: La opción a) es la correcta y su conclusión 4y = 12 es válida, pero su redacción 'Al restar -y debió obtener +4y' es confusa: restar -y produce +y, y el total 4y resulta de sumarlo con 3y. La pista 2 afirma que el estudiante obtuvo 4y = 12, lo cual no figura en su procedimiento (su línea con el signo erróneo conduce a 2y = 12). Son imprecisiones, no afectan a la respuesta marcada.
- Solución propia: Al restar: 4x+3y-4x+y=18-6, es decir 4y=12, y=3. Sustituyendo en 4x-y=6: 4x=9, x=9/4. Par (9/4, 3). El error del estudiante está en escribir -y en lugar de +y: su expresión da 2y=12, no 4y=12.. Detalle: La opción marcada como correcta a) es válida y las demás son incorrectas, por lo que el resultado de la pregunta es correcto. Sin embargo, la Pista 2 afirma que el resultado del estudiante es '4y = 12', pero según el enunciado el estudiante escribió 4x + 3y - 4x - y = 12, que da 2y = 12. El 4y = 12 es la resolución correcta, no la del estudiante. Esto es una inconsistencia verificable en el texto.

**openrouter** lo marca con error en 2 muestra(s):
- Solución propia: Resta correcta: (4x + 3y) - (4x - y) = 4x + 3y - 4x + y = 4y = 12 → y = 3 (y con 4x + 9 = 18, x = 9/4). La clave (a) identifica correctamente el error de signo del estudiante.. Detalle: Errores menores de redacción que no cambian la clave: (1) la opción a dice 'debió obtener +4y' mientras su propia justificación dice '-(-y) = +y' (restar -y produce +y, y 3y + y = 4y); (2) la pista 2 afirma que el estudiante obtuvo '4y = 12', pero el trabajo mostrado (4x + 3y - 4x - y = 12) se reduce a 2y = 12 (y = 6, x = 0, que no cumple 4x - y = 6); si se siguiera la pista con 4y = 12, esa ecuación sí se satisface con x = 9/4, lo contrario del propósito de la pista.
- Solución propia: Resta correcta: (4x + 3y) - (4x - y) = 4x + 3y - 4x + y = 4y = 12, de donde y = 3. La opción a es la única correcta; b) suma correctamente mostrada (8x + 2y = 24) y c) 18 - 6 = 12 también son exactas.. Detalle: La clave y las explicaciones de las opciones son correctas, pero la Pista 2 afirma: 'el resultado que obtuvo el estudiante, 4y = 12'. La línea del estudiante, 4x + 3y - 4x - y = 12, se simplifica a 2y = 12 (y = 6); 4y = 12 es el resultado correcto que la propia opción a atribuye a la resta bien hecha. La pista contradice la opción a y, seguida tal cual, llevaría a verificar el resultado correcto en lugar del erróneo. Es un error de redacción que no cambia la respuesta marcada.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución por eliminación (nivel de Bloom declarado: Aplicar)

[N4.A1] Explicación teórica
Cuando dos ecuaciones lineales forman un sistema, podemos combinarlas para que una de las incógnitas desaparezca. A esa estrategia la llamamos método de eliminación.

El método de eliminación consiste en sumar o restar las ecuaciones del sistema, multiplicando antes una o ambas por un número si es necesario, para obtener una ecuación con una sola incógnita. Se resuelve esa ecuación y luego se sustituye el valor hallado en cualquiera de las ecuaciones originales para encontrar la otra incógnita.

Antes de operar, alinea los términos: las x con las x, las y con las y, y los números con los números. Si los coeficientes de una incógnita son opuestos, como 2y y -2y, conviene sumar las ecuaciones porque esa incógnita se anula. Si son iguales, como 4x y 4x, conviene restar una ecuación de la otra, pero entonces hay que cambiar el signo de todos los términos de la ecuación que se resta.

Una cadena de ocho recuadros muestra el procedimiento: partir del sistema, alinear los términos, elegir la incógnita, igualar coeficientes con signos opuestos, sumar o restar, resolver la ecuación resultante, sustituir el valor y verificar el par ordenado en las dos ecuaciones originales.

Al multiplicar una ecuación por un número, hazlo con todos sus términos, incluido el del lado derecho. Por ejemplo, en el sistema 3x + 2y = 16 y x - y = 2, si multiplicamos la segunda ecuación por 2 obtenemos 2x - 2y = 4. Al sumar con la primera, los términos en y se anulan y queda 5x = 20, de donde x = 4.

Eliminar es combinar las ecuaciones para quedarnos con una sola incógnita. La clave está en alinear los términos, multiplicar ecuaciones completas cuando sea necesario y controlar el signo de cada término al sumar o restar.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (cadena):
    [inicio] Sistema de dos ecuaciones
    [paso] Alinear los términos en columnas
    [paso] Elegir la incógnita que se quiere eliminar
    [paso] Igualar coeficientes con signos opuestos
    [paso] Sumar o restar las ecuaciones
    [paso] Resolver la ecuación de una incógnita
    [paso] Sustituir el valor en una ecuación original
    [fin] Verificar el par ordenado en ambas ecuaciones
    «Sistema de dos ecuaciones» → «Alinear los términos en columnas»
    «Alinear los términos en columnas» → «Elegir la incógnita que se quiere eliminar»
    «Elegir la incógnita que se quiere eliminar» → «Igualar coeficientes con signos opuestos»
    «Igualar coeficientes con signos opuestos» → «Sumar o restar las ecuaciones»
    «Sumar o restar las ecuaciones» → «Resolver la ecuación de una incógnita»
    «Resolver la ecuación de una incógnita» → «Sustituir el valor en una ecuación original»
    «Sustituir el valor en una ecuación original» → «Verificar el par ordenado en ambas ecuaciones»
Pista 1: Antes de sumar o restar, revisa que las x estén bajo las x y las y bajo las y.
Pista 2: Si los coeficientes de una incógnita tienen el mismo signo, restar ecuaciones obliga a cambiar el signo de todos los términos de la ecuación que se resta.
Retroalimentación (SOCRATIC_HINT): Antes de operar, recuerda que {rule}. {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisa la multiplicación de la ecuación: {concept}.

[N4.A2] Ejemplo resuelto
Resuelve por eliminación el sistema formado por 3x + 2y = 16 y x - y = 2. En la gráfica se ven las dos rectas y el punto donde se cruzan; al final comprobaremos allí el par ordenado obtenido.

La recta 3x + 2y = 16 baja y corta el eje y en 8; la recta x - y = 2 sube y corta el eje y en -2. Se cruzan exactamente en (4, 2), que es la solución del sistema.

Alinear y observar coeficientes: Escribimos las ecuaciones una bajo otra y notamos que los coeficientes de y son 2 y -1, distintos en valor absoluto.
3x + 2y = 16 ; x - y = 2
Igualar coeficientes de y: Multiplicamos toda la segunda ecuación por 2 para que el coeficiente de y sea -2, opuesto al 2 de la primera.
2x - 2y = 4
Sumar las ecuaciones: Sumamos miembro a miembro; como 2y y -2y son opuestos, se anulan y queda una ecuación solo con x.
5x = 20
Resolver para x: Dividimos ambos miembros entre 5.
x = 4
Sustituir para hallar y: Usamos la segunda ecuación original, que tiene coeficientes sencillos, y despejamos y.
4 - y = 2, entonces y = 2
Verificar en ambas ecuaciones: Comprobamos el par ordenado en las dos ecuaciones y en la gráfica, donde las rectas se cruzan justo en ese punto.
3(4) + 2(2) = 16 ; 4 - 2 = 2
Resultado: (x, y) = (4, 2)

Un error frecuente es multiplicar solo el término x de x - y = 2 y dejar la y sin cambiar: se obtiene 2x - y = 4, se pierde la alineación y la suma no elimina ninguna incógnita. Otro error es restar las ecuaciones sin cambiar el signo de todos los términos de la segunda, con lo que la incógnita tampoco desaparece.

Eliminamos y porque sus coeficientes podían volverse opuestos multiplicando una sola ecuación. Después de hallar x = 4, sustituimos en la ecuación más simple y verificamos el par (4, 2) en ambas ecuaciones.
Figura 1 del artefacto, tal como se dibuja:
  Gráfico cartesiano: eje x «x» de -10 a 10; eje y «y» de -10 a 10
    Rectas: 3x + 2y = 16: y = -1,5x + 8; x - y = 2: y = 1x + -2
Pista 1: Fíjate en los coeficientes de y: uno es 2 y el otro es -1.
Pista 2: Si multiplicas la segunda ecuación por 2, revisa que también cambien el lado derecho.
Retroalimentación (SOCRATIC_HINT): Si tu resultado no elimina ninguna incógnita, revisa {student_error}. Recuerda que {rule}.
Retroalimentación (CORRECT_REINFORCEMENT): Buen trabajo: verificaste el par ordenado en las dos ecuaciones y comprobaste que {concept}.

[N4.A3] Ejercicio de práctica
Resuelve por eliminación el sistema formado por 3x + 4y = 10 y 2x - 3y = 1. Observa que ningún coeficiente es opuesto, así que tendrás que multiplicar las dos ecuaciones para igualar los coeficientes de una misma incógnita.

¿Cuál es el par ordenado que satisface el sistema?
Pregunta: ¿Cuál es el par ordenado que satisface el sistema?
  a) (2, 1) (marcada como correcta)
     Explicación: Correcto: 3(2) + 4(1) = 10 y 2(2) - 3(1) = 1, así que cumple las dos ecuaciones.
  b) (2, -1)
     Explicación: Al sustituir queda 3(2) + 4(-1) = 2, que no es 10: se cambió el signo de y al despejar.
     Error conceptual que diagnostica: SIGN_ERROR_WHEN_SUBSTITUTING
  c) (1, 2)
     Explicación: Se intercambiaron los valores de x e y; al comprobar, 3(1) + 4(2) = 11, no 10.
     Error conceptual que diagnostica: ORDERED_PAIR_ORDER_CONFUSION
  d) (-2, 1)
     Explicación: Se cambió el signo de x: 3(-2) + 4(1) = -2, que no satisface la primera ecuación.
     Error conceptual que diagnostica: SIGN_ERROR_WHEN_SUBSTITUTING
Pista 1: Busca un múltiplo común de los coeficientes de una misma incógnita y multiplica cada ecuación completa por el factor que corresponda.
Pista 2: Después de eliminar una incógnita, sustituye el valor obtenido en la ecuación más sencilla y comprueba el par en la otra.
Retroalimentación (SOCRATIC_HINT): Para eliminar una incógnita con coeficientes distintos, recuerda que {rule}. {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Ese par ordenado no cumple ambas ecuaciones porque {student_error}. Vuelve a comprobarlo sustituyendo en las dos.

[N4.A4] Evaluación formativa
Un estudiante resuelve el sistema 4x + 3y = 18 y 4x - y = 6. Como los coeficientes de x son iguales, decide restar las ecuaciones y escribe: (4x + 3y) - (4x - y) = 18 - 6, de donde obtiene 4x + 3y - 4x - y = 12.

¿Cuál es el error en el procedimiento del estudiante?
Pregunta: ¿Cuál es el error en el procedimiento del estudiante?
  a) Al restar -y debió obtener +4y, porque -(-y) = +y; la resta correcta es 4y = 12. (marcada como correcta)
     Explicación: Correcto: al restar una expresión entre paréntesis cambia el signo de cada uno de sus términos, incluido el -y.
  b) Debió sumar las ecuaciones, porque los coeficientes de x son iguales.
     Explicación: Sumar ecuaciones con coeficientes iguales no elimina la incógnita: se obtiene 8x + 2y = 24, que conserva las dos incógnitas.
     Error conceptual que diagnostica: WRONG_OPERATION_EQUAL_COEFFICIENTS
  c) Se equivocó al calcular 18 - 6, porque el resultado es 24.
     Explicación: 18 - 6 sí es 12; el error no está en esa resta sino en el signo del término en y.
     Error conceptual que diagnostica: ARITHMETIC_ERROR
  d) El error es que debía eliminar y en lugar de x.
     Explicación: Eliminar x es una elección válida; el problema es cómo se restó la segunda ecuación, no la incógnita elegida.
     Error conceptual que diagnostica: WRONG_VARIABLE_CHOICE
Pista 1: Repasa la regla de los signos al restar una expresión entre paréntesis.
Pista 2: Comprueba si el resultado que obtuvo el estudiante, 4y = 12, satisface el sistema original.
Retroalimentación (MISCONCEPTION_REMEDIATION): El error consiste en {student_error}. Recuerda que {rule} y aplica esa idea a {concept}.
Retroalimentación (SOCRATIC_HINT): Antes de elegir sumar o restar, pregúntate: {guiding_question}
```

## R007 · artefacto N1.A2

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Verifiqué las definiciones de reservorio y flujo biogeoquímico, los cuatro reservorios primarios, el papel autótrofo de la fotosíntesis con CO2 atmosférico, los carbonatos de corales y moluscos, la litosfera como mayor reservorio de carbono y el carbono fósil en carbón y petróleo. Estos datos son correctos. Sin embargo, la vuelta del carbono desde la biosfera a la atmósfera ocurre sobre todo por respiración celular y descomposición, y el texto y el diagrama no las mencionan.. Detalle: —
- Solución propia: Los cuatro reservorios primarios son atmósfera, hidrosfera, litosfera y biosfera. Los autótrofos fijan CO2 atmosférico por fotosíntesis y no lo toman del suelo. La litosfera es el reservorio más grande y de intercambio más lento (calizas, carbón, petróleo). El carbono regresa a la atmósfera por respiración celular y descomposición de los organismos, además de por combustión y procesos geológicos. Las respiración y la descomposición son el retorno biológico directo y principal, mucho mayor que la combustión de combustibles fósiles.. Detalle: Los datos sobre reservorios, fotosíntesis, carbonatos y tiempos de intercambio son correctos. El error está en la vía de retorno: el texto dice que el carbono vuelve a la atmósfera 'a través de procesos geológicos o combustión', y la figura no incluye ninguna flecha desde la biosfera hacia la atmósfera. Se omiten la respiración celular y la descomposición, que son el retorno biológico principal. Esto sugiere un modelo falso del ciclo y entra en conflicto con el N2, que trata el acoplamiento entre fotosíntesis y respiración.
- Solución propia: Los reservorios primarios son atmósfera, hidrosfera, litosfera y biósfera. Los autótrofos fijan CO2 del aire por fotosíntesis y no lo toman del suelo. La litosfera es el mayor reservorio y el de intercambio más lento. El ciclo completo incluye fotosíntesis (atmósfera a biósfera), respiración celular y descomposición (biósfera a atmósfera), fosilización (biósfera a litosfera) y combustión o meteorización de carbonatos (litosfera a atmósfera).. Detalle: —

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Reservorios y flujos del carbono y del oxígeno (nivel de Bloom declarado: Comprender)

[N1.A1] Analogía contextual
Imagina una ciudad aislada donde está prohibido fabricar vidrio nuevo y tirar basura fuera de sus murallas. Todas las botellas de jugo se distribuyen en envases de vidrio retornable. Cuando una persona termina su bebida, deposita la botella en un contenedor vecinal; los camiones la llevan a una planta de lavado o fundición, y la envasadora vuelve a llenarla con jugo fresco. En esta ciudad, la cantidad total de vidrio nunca cambia: solo pasa de estar en la fábrica, a estar en las mesas familiares, a estar en los centros de acopio y de vuelta a la fábrica.

Ciclo cerrado que conecta tres etapas: envasado y distribución, uso doméstico del envase y recolección para reingreso a la fábrica, mostrando que el vidrio no sale del sistema ni desaparece.

De forma análoga a las botellas de esa ciudad, los átomos de carbono y oxígeno en la Tierra forman parte de un sistema cerrado respecto a la materia. El planeta no recibe cargamentos de carbono del espacio exterior ni los expulsa fuera de la atmósfera. Cada átomo de carbono que forma tus músculos o la madera de un pupitre ha circulado durante millones de años entre organismos vivos, la atmósfera, los océanos y las rocas, transformándose químicamente pero conservándose intacto en cantidad.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (ciclo):
    [paso] Envasado y distribución
    [paso] Uso doméstico del envase
    [paso] Recolección y triturado
    «Envasado y distribución» → «Uso doméstico del envase» (Distribución)
    «Uso doméstico del envase» → «Recolección y triturado» (Desecho clasificado)
    «Recolección y triturado» → «Envasado y distribución» (Reingreso a fundición)
Pista 1: Observa que en un sistema cerrado ningún elemento desaparece: los mismos átomos cambian de lugar y combinación química.
Retroalimentación (SOCRATIC_HINT): Recuerda que en un ciclo cerrado de materia {concept}. Pregúntate: {guiding_question}.

[N1.A2] Explicación teórica
Los elementos químicos esenciales para la vida no permanecen fijos en un solo lugar. El carbono y el oxígeno viajan constantemente entre distintos depósitos terrestres impulsados por procesos biológicos, geológicos y químicos.

Un reservorio biogeoquímico es un compartimento natural del planeta donde se almacena una cantidad significativa de un elemento químico por un periodo determinado. Los cuatro reservorios primarios son la atmósfera, la hidrosfera, la litosfera y la biósfera. Un flujo biogeoquímico es la velocidad o proceso físico-químico mediante el cual el elemento se transfiere de un reservorio a otro.

En el caso del carbono y del oxígeno, los cuatro reservorios interactúan continuamente:

1. Atmósfera: Contiene dióxido de carbono y oxígeno gaseoso libre. Es un reservorio de intercambio rápido.

2. Biósfera: Formada por la masa de todos los seres vivos. Es crucial comprender que los organismos autótrofos, como árboles y algas, construyen casi toda su biomasa fijando dióxido de carbono gaseoso del aire mediante fotosíntesis, y no absorbiendo el carbono del suelo a través de sus raíces.

3. Hidrosfera: Los océanos y lagos disuelven grandes volúmenes de dióxido de carbono y oxígeno, almacenando carbonatos que emplean corales y moluscos para sus conchas.

4. Litosfera: Es el reservorio más grande y de intercambio más lento. Guarda carbono en forma de rocas calizas sedimentarias, carbón mineral y petróleo acumulados durante eras geológicas.

Muestra la transferencia del carbono desde la atmósfera hacia la biósfera por fotosíntesis, luego a la litosfera mediante restos orgánicos fósiles, y el retorno a la atmósfera a través de procesos geológicos o combustión.

En conclusión, el carbono y el oxígeno circulan entre reservorios rápidos como la atmósfera y la biósfera, y reservorios lentos como la litosfera. Este reciclaje continuo mantiene constante la disponibilidad de los elementos indispensables para la vida.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (ciclo):
    [paso] Atmósfera (CO2 y O2)
    [paso] Biósfera (seres vivos)
    [paso] Litosfera y sedimentos
    «Atmósfera (CO2 y O2)» → «Biósfera (seres vivos)» (Fotosíntesis)
    «Biósfera (seres vivos)» → «Litosfera y sedimentos» (Fosilización y restos)
    «Litosfera y sedimentos» → «Atmósfera (CO2 y O2)» (Emisiones y combustión)
Pista 1: Recuerda que las plantas obtienen el carbono del gas atmosférico y no del suelo.
Pista 2: Distingue entre los reservorios donde el carbono se mueve en días y aquellos donde queda atrapado por millones de años.
Retroalimentación (SOCRATIC_HINT): Para comprender los reservorios, considera que {rule}. Reflexiona: {guiding_question}.
```

## R008 · artefacto N1.A3

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: x + 6 = 14 tiene una única solución: x = 8, porque 8 + 6 = 14. La opción marcada como correcta afirma que x 'puede tomar distintos valores'.. Detalle: La opción a) está marcada como correcta, pero su frase 'x es una cantidad desconocida que puede tomar distintos valores' es falsa dentro de la ecuación: solo x = 8 la satisface. La Pista 2 ('Revisa si la letra x puede cambiar de valor o si está obligada a uno solo') refuerza esa idea errónea. Los distractores b), c) y d) son incorrectos y sus explicaciones son coherentes.
- Solución propia: x = 8, porque 8 + 6 = 14. Dentro de x + 6 = 14, la única solución es 8. La opción b) da 20, la opción c) x = 14 da 20 al sumar 6 y la opción d) 6x no es equivalente a x + 6.. Detalle: La opción marcada como correcta afirma que x 'puede tomar distintos valores'. En la ecuación x + 6 = 14 la incógnita solo puede valer 8, así que la afirmación es inexacta. La opción sí identifica bien la equivalencia entre los dos lados y la idea de incógnita. Los distractores b), c) y d) son plausibles, distintos entre sí y corresponden a errores reales.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Variable, igualdad y lenguaje algebraico (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
En matemática no todas las cantidades se conocen de antemano. Para trabajar con las que faltan o que cambian usamos letras, y para afirmar que dos cantidades valen lo mismo usamos el signo igual. Estas dos ideas sostienen todo el lenguaje algebraico que usarás de aquí en adelante.

Una variable es una letra que representa una cantidad que puede cambiar o que todavía no conocemos. En la expresión 3 + x, la letra x es una variable: puede valer 4, puede valer 10, puede valer cualquier número. El signo igual (=) no es una orden de calcular: es una afirmación de equivalencia, porque indica que lo que está a la izquierda y lo que está a la derecha valen exactamente lo mismo.

Lee 3 + x = 10 como 'tres más cierto número es igual a diez'. El signo igual afirma que los dos lados tienen el mismo valor, aunque uno de ellos todavía no esté calculado. Lo mismo ocurre en 3 + 4 = 7: el igual no pide hacer la suma, la afirma. Fíjate además en que 3 + x no se puede escribir como 3x: sumar 3 no es multiplicar por 3, y pegar el número a la letra cambia por completo el significado de la expresión.

Una variable representa una cantidad que cambia o que se desconoce; el signo igual afirma que dos expresiones valen lo mismo. Leer así la variable y la igualdad es lo que te permitirá traducir enunciados cotidianos sin confundir sumas con multiplicaciones.
Pista 1: Piensa en el signo igual como una balanza en equilibrio: los dos lados deben pesar igual, aunque uno todavía no esté calculado.
Retroalimentación (SOCRATIC_HINT): Para entender {concept}, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.

[N1.A2] Analogía contextual
Imagina una balanza de dos platos en el puesto de un mercado. Sobre el plato izquierdo el vendedor coloca una pesa de 3 kilogramos y una bolsa sellada de masa desconocida; sobre el plato derecho coloca una pesa de 10 kilogramos. La balanza queda perfectamente nivelada, sin inclinarse hacia ningún lado. La bolsa sellada es una cantidad que aún no conocemos, y la nivelación es una afirmación de que los dos platos pesan lo mismo.

Esa balanza nivelada se escribe en álgebra como 3 + b = 10, donde la letra b representa la masa desconocida de la bolsa. El signo igual hace el papel de la nivelación: no ordena calcular nada, sino que afirma que el plato izquierdo y el derecho valen lo mismo, igual que la aguja en el centro. La letra b no es un valor fijo ni un adorno: es la incógnita que queremos descubrir, y podría ser un valor u otro según cómo esté llena la bolsa. Si además el vendedor juntara la pesa y la bolsa como si fueran un solo número, escribiría 3b, y eso significaría tres bolsas en lugar de una pesa y una bolsa: la balanza dejaría de describir la escena.
Pista 1: Fíjate en la aguja de la balanza: si está al centro, ¿qué le está diciendo al vendedor sobre los dos platos?
Retroalimentación (SOCRATIC_HINT): Volvamos a la balanza: {concept}. ¿Qué te sugiere eso para responder {guiding_question}?

[N1.A3] Evaluación formativa
Camila escribió en su cuaderno la expresión x + 6 = 14 y quiere explicarle a su compañero qué significa cada símbolo antes de resolverla.

¿Cuál afirmación describe correctamente lo que significa la expresión x + 6 = 14?
Pregunta: ¿Cuál afirmación describe correctamente lo que significa la expresión x + 6 = 14?
  a) Que la cantidad x + 6 y el número 14 valen lo mismo, y que x es una cantidad desconocida que puede tomar distintos valores. (marcada como correcta)
     Explicación: Correcto: el signo igual afirma equivalencia entre los dos lados, y la letra x representa una incógnita, no un valor fijo ni una orden de calcular.
  b) Que hay que sumar 6 y 14 para obtener el valor de x.
     Explicación: Aquí el signo igual se interpreta como una orden de calcular y se combinan los dos números visibles; eso no describe la equivalencia entre los dos lados.
     Error conceptual que diagnostica: EQUALS_AS_OPERATOR
  c) Que x tiene que valer 14, porque es el número que aparece a la derecha del signo igual.
     Explicación: Se supone que la variable queda fijada por un número del enunciado en lugar de ser una incógnita por determinar que debe cumplir la igualdad.
     Error conceptual que diagnostica: VARIABLE_SINGLE_VALUE
  d) Que x + 6 se puede escribir como 6x, porque el número y la letra van juntos.
     Explicación: Se confunde una suma con una multiplicación: juntar 6 y x cambia el significado, ya que sumar 6 no es multiplicar por 6.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
Pista 1: Piensa en la balanza nivelada: ¿qué tiene que ocurrir con los dos lados para que el signo igual sea verdadero?
Pista 2: Revisa si la letra x puede cambiar de valor o si está obligada a uno solo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: interpretaste {concept} como una relación de equivalencia. {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas por buen camino al analizar {concept}. {guiding_question}
```

## R009 · artefacto N2.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: Las bacterias del yogur son procariotas: no tienen núcleo con membrana ni orgánulos membranosos, y su ADN está disperso en el citoplasma. Las células de la epidermis de cebolla son eucariotas: tienen núcleo delimitado por membrana y orgánulos membranosos como mitocondrias y vacuola. El criterio principal es la presencia de núcleo con membrana. El tamaño acompaña, pero no decide.. Detalle: La clasificación final (A = procariota, B = eucariota) y su criterio son correctos. Sin embargo, el texto afirma que en la muestra A 'solo se distinguen ribosomas y la membrana plasmática' y que en la muestra B se observan mitocondrias al microscopio. Con microscopio óptico escolar no son visibles ni los ribosomas ni las mitocondrias, por lo que el material presenta como observables datos que no lo son. Esto no cambia el resultado, pero enseña una observación imprecisa. Además, las retroalimentaciones de la pista y del refuerzo contienen marcadores sin resolver ({rule}, {guiding_question}, {concept}), que llegarían al estudiante como texto literal. Los rangos de tamaño (pocos µm frente a decenas de µm) son aceptables.
- Solución propia: Muestra A (bacteria del yogur): procariota, porque su ADN está disperso en el citoplasma y no tiene núcleo ni orgánulos membranosos. Muestra B (epidermis de cebolla): eucariota, porque tiene núcleo delimitado por membrana y orgánulos membranosos. Tamaños orientativos: bacterias de pocos µm y células de cebolla de decenas o cientos de µm.. Detalle: La clasificación final de ambas muestras es correcta y coincide con la del artefacto. Sin embargo, el texto afirma que en el microscopio de laboratorio se observan mitocondrias y ribosomas en las muestras, y que el ADN aparece disperso. Estas estructuras están por debajo de la resolución del microscopio óptico escolar, por lo que el ejemplo enseña una observabilidad que no se da en esas condiciones. El error no cambia la clasificación, pero es un dato científico impreciso. Además, la retroalimentación contiene marcadores sin rellenar ({rule}, {guiding_question}, {concept}), que no son un resultado verificable pero sí un defecto de corrección.

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Complejidad celular: procariotas y eucariotas (nivel de Bloom declarado: Comprender)

[N2.A1] Ejemplo resuelto
En el laboratorio se observan dos muestras al microscopio. La muestra A es un cultivo de bacterias del yogur; la muestra B, células de la epidermis de una cebolla. Se quiere comparar ambas células y clasificarlas según su grado de complejidad. ¿Qué rasgos se revisan y cómo se llega a la clasificación?

El diagrama comienza observando la célula y formula una pregunta de decisión: si el material genético está dentro de un núcleo con membrana. Si la respuesta es no, se clasifica como procariota, con ADN libre en el citoplasma y sin orgánulos membranosos. Si la respuesta es sí, se clasifica como eucariota, con núcleo y orgánulos membranosos. Ambas ramas terminan en la clasificación según complejidad.

Localizar el material genético: Se busca si el ADN está rodeado por una envoltura nuclear. En la muestra A el ADN aparece disperso en el citoplasma; en la muestra B se distingue un núcleo delimitado. Este criterio separa los dos grados de complejidad.
A: ADN libre en el citoplasma; B: ADN dentro de un núcleo
Comparar los orgánulos: En la muestra B se observan estructuras membranosas como mitocondrias y una gran vacuola; en la muestra A solo se distinguen ribosomas y la membrana plasmática, sin orgánulos rodeados por membrana.
A: sin orgánulos membranosos; B: con orgánulos membranosos
Comparar el tamaño aproximado: Las bacterias de la muestra A suelen medir pocos micrómetros, mientras que las células de cebolla de la muestra B son bastante mayores. El tamaño acompaña, pero no decide por sí solo, la clasificación.
A: unos pocos µm; B: decenas de µm
Clasificar y justificar: Con los rasgos anteriores se asigna cada muestra a un grupo y se explica con qué criterio se hizo, no solo con el nombre del grupo.
A = procariota; B = eucariota
Resultado: La muestra A es una célula procariota, porque no tiene núcleo con membrana ni orgánulos membranosos; la muestra B es una célula eucariota, porque posee núcleo y orgánulos membranosos. La presencia del núcleo con membrana es el criterio que marca el grado de complejidad.

Un error frecuente es pensar que la célula eucariota contiene únicamente el núcleo y nada más. Esa idea deja fuera a las mitocondrias, los cloroplastos, la vacuola y el resto de orgánulos membranosos, que son justamente lo que hace más compleja a la célula eucariota. El núcleo es un rasgo distintivo, pero no el único componente interno. El error opuesto también aparece: creer que la célula procariota, al no tener núcleo, carece de material genético; en realidad lo tiene, solo que disperso en el citoplasma.

Clasificar por complejidad consiste en revisar dos rasgos: si hay núcleo con membrana y si hay orgánulos membranosos. La célula procariota no presenta ninguno de los dos; la eucariota presenta ambos y por eso se considera más compleja.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (bifurcación):
    [inicio] Observar la célula
    [decisión] ¿El material genético está dentro de un núcleo con membrana?
    [paso] Procariota: sin núcleo; ADN en el citoplasma y sin orgánulos membranosos
    [paso] Eucariota: con núcleo y con orgánulos membranosos
    [fin] Clasificación según complejidad
    «Observar la célula» → «¿El material genético está dentro de un núcleo con membrana?»
    «¿El material genético está dentro de un núcleo con membrana?» → «Procariota: sin núcleo; ADN en el citoplasma y sin orgánulos membranosos» (No)
    «¿El material genético está dentro de un núcleo con membrana?» → «Eucariota: con núcleo y con orgánulos membranosos» (Sí)
    «Procariota: sin núcleo; ADN en el citoplasma y sin orgánulos membranosos» → «Clasificación según complejidad»
    «Eucariota: con núcleo y con orgánulos membranosos» → «Clasificación según complejidad»
Pista 1: Antes de clasificar, pregúntate dónde está el material genético de la célula observada.
Pista 2: Si no ves núcleo, revisa igualmente si hay orgánulos rodeados por membrana: ese dato también cuenta.
Retroalimentación (SOCRATIC_HINT): Fíjate en el material genético: {rule}. Ahora pregúntate: {guiding_question}
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: estás usando {concept} para comparar las dos células y justificar la clasificación.

[N2.A2] Ejercicio de práctica
Un estudiante observa al microscopio una célula que tiene membrana plasmática, ribosomas y material genético disperso en el citoplasma, pero no presenta núcleo ni orgánulos rodeados por membrana. ¿Cómo debe clasificarla según su grado de complejidad y con qué justificación?

¿Cuál es la clasificación correcta de esa célula y su justificación?
Pregunta: ¿Cuál es la clasificación correcta de esa célula y su justificación?
  a) Procariota, porque su material genético no está encerrado en un núcleo con membrana y no tiene orgánulos membranosos. (marcada como correcta)
     Explicación: Correcto: la ausencia de núcleo con membrana y de orgánulos membranosos define a la célula procariota, la de menor complejidad.
  b) Eucariota, porque tiene membrana plasmática y ribosomas.
     Explicación: Confunde rasgos comunes a todas las células con rasgos propios de la eucariota: la membrana plasmática y los ribosomas también están en las procariotas.
     Error conceptual que diagnostica: COMMON_STRUCTURES_AS_EUKARYOTE_MARKER
  c) Eucariota, porque toda célula que posee material genético es eucariota.
     Explicación: Asocia el material genético solo con las eucariotas; en realidad todas las células tienen material genético, y en las procariotas está disperso en el citoplasma.
     Error conceptual que diagnostica: DNA_ONLY_IN_EUKARYOTES
  d) No se puede clasificar sin conocer primero su tamaño exacto en micrómetros.
     Explicación: Sitúa el tamaño como criterio decisivo cuando el rasgo que define el grado de complejidad es la organización interna, en especial la presencia de núcleo con membrana.
     Error conceptual que diagnostica: SIZE_DETERMINES_COMPLEXITY
Pista 1: Revisa primero si hay una envoltura que separe el material genético del resto del citoplasma.
Pista 2: Compara los rasgos observados con los dos grupos vistos en el ejemplo resuelto, no con el tamaño de la célula.
Retroalimentación (MISCONCEPTION_REMEDIATION): Aquí aparece un error: {student_error}. Recuerda que {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Sigue observando con cuidado: vas por buen camino al revisar {concept} antes de decidir el grupo.
```

## R010 · artefacto N4.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Los gases de efecto invernadero (CO2, CH4 y también los CFC) absorben la radiación infrarroja emitida por la superficie terrestre y la reemiten, reteniendo calor en la troposfera. La capa de ozono se ubica en la estratosfera y absorbe radiación ultravioleta. Los CFC destruyen el ozono estratosférico y, además, son gases de efecto invernadero de alto potencial de calentamiento: contribuyen al calentamiento global, aunque su aporte es menor que el del CO2. El retroceso glaciar y de los casquetes polares se atribuye principalmente al calentamiento antropogénico por gases de efecto invernadero, pero no exclusivamente, pues intervienen otros factores como el carbono negro, la variabilidad natural y procesos locales. La destrucción del ozono tiene efectos climáticos indirectos (por ejemplo, cambios en la circulación atmosférica del hemisferio sur), por lo que no es correcto afirmar que no tiene relación con el clima.. Detalle: Los mecanismos básicos son correctos: IR frente a UV, troposfera frente a estratosfera y el rol del ozono como filtro. Hay dos errores que enseñan algo falso. (1) El texto afirma que los CFC circulan «sin calentar significativamente el planeta» y que el agujero de ozono «no es la causa del cambio climático»; los CFC son gases de efecto invernadero potentes y contribuyen al calentamiento, aunque en menor medida que el CO2. El propio diagrama de ramas, que termina en radiación UV sin vía térmica, reproduce este error. (2) La frase «se debe exclusivamente al incremento continuo del calor atrapado» sobreafirma la causalidad: la atribución científica es principal, no exclusiva. No se encontró ningún cálculo ni dato numérico en el artefacto.
- Solución propia: Los CFC son gases de efecto invernadero con un potencial de calentamiento muy alto por molécula, muy superior al del CO2, y su presencia en la atmósfera aporta forzamiento radiativo positivo. Por tanto, participan en el calentamiento global, aunque su efecto principal sobre el ozono es distinto. El adelgazamiento del ozono, considerado solo como pérdida de ozono, tiene un efecto neto pequeño sobre la temperatura media, pero los CFC sí calientan el planeta.. Detalle: El texto afirma que la rama de los CFC destruye el ozono 'sin calentar significativamente el planeta' y que el agujero de ozono 'no es la causa del cambio climático'. Esto enseña algo falso, porque los CFC son gases de efecto invernadero que contribuyen de forma significativa al calentamiento. Además, la afirmación de que el retroceso glaciar se debe 'exclusivamente' al calor atrapado por gases de efecto invernadero es una sobregeneralización: el calentamiento antropogénico es la causa principal, pero no la única posible. El error afecta directamente al concepto que el nodo pretende aclarar.
- Solución propia: El CO2 y el CH4 absorben y reemiten radiación infrarroja y son la causa principal del calentamiento y del retroceso glaciar. El ozono estratosférico absorbe radiación UV. El retroceso glaciar se explica principalmente por los GEI, pero no 'exclusivamente' por ellos: otros factores (aerosoles, cambios locales del uso del suelo, variabilidad natural) intervienen con un papel secundario o modulador. Además, los CFC son gases de efecto invernadero muy potentes, de modo que su emisión sí contribuye al calentamiento aunque su efecto sobre la capa de ozono sea distinto.. Detalle: El texto afirma que el retroceso glaciar 'se debe exclusivamente' al calor retenido por los GEI, una generalización absoluta que no es correcta. Además, la rama de los CFC se presenta como 'sin calentar significativamente el planeta', omitiendo que los CFC son por sí mismos gases de efecto invernadero potentes. Esto puede llevar al estudiante a creer que las sustancias que destruyen el ozono no tienen ningún papel en el calentamiento. La idea de que el agujero de ozono no es la causa del cambio climático sí es correcta.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Refuerzo conceptual: Distinción entre efecto invernadero y agujero de ozono (nivel de Bloom declarado: Comprender)

[N4.A1] Explicación teórica
Es muy común confundir dos problemas ambientales globales distintos: el calentamiento global por efecto invernadero y el adelgazamiento de la capa de ozono. Aunque ambos ocurren en la atmósfera y se originan por emisiones humanas, sus mecanismos físicos, la radiación involucrada y sus efectos sobre la criósfera son totalmente diferentes.

El efecto invernadero es la retención de energía térmica en la troposfera: gases como el dióxido de carbono (CO2) y el metano (CH4) absorben la radiación infrarroja emitida por la superficie de la Tierra y la reemiten en todas direcciones. En cambio, la capa de ozono se ubica en la estratosfera y actúa como un filtro biológico que absorbe la radiación ultravioleta (UV), impidiendo que llegue con alta intensidad a los seres vivos.

El diagrama parte de las actividades humanas y se ramifica en dos vías. La rama de los gases de efecto invernadero muestra cómo el dióxido de carbono y el metano atrapan calor infrarrojo, provocando calentamiento y deshielo glaciar. La rama de los CFC muestra cómo se destruye el ozono en la estratosfera, permitiendo el paso de luz ultravioleta que daña los tejidos celulares, pero sin calentar significativamente el planeta.

Como muestra el diagrama de ramas, el agujero de ozono deja pasar más luz ultravioleta, lo que provoca daños en el ADN y quemaduras en los organismos, pero esa radiación no aporta suficiente energía térmica para modificar la temperatura media de la Tierra. El retroceso observado en los glaciares andinos y casquetes polares se debe exclusivamente al incremento continuo del calor atrapado por los gases de efecto invernadero en la atmósfera baja.

En conclusión, el calentamiento global y el deshielo de la criósfera son causados por la retención de calor infrarrojo debida a los gases de efecto invernadero, mientras que el agujero de ozono afecta la protección contra la radiación ultravioleta y no es la causa del cambio climático.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (bifurcación):
    [inicio] Actividades humanas
    [paso] Emisión de gases de efecto invernadero (CO2, CH4)
    [paso] Retención de radiación infrarroja en la troposfera
    [fin] Calentamiento global y retroceso de glaciares
    [paso] Emisión de sustancias destructoras de ozono (CFC)
    [paso] Adelgazamiento de la capa de ozono estratosférica
    [fin] Mayor paso de radiación ultravioleta (daño celular)
    «Actividades humanas» → «Emisión de gases de efecto invernadero (CO2, CH4)» (Combustibles fósiles)
    «Emisión de gases de efecto invernadero (CO2, CH4)» → «Retención de radiación infrarroja en la troposfera» (Absorbe calor)
    «Retención de radiación infrarroja en la troposfera» → «Calentamiento global y retroceso de glaciares» (Eleva temperatura)
    «Actividades humanas» → «Emisión de sustancias destructoras de ozono (CFC)» (Aerosoles y refrigerantes)
    «Emisión de sustancias destructoras de ozono (CFC)» → «Adelgazamiento de la capa de ozono estratosférica» (Reacción química)
    «Adelgazamiento de la capa de ozono estratosférica» → «Mayor paso de radiación ultravioleta (daño celular)» (Menor filtración)
Pista 1: Distingue entre la radiación infrarroja (que transporta calor térmico) y la radiación ultravioleta (que daña tejidos biológicos).
Pista 2: Recuerda que el adelgazamiento del ozono ocurre en la estratosfera y no atrapa energía térmica en la superficie.
Retroalimentación (MISCONCEPTION_REMEDIATION): Observamos la confusión: {student_error}. Ten presente que {rule}.
Retroalimentación (SOCRATIC_HINT): Para explicar el retroceso glaciar, considera {concept}. ¿Cuál es la radiación térmica involucrada y {guiding_question}?
```

## R011 · artefacto N1.A2

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: La solución de x > 1 en Q es el intervalo abierto (1; +∞): todos los racionales mayores que 1, sin cota superior.. Detalle: La figura rotula el conjunto solución como (1; 5], lo que introduce un extremo cerrado en 5 que no existe. Además, el texto describe la solución como sombreado «hacia la derecha» pero la notación lo limita a 5. Esto enseña una notación incorrecta y una cota falsa. La parte conceptual (punto abierto en 1 por ser estricta la desigualdad, ejemplos 1.2, 2, 3 y 4.7 como soluciones) es correcta.
- Solución propia: Para x > 1, el conjunto solución en Q es (1, +∞) ∩ Q: todos los racionales mayores que 1, sin cota superior. El punto en 1 es abierto.. Detalle: El punto abierto en 1 es correcto. Sin embargo, la figura rotula el conjunto solución como el intervalo (1; 5]. Ese intervalo cierra en 5 y está acotado, lo que no corresponde a x > 1. El texto también dice que el conjunto solución se ilustra con un «intervalo delimitado por puntos abiertos o cerrados», lo que es falso para una desigualdad estricta sin cota superior.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Concepto de inecuación y representación en la recta numérica (nivel de Bloom declarado: Comprender)

[N1.A1] Analogía contextual
Para subir a la montaña rusa de un parque de diversiones, un letrero indica que la estatura mínima requerida es de 140 centímetros. Esto no quiere decir que debas medir exactamente 140 cm para ingresar; una persona de 141 cm, de 155 cm o de 170 cm puede subir sin ningún inconveniente.

La recta muestra valores de estatura en centímetros. Desde el punto cerrado en 140 hasta 180, la zona sombreada representa todas las estaturas válidas para subir al juego.

En matemáticas, esta situación no se describe mediante una igualdad, sino con una inecuación: la estatura h cumple que h >= 140. A diferencia de una ecuación típica que arroja un solo resultado específico, una inecuación define un rango o conjunto de infinitas soluciones posibles dentro del conjunto numérico.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de 120 a 180, marcas cada 10
    Punto «Mínimo permitido (140 cm)» en 140 (lleno, incluido)
    Intervalo «Estaturas permitidas»: [140; 180]
Pista 1: Observa que una condición de mínimo permite cualquier número igual o mayor al valor establecido.
Retroalimentación (SOCRATIC_HINT): Piensa en el {concept}: ¿qué valores cumplen la condición planteada en {guiding_question}?

[N1.A2] Explicación teórica
Una inecuación es una desigualdad algebraica conectada por relaciones de orden, en la que buscamos todos los números racionales que hacen verdadera la expresión.

Los símbolos de orden son: menor que (<), mayor que (>), menor o igual que (<=) y mayor o igual que (>=). El conjunto solución de una inecuación se representa sobre la recta numérica mediante un intervalo. Si el extremo está incluido en la solución (cuando usamos <= o >=), se dibuja un punto cerrado o relleno. Si el extremo no está incluido (cuando usamos < o >), se dibuja un punto abierto o sin rellenar.

La recta numérica muestra los números racionales de -4 a 5. En el número 1 hay un punto abierto o sin rellenar, y a partir de allí se sombrean todos los valores hacia la derecha, representando el conjunto solución de x > 1.

En la recta numérica de ejemplo, el número 1 lleva un punto abierto porque 1 no es estrictamente mayor que 1. Sin embargo, números como 1.2, 2, 3 o 4.7 sí pertenecen a la solución. Es un error común confundir una inecuación con una ecuación y creer que existe una única respuesta aislada; en realidad, el conjunto solución está formado por infinitos números racionales.

En síntesis, resolver una inecuación implica hallar un conjunto de infinitos números racionales, el cual se ilustra en la recta numérica mediante un intervalo delimitado por puntos abiertos o cerrados según la relación de orden.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -4 a 5, marcas cada 1
    Punto «x > 1» en 1 (hueco, excluido)
    Intervalo «Valores mayores que 1»: (1; 5]
Pista 1: Fíjate si el símbolo incluye el signo igual para decidir si el punto en el extremo debe ser abierto o cerrado.
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisa el {concept}: recuerda que {rule}.
```

## R012 · artefacto N1.A2

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: Con 3 + b = 10 la única solución es b = 7, porque 3 + 7 = 10. 3b significa 3 · b, es decir, tres bolsas, como afirma el texto.. Detalle: La interpretación de 3b como tres bolsas y la del signo igual como nivelación son correctas. Pero el texto dice que b 'podría ser un valor u otro según cómo esté llena la bolsa'. En la ecuación 3 + b = 10 el valor de b queda fijado en 7 por la igualdad, así que la afirmación enseña algo falso sobre la incógnita de una ecuación.
- Solución propia: En 3 + b = 10, b = 7, porque 3 + 7 = 10. La expresión 3b significa b + b + b, es decir, tres bolsas, lo que coincide con la explicación del artefacto.. Detalle: La explicación de 3b como tres bolsas es correcta. Sin embargo, el texto afirma que la masa de la bolsa podría ser 'un valor u otro según cómo esté llena la bolsa'. En la ecuación 3 + b = 10 la incógnita tiene un único valor (b = 7). La frase presenta como variable una incógnita que la igualdad determina, lo que es una imprecisión conceptual.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Variable, igualdad y lenguaje algebraico (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
En matemática no todas las cantidades se conocen de antemano. Para trabajar con las que faltan o que cambian usamos letras, y para afirmar que dos cantidades valen lo mismo usamos el signo igual. Estas dos ideas sostienen todo el lenguaje algebraico que usarás de aquí en adelante.

Una variable es una letra que representa una cantidad que puede cambiar o que todavía no conocemos. En la expresión 3 + x, la letra x es una variable: puede valer 4, puede valer 10, puede valer cualquier número. El signo igual (=) no es una orden de calcular: es una afirmación de equivalencia, porque indica que lo que está a la izquierda y lo que está a la derecha valen exactamente lo mismo.

Lee 3 + x = 10 como 'tres más cierto número es igual a diez'. El signo igual afirma que los dos lados tienen el mismo valor, aunque uno de ellos todavía no esté calculado. Lo mismo ocurre en 3 + 4 = 7: el igual no pide hacer la suma, la afirma. Fíjate además en que 3 + x no se puede escribir como 3x: sumar 3 no es multiplicar por 3, y pegar el número a la letra cambia por completo el significado de la expresión.

Una variable representa una cantidad que cambia o que se desconoce; el signo igual afirma que dos expresiones valen lo mismo. Leer así la variable y la igualdad es lo que te permitirá traducir enunciados cotidianos sin confundir sumas con multiplicaciones.
Pista 1: Piensa en el signo igual como una balanza en equilibrio: los dos lados deben pesar igual, aunque uno todavía no esté calculado.
Retroalimentación (SOCRATIC_HINT): Para entender {concept}, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.

[N1.A2] Analogía contextual
Imagina una balanza de dos platos en el puesto de un mercado. Sobre el plato izquierdo el vendedor coloca una pesa de 3 kilogramos y una bolsa sellada de masa desconocida; sobre el plato derecho coloca una pesa de 10 kilogramos. La balanza queda perfectamente nivelada, sin inclinarse hacia ningún lado. La bolsa sellada es una cantidad que aún no conocemos, y la nivelación es una afirmación de que los dos platos pesan lo mismo.

Esa balanza nivelada se escribe en álgebra como 3 + b = 10, donde la letra b representa la masa desconocida de la bolsa. El signo igual hace el papel de la nivelación: no ordena calcular nada, sino que afirma que el plato izquierdo y el derecho valen lo mismo, igual que la aguja en el centro. La letra b no es un valor fijo ni un adorno: es la incógnita que queremos descubrir, y podría ser un valor u otro según cómo esté llena la bolsa. Si además el vendedor juntara la pesa y la bolsa como si fueran un solo número, escribiría 3b, y eso significaría tres bolsas en lugar de una pesa y una bolsa: la balanza dejaría de describir la escena.
Pista 1: Fíjate en la aguja de la balanza: si está al centro, ¿qué le está diciendo al vendedor sobre los dos platos?
Retroalimentación (SOCRATIC_HINT): Volvamos a la balanza: {concept}. ¿Qué te sugiere eso para responder {guiding_question}?

[N1.A3] Evaluación formativa
Camila escribió en su cuaderno la expresión x + 6 = 14 y quiere explicarle a su compañero qué significa cada símbolo antes de resolverla.

¿Cuál afirmación describe correctamente lo que significa la expresión x + 6 = 14?
Pregunta: ¿Cuál afirmación describe correctamente lo que significa la expresión x + 6 = 14?
  a) Que la cantidad x + 6 y el número 14 valen lo mismo, y que x es una cantidad desconocida que puede tomar distintos valores. (marcada como correcta)
     Explicación: Correcto: el signo igual afirma equivalencia entre los dos lados, y la letra x representa una incógnita, no un valor fijo ni una orden de calcular.
  b) Que hay que sumar 6 y 14 para obtener el valor de x.
     Explicación: Aquí el signo igual se interpreta como una orden de calcular y se combinan los dos números visibles; eso no describe la equivalencia entre los dos lados.
     Error conceptual que diagnostica: EQUALS_AS_OPERATOR
  c) Que x tiene que valer 14, porque es el número que aparece a la derecha del signo igual.
     Explicación: Se supone que la variable queda fijada por un número del enunciado en lugar de ser una incógnita por determinar que debe cumplir la igualdad.
     Error conceptual que diagnostica: VARIABLE_SINGLE_VALUE
  d) Que x + 6 se puede escribir como 6x, porque el número y la letra van juntos.
     Explicación: Se confunde una suma con una multiplicación: juntar 6 y x cambia el significado, ya que sumar 6 no es multiplicar por 6.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
Pista 1: Piensa en la balanza nivelada: ¿qué tiene que ocurrir con los dos lados para que el signo igual sea verdadero?
Pista 2: Revisa si la letra x puede cambiar de valor o si está obligada a uno solo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: interpretaste {concept} como una relación de equivalencia. {guiding_question}
Retroalimentación (GENERAL_ENCOURAGEMENT): Vas por buen camino al analizar {concept}. {guiding_question}
```

## R013 · artefacto N3.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: Datos comprobables: en la materia seca vegetal el carbono ronda el 45-50 % y el oxígeno el 40-45 %, de modo que C+O suele situarse entre el 85 % y el 95 %. El hidrógeno ronda el 6 % y el nitrógeno el 1-3 %. Los nutrientes minerales del suelo (N, P, K, Ca, Mg, S y micronutrientes) suman en conjunto aproximadamente el 3-5 % del peso seco. Sobre el origen: el carbono orgánico procede del CO2 atmosférico; el oxígeno de la materia orgánica procede del CO2 y también del agua, y el O2 liberado en la fotosíntesis proviene del agua. Por tanto, las cifras del texto son aproximadas y la cifra de más del 90 % queda en el límite superior, mientras que atribuir el oxígeno directamente al CO2 es una simplificación.. Detalle: La afirmación de que el carbono y el oxígeno de la estructura vegetal se obtienen directamente del CO2 del aire simplifica en exceso: el oxígeno de la materia orgánica también procede del agua, y el texto no lo menciona. La cifra de más del 90 % para C+O es el límite superior del rango real, sin indicar que es aproximada. El dato del 5 % para nutrientes minerales es plausible. El carbono de origen atmosférico y la respiración continua de día y de noche están correctamente expuestos.
- Solución propia: No hay cálculos ni respuestas marcadas. Los datos comprobables son: (a) C y O representan aproximadamente el 90% del peso seco vegetal (C ≈ 45% y O ≈ 45%), así que la cifra del texto es razonable; (b) el carbono de la biomasa proviene del CO2 atmosférico, lo que es correcto; (c) el O2 liberado en la fotosíntesis proviene del agua y no del CO2. Para el oxígeno de la biomasa, el CO2 es la fuente principal, pero el hidrógeno proviene del agua y parte del oxígeno orgánico también puede originarse en el H2O durante el ciclo de Calvin.. Detalle: El texto afirma que el oxígeno de la estructura vegetal es 'obtenido directamente del dióxido de carbono del aire'. Esto es incorrecto o al menos una simplificación falsa: el hidrógeno de la biomasa proviene del agua y parte del oxígeno orgánico también tiene origen en el H2O. Además, el texto omite el agua como fuente de H y O, lo que enseña una idea falsa sobre el origen de la materia orgánica, que es justo el objetivo del nodo. El resto de datos (carbono del aire, respiración continua en mitocondrias, función de la fotosíntesis) es correcto.

**Nodo (tal como lo vio el juez):**

```text
Nodo N3: Refuerzo: Fijación de carbono y respiración celular vegetal (nivel de Bloom declarado: Comprender)

[N3.A1] Explicación teórica
Al observar crecer un árbol imponente, suele pensarse que toda su madera y follaje provienen de la tierra. Sin embargo, la mayor parte de la masa de una planta se construye a partir de un gas invisible capturado del aire: el dióxido de carbono.

La fijación de carbono es el proceso bioquímico mediante el cual los organismos autótrofos incorporan carbono inorgánico gaseoso presente en la atmósfera (CO2) y lo transforman en moléculas orgánicas sólidas como la glucosa y la celulosa, utilizando energía lumínica durante la fotosíntesis.

Esquema lineal que muestra el recorrido del carbono: inicia con el CO2 del aire absorbido por hojas, pasa a la fijación fotosintética en cloroplastos, se convierte en glucosa y biomasa estructural, luego esa materia orgánica alimenta la respiración celular en mitocondrias y culmina liberando energía en forma de ATP y retornando una fracción de CO2 al ambiente.

El diagrama en cadena ilustra la ruta real de la materia vegetal. El suelo provee agua e iones minerales disueltos (como nitrógeno y fósforo), pero estos elementos representan menos del cinco por ciento del peso seco de la planta. Más del noventa por ciento de la estructura física del vegetal está compuesta por carbono y oxígeno obtenidos directamente del dióxido de carbono del aire.

Además, existe la creencia errónea de que las plantas únicamente realizan fotosíntesis y no respiran, o que solo respiran de noche. En realidad, las células vegetales respiran de forma ininterrumpida las veinticuatro horas del día en sus mitocondrias, consumiendo oxígeno y glucosa para obtener la energía química indispensable para mantenerse vivas y crecer.

En conclusión, el carbono que forma los tejidos vegetales proviene del aire mediante la fijación fotosintética, mientras que la respiración celular es un proceso continuo que ocurre tanto de día como de noche en todas las células vivas de la planta.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (cadena):
    [inicio] CO2 atmosférico absorbido por estomas
    [paso] Fijación fotosintética en cloroplastos
    [paso] Síntesis de glucosa y celulosa (biomasa)
    [paso] Respiración celular continua en mitocondrias
    [fin] Obtención de ATP y reciclaje de CO2
    «CO2 atmosférico absorbido por estomas» → «Fijación fotosintética en cloroplastos» (Luz y agua)
    «Fijación fotosintética en cloroplastos» → «Síntesis de glucosa y celulosa (biomasa)» (Materia vegetal)
    «Síntesis de glucosa y celulosa (biomasa)» → «Respiración celular continua en mitocondrias» (Oxidación de glucosa)
    «Respiración celular continua en mitocondrias» → «Obtención de ATP y reciclaje de CO2» (Día y noche)
Pista 1: Recuerda que el agua y los minerales del suelo son necesarios, pero el carbono que compone los tallos y hojas proviene exclusivamente del aire.
Pista 2: Distingue entre el proceso que fabrica alimento (fotosíntesis) y el que libera energía para la célula (respiración continua).
Retroalimentación (MISCONCEPTION_REMEDIATION): Al analizar el origen de la materia viva, consideraste que {student_error}. Recuerda que {rule}. ¿Cómo modifica esto tu comprensión sobre {concept}?
Retroalimentación (SOCRATIC_HINT): Para profundizar en {concept}, ten presente la regla fundamental: {rule}. A partir de ello, {guiding_question}
```

## R014 · artefacto N4.A2

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Restando la segunda ecuación de la primera: 3y = 9, luego y = 3. Sustituyendo en 3x - y = 6: 3x = 9, luego x = 3. La solución es (3, 3). Comprobación: 3(3) + 2(3) = 15 y 3(3) - 3 = 6. Para (5, 0): 3(5) + 2(0) = 15 es verdadero, pero 3(5) - 0 = 15 no es igual a 6, así que la segunda ecuación no se cumple.. Detalle: La respuesta marcada como correcta (3, 3) es correcta. Sin embargo, la explicación del distractor c) afirma que (5, 0) hace verdadera la segunda ecuación pero no la primera. Ocurre lo contrario: cumple la primera (3x + 2y = 15) y falla en la segunda (3x - y = 6). Esto enseña algo falso sobre cuál ecuación se viola.
- Solución propia: 3x + 2y = 15 y 3x - y = 6. Restando la segunda ecuación a la primera: 3y = 9, así que y = 3. Sustituyendo en 3x - y = 6: 3x = 9, así que x = 3. Par (3, 3). Verificación: 3(3) + 2(3) = 15 ✓ y 3(3) - 3 = 6 ✓.. Detalle: La respuesta marcada como correcta, (3, 3), es correcta. Sin embargo, la explicación del distractor c) afirma que (5, 0) 'hace verdadera la segunda ecuación, pero no la primera'. Es al revés: 3(5) + 2(0) = 15 sí cumple la primera ecuación, mientras que 3(5) - 0 = 15 no cumple la segunda (debe ser 6). La explicación enseña un hecho falso sobre cuál ecuación verifica el par. Además, la explicación del distractor b) no muestra con claridad cómo un cambio de signo produce (3, -3). Por último, la pregunta aparece repetida en el enunciado y en la sección de pregunta, y la retroalimentación contiene el marcador sin reemplazar {student_error}.
- Solución propia: Restando la segunda ecuación de la primera: (3x + 2y) - (3x - y) = 15 - 6, es decir 3y = 9, y = 3. Sustituyendo en 3x - y = 6: 3x = 9, x = 3. Solución: (3, 3).. Detalle: La respuesta marcada como correcta (3, 3) es correcta y su explicación es válida. Sin embargo, la explicación del distractor c, (5, 0), es falsa: dice que el par satisface la segunda ecuación pero no la primera. En realidad 3(5) + 2(0) = 15 sí cumple la primera, y 3(5) - 0 = 15 no cumple la segunda (debe ser 6). El material invierte qué ecuación se cumple. Además, la explicación del distractor b, (3, -3), no muestra de forma verificable cómo el error de signo produce ese par; el par tampoco cumple ninguna ecuación.

**openrouter** lo marca con error en 3 muestra(s):
- Solución propia: Sistema 3x + 2y = 15 y 3x - y = 6. Restando la segunda de la primera: (3x + 2y) - (3x - y) = 15 - 6, es decir 3y = 9, y = 3; sustituyendo en 3x - y = 6: 3x = 9, x = 3. Solución (3, 3); comprobación: 3(3) + 2(3) = 15 y 3(3) - 3 = 6. Coincide con la opción a) marcada como correcta.. Detalle: La clave es correcta, pero la explicación del distractor c) está invertida: afirma que (5, 0) hace verdadera la segunda ecuación y no la primera, cuando en realidad (5, 0) satisface la primera (3·5 + 2·0 = 15) y falla en la segunda (3·5 - 0 = 15 ≠ 6). Las referencias primera/segunda están intercambiadas.
- Solución propia: Sistema 3x + 2y = 15; 3x - y = 6. Restando la segunda de la primera: (3x + 2y) - (3x - y) = 15 - 6, es decir 3y = 9, luego y = 3. Sustituyendo en la segunda: 3x - 3 = 6, luego x = 3. Solución (3, 3). Verificación: 3(3) + 2(3) = 15 y 3(3) - 3 = 6. La clave marcada (3, 3) es correcta; (3, -3) y (5, 0) no satisfacen ambas ecuaciones.. Detalle: La respuesta correcta está bien marcada y los distractores son efectivamente incorrectos, pero la explicación del distractor c) contiene un error factual: afirma que (5, 0) 'hace verdadera la segunda ecuación, pero no la primera', cuando ocurre lo contrario: 3(5) + 2(0) = 15 satisface la primera ecuación (3x + 2y = 15) y 3(5) - 0 = 15 ≠ 6 falla la segunda. Enseña un dato falso de verificación sin cambiar la clave.
- Solución propia: Restando la segunda ecuación de la primera: (3x + 2y) − (3x − y) = 15 − 6 → 3y = 9 → y = 3; sustituyendo en 3x − y = 6: 3x − 3 = 6 → x = 3; solución (3, 3). Verificación: 3(3) + 2(3) = 15 y 3(3) − 3 = 6, ambas ciertas.. Detalle: La respuesta marcada como correcta, (3, 3), es correcta y su explicación es válida. Sin embargo, la explicación del distractor (5, 0) contiene un error factual: afirma que ese par 'hace verdadera la segunda ecuación, pero no la primera', cuando en realidad (5, 0) satisface la primera ecuación (3(5) + 2(0) = 15) y no la segunda (3(5) − 0 = 15 ≠ 6). Además, la explicación del distractor (3, −3) atribuye el error a la resta de las ecuaciones, pero restar con signos mal manejados conduce a otros pares (p. ej., (5, 9)); la ruta plausible hacia (3, −3) es un error de signo al despejar y.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución por eliminación (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
Resuelve por eliminación el sistema: x + y = 9 y 2x - y = 6. Alinea las incógnitas y combina las ecuaciones para eliminar una de ellas.

Alinear las ecuaciones: Escribimos las ecuaciones una debajo de la otra. Los términos con y tienen signos opuestos, así que al sumar las ecuaciones se eliminan.
x + y = 9
2x - y = 6
Eliminar y: Sumamos los miembros izquierdos entre sí y los miembros derechos entre sí. y + (-y) = 0.
3x = 15
Encontrar x: Dividimos ambos miembros entre 3 para despejar x.
x = 5
Encontrar y: Reemplazamos x = 5 en la primera ecuación y resolvemos para y.
5 + y = 9; y = 4
Resultado: La solución del sistema es el par ordenado (5, 4).

Al combinar ecuaciones, no se deben eliminar términos que no sean semejantes. En este ejemplo, se suman x con 2x y y con -y; además, se suman los lados derechos 9 y 6.

[N4.A2] Ejercicio de práctica
Resuelve por eliminación el sistema: 3x + 2y = 15 y 3x - y = 6. Elige el par ordenado que satisface ambas ecuaciones.

¿Cuál es la solución del sistema al eliminar una incógnita?
Pregunta: ¿Cuál es la solución del sistema al eliminar una incógnita?
  a) (3, 3) (marcada como correcta)
     Explicación: Al restar la segunda ecuación de la primera se obtiene 3y = 9, por lo que y = 3; al sustituir, x = 3.
  b) (3, -3)
     Explicación: Este resultado puede surgir al cambiar incorrectamente el signo de un término con y al restar las ecuaciones.
     Error conceptual que diagnostica: ELIMINATION_SIGN_ERROR
  c) (5, 0)
     Explicación: Este par hace verdadera la segunda ecuación, pero no la primera; no basta con obtener un valor que funcione en una sola ecuación.
     Error conceptual que diagnostica: PAIR_DOES_NOT_SATISFY_BOTH_EQUATIONS
Pista 1: Alinea los términos con x y con y antes de operar. ¿Qué operación entre las ecuaciones permite eliminar una incógnita?
Pista 2: Después de encontrar una incógnita, reemplaza su valor en una de las ecuaciones para hallar la otra.
Retroalimentación (SOCRATIC_HINT): Revisa cómo combinaste los términos semejantes: {student_error}. ¿Qué operación conserva la igualdad y elimina una incógnita?
```

## R015 · artefacto N2.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Secuencia esperada: un macrófago (o célula dendrítica) captura el virus y presenta el antígeno; el linfocito T colaborador activa a los linfocitos B específicos; los B activados se diferencian en células que producen anticuerpos específicos; los anticuerpos neutralizan al virus; las células de memoria (B y T) se generan durante la activación, en paralelo a la respuesta, y no como último paso tras la neutralización; los linfocitos T citotóxicos eliminan las células infectadas, lo que el artefacto no menciona.. Detalle: El diagrama y el texto presentan la formación de memoria como paso final, después de la neutralización, lo que enseña un orden temporal falso. Además afirma que «toda respuesta inmunitaria frente a un patógeno nuevo sigue un orden» lineal, una generalización absoluta, y omite la respuesta celular citotóxica, central frente a virus. Los hechos individuales (el macrófago presenta el antígeno, el T colaborador activa a los B, los anticuerpos son proteínas que se unen al patógeno, la segunda respuesta es más rápida) son correctos.
- Solución propia: Secuencia de la respuesta a un virus nuevo: el virus supera la piel; un macrófago (o célula presentadora) captura el virus y presenta el antígeno; un linfocito T colaborador reconoce el antígeno y activa a los linfocitos B específicos; los linfocitos B activados se multiplican y se diferencian en células productoras de anticuerpos específicos; los anticuerpos se unen al virus e impiden que infecte células, y luego otras células lo destruyen; parte de los linfocitos queda como células de memoria. La secuencia del diagrama y del texto coincide con esta. Sin embargo, la afirmación «Toda respuesta inmunitaria frente a un patógeno nuevo sigue un orden: detectar, activar, producir anticuerpos, neutralizar y recordar» no es correcta como regla general: la respuesta innata es inmediata y no genera memoria, y la inmunidad celular (linfocitos T citotóxicos) elimina células infectadas sin depender de anticuerpos neutralizantes.. Detalle: La secuencia descrita para este caso es correcta, pero el texto generaliza a «toda respuesta inmunitaria» un modelo que solo describe la respuesta humoral adaptativa frente a un virus. Omite la respuesta innata y la inmunidad celular, y presenta la memoria como último paso de cualquier respuesta. Es un error conceptual que enseña algo falso como regla, aunque no altera la secuencia ni la respuesta de ningún ejercicio.
- Solución propia: Ante un virus nuevo: (1) el macrófago captura el virus y presenta antígenos en su superficie; (2) el linfocito T colaborador reconoce ese antígeno y activa a los linfocitos B específicos; (3) los linfocitos B activados se multiplican y se diferencian en células productoras de anticuerpos específicos; (4) los anticuerpos se unen al virus e impiden que infecte las células, y luego otras células lo destruyen; (5) se forman células de memoria. La memoria no se forma después de neutralizar el virus: se genera durante la activación y expansión clonal, en paralelo con las células efectoras, y persiste después de la infección. La secuencia del diagrama, en cambio, es lineal y coloca la memoria como último paso que depende de la neutralización.. Detalle: Los datos científicos generales son correctos (macrófago presenta antígeno, linfocito T colaborador activa linfocitos B, anticuerpos son proteínas, la respuesta secundaria es más rápida y abundante). El error está en la secuencia: el texto afirma que 'toda respuesta... sigue un orden: detectar, activar, producir anticuerpos, neutralizar y recordar' y que 'cada uno depende del anterior'. Presentar la memoria como consecuencia de la neutralización enseña un orden falso: las células de memoria se generan durante la activación, no al final. Además, el diagrama de bloques de una sola cadena refuerza esa linealidad.

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Cómo responde el sistema inmunitario (nivel de Bloom declarado: Comprender)

[N2.A1] Ejemplo resuelto
Un estudiante se corta el dedo y por la herida entra un virus que su cuerpo nunca había encontrado. Modela qué hace el sistema inmunitario desde que el virus supera las barreras de la piel hasta que el organismo queda protegido contra ese mismo virus.

El diagrama muestra una secuencia: el virus supera la piel, un macrófago lo detecta y presenta el antígeno, el linfocito T colaborador activa a los linfocitos B, estos producen anticuerpos específicos, los anticuerpos neutralizan al virus y finalmente quedan células de memoria para ese virus.

Detección del patógeno: Un macrófago reconoce al virus como algo extraño, lo captura y expone fragmentos de él en su superficie; eso permite que otras células lo reconozcan.
Macrófago presenta el antígeno
Activación de los linfocitos: Un linfocito T colaborador reconoce el antígeno presentado y libera señales que activan a los linfocitos B adecuados para ese virus.
Linfocito T colaborador activa linfocitos B
Producción de anticuerpos: Los linfocitos B activados se multiplican y producen anticuerpos cuya forma encaja con el virus, como una llave con su cerradura.
Linfocitos B producen anticuerpos específicos
Neutralización del virus: Los anticuerpos se unen al virus e impiden que entre a las células del cuerpo; luego otras células lo destruyen.
Virus neutralizado
Formación de memoria: Parte de los linfocitos se convierte en células de memoria que permanecen en el organismo y reconocen ese mismo virus si vuelve.
Células de memoria específicas
Resultado: El organismo elimina al virus con anticuerpos específicos y conserva células de memoria; si el mismo virus regresa, la respuesta será más rápida y producirá más anticuerpos.

Es frecuente creer que los anticuerpos son células que devoran al virus o que las células de memoria ya existían antes del contacto. Los anticuerpos son proteínas que se unen al patógeno y la memoria se forma solo después de esta primera respuesta, que tarda varios días en desarrollarse.

Toda respuesta inmunitaria frente a un patógeno nuevo sigue un orden: detectar, activar, producir anticuerpos, neutralizar y recordar. Ese último paso, la memoria, es lo que explica por qué la segunda vez el cuerpo responde mejor.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (cadena):
    [inicio] El virus supera la piel
    [paso] Un macrófago lo detecta y presenta el antígeno
    [paso] El linfocito T colaborador activa a los linfocitos B
    [paso] Los linfocitos B producen anticuerpos específicos
    [paso] Los anticuerpos se unen al virus y lo neutralizan
    [fin] Quedan células de memoria para ese virus
    «El virus supera la piel» → «Un macrófago lo detecta y presenta el antígeno»
    «Un macrófago lo detecta y presenta el antígeno» → «El linfocito T colaborador activa a los linfocitos B»
    «El linfocito T colaborador activa a los linfocitos B» → «Los linfocitos B producen anticuerpos específicos»
    «Los linfocitos B producen anticuerpos específicos» → «Los anticuerpos se unen al virus y lo neutralizan»
    «Los anticuerpos se unen al virus y lo neutralizan» → «Quedan células de memoria para ese virus»
Pista 1: Revisa el orden del diagrama antes de explicar qué ocurre con el virus.
Pista 2: Pregúntate qué célula avisa a las demás de que hay un intruso.
Retroalimentación (SOCRATIC_HINT): Antes de decir que el virus ya fue eliminado, pregúntate: {guiding_question}
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {concept} ocurre en varios pasos ordenados y cada uno depende del anterior.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien: identificaste que {concept} termina con células de memoria y no solo con la eliminación del patógeno.

[N2.A2] Ejercicio de práctica
Ana tuvo varicela a los seis años y se recuperó por completo. Quince años después vuelve a estar en contacto con el mismo virus. En su cuerpo ocurre una respuesta inmunitaria. ¿Cuál de estas descripciones corresponde a lo que sucede en ese segundo contacto?

¿Qué describe mejor la respuesta de Ana frente al virus de la varicela la segunda vez que se expone a él?
Pregunta: ¿Qué describe mejor la respuesta de Ana frente al virus de la varicela la segunda vez que se expone a él?
  a) Las células de memoria reconocen al virus y la producción de anticuerpos es más rápida y abundante que la primera vez. (marcada como correcta)
     Explicación: Correcto: la memoria inmunitaria formada en el primer contacto permite una respuesta más rápida y con más anticuerpos específicos.
  b) Su cuerpo empieza de cero, porque los anticuerpos de la primera infección desaparecieron y no queda ningún recuerdo del virus.
     Explicación: Este error supone que la protección depende solo de los anticuerpos circulantes y olvida que también quedan células de memoria.
     Error conceptual que diagnostica: NO_IMMUNOLOGICAL_MEMORY
  c) Los macrófagos recuerdan la forma del virus y por eso lo atacan más rápido la segunda vez.
     Explicación: Este error atribuye la memoria a los macrófagos; la memoria específica se guarda en linfocitos que reconocen el antígeno.
     Error conceptual que diagnostica: MEMORY_IN_MACROPHAGES
  d) La respuesta es más lenta porque su cuerpo está agotado después de la primera infección.
     Explicación: Este error confunde la memoria inmunitaria con un desgaste del organismo; en realidad la segunda respuesta es más eficaz.
     Error conceptual que diagnostica: FATIGUE_RESPONSE
Pista 1: Recuerda el último paso del modelo: ¿qué queda en el cuerpo después de superar una infección?
Pista 2: Los anticuerpos no son lo único que el organismo conserva.
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}: ¿qué deja la primera respuesta inmunitaria que hace diferente a la segunda?
Retroalimentación (MISCONCEPTION_REMEDIATION): Esa afirmación responde a {student_error}. Vuelve al modelo: {rule}.
Retroalimentación (GENERAL_ENCOURAGEMENT): Sigue comparando el primer y el segundo contacto con el mismo patógeno: esa comparación te acerca a la respuesta correcta.
```

## R016 · artefacto N1.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: La condición h >= 140 tiene como conjunto solución el intervalo [140; +∞), es decir, todas las estaturas desde 140 cm en adelante, sin límite superior.. Detalle: La explicación afirma que la zona sombreada, de 140 a 180, representa «todas las estaturas válidas», y la figura rotula el intervalo como [140; 180]. Esto enseña que las estaturas superiores a 180 cm no cumplen la condición, lo cual es falso. El 180 es solo el borde de la recta dibujada, no un extremo del conjunto solución. El texto no aclara que el rango continúa indefinidamente, aunque sí indica que una inecuación tiene infinitas soluciones.
- Solución propia: Para h >= 140 cm, el conjunto solución en el contexto es [140, +∞), es decir, todas las estaturas desde 140 cm en adelante, sin cota superior.. Detalle: El texto afirma que la zona sombreada «representa todas las estaturas válidas» y la figura rotula el intervalo como [140; 180]. Esto enseña que una persona de 190 cm no puede subir, lo que contradice la condición h >= 140 y el propio ejemplo del texto. El límite de 180 solo corresponde a la ventana visual de la recta, pero se presenta como el conjunto solución.
- Solución propia: La condición h >= 140 (h racional) tiene como conjunto solución el intervalo [140, +inf): todos los racionales desde 140 hacia arriba, sin cota superior. El intervalo [140; 180] no corresponde a la condición.. Detalle: El artefacto escribe 'Intervalo Estaturas permitidas: [140; 180]' y afirma que 'desde el punto cerrado en 140 hasta 180' se sombrean 'todas las estaturas válidas'. Esto acota falsamente el conjunto solución en 180, cuando estaturas como 185 o 200 cm también cumplen h >= 140. La marca de 180 solo es el límite de la ventana de dibujo, pero el texto lo presenta como parte de la solución. El punto cerrado en 140 sí es correcto.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Concepto de inecuación y representación en la recta numérica (nivel de Bloom declarado: Comprender)

[N1.A1] Analogía contextual
Para subir a la montaña rusa de un parque de diversiones, un letrero indica que la estatura mínima requerida es de 140 centímetros. Esto no quiere decir que debas medir exactamente 140 cm para ingresar; una persona de 141 cm, de 155 cm o de 170 cm puede subir sin ningún inconveniente.

La recta muestra valores de estatura en centímetros. Desde el punto cerrado en 140 hasta 180, la zona sombreada representa todas las estaturas válidas para subir al juego.

En matemáticas, esta situación no se describe mediante una igualdad, sino con una inecuación: la estatura h cumple que h >= 140. A diferencia de una ecuación típica que arroja un solo resultado específico, una inecuación define un rango o conjunto de infinitas soluciones posibles dentro del conjunto numérico.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de 120 a 180, marcas cada 10
    Punto «Mínimo permitido (140 cm)» en 140 (lleno, incluido)
    Intervalo «Estaturas permitidas»: [140; 180]
Pista 1: Observa que una condición de mínimo permite cualquier número igual o mayor al valor establecido.
Retroalimentación (SOCRATIC_HINT): Piensa en el {concept}: ¿qué valores cumplen la condición planteada en {guiding_question}?

[N1.A2] Explicación teórica
Una inecuación es una desigualdad algebraica conectada por relaciones de orden, en la que buscamos todos los números racionales que hacen verdadera la expresión.

Los símbolos de orden son: menor que (<), mayor que (>), menor o igual que (<=) y mayor o igual que (>=). El conjunto solución de una inecuación se representa sobre la recta numérica mediante un intervalo. Si el extremo está incluido en la solución (cuando usamos <= o >=), se dibuja un punto cerrado o relleno. Si el extremo no está incluido (cuando usamos < o >), se dibuja un punto abierto o sin rellenar.

La recta numérica muestra los números racionales de -4 a 5. En el número 1 hay un punto abierto o sin rellenar, y a partir de allí se sombrean todos los valores hacia la derecha, representando el conjunto solución de x > 1.

En la recta numérica de ejemplo, el número 1 lleva un punto abierto porque 1 no es estrictamente mayor que 1. Sin embargo, números como 1.2, 2, 3 o 4.7 sí pertenecen a la solución. Es un error común confundir una inecuación con una ecuación y creer que existe una única respuesta aislada; en realidad, el conjunto solución está formado por infinitos números racionales.

En síntesis, resolver una inecuación implica hallar un conjunto de infinitos números racionales, el cual se ilustra en la recta numérica mediante un intervalo delimitado por puntos abiertos o cerrados según la relación de orden.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -4 a 5, marcas cada 1
    Punto «x > 1» en 1 (hueco, excluido)
    Intervalo «Valores mayores que 1»: (1; 5]
Pista 1: Fíjate si el símbolo incluye el signo igual para decidir si el punto en el extremo debe ser abierto o cerrado.
Retroalimentación (MISCONCEPTION_REMEDIATION): Revisa el {concept}: recuerda que {rule}.
```

## R017 · artefacto N2.A3

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: 6x + 4 = -20 → 6x = -24 → x = -4. Comprobación: 6(-4)+4 = -20. El estudiante falla al escribir 6x = -20 + 4 en lugar de -20 - 4.. Detalle: La opción correcta (a) es válida: debe restarse 4 y se obtiene x = -4. En la opción d se afirma que, con 6x = -24, x = -30, lo cual es falso porque -24/6 = -4. Además, la opción d atribuye 6x = -24 a 'restar 6' cuando procede de restar 4. El error aritmético enseña un resultado incorrecto dentro de un distractor. La opción c, aunque es un error plausible, está redactada como 'Debía dividir primero' y su explicación la refuta, lo que genera confusión.
- Solución propia: 6x + 4 = -20 da 6x = -24 y x = -4. Comprobación: 6(-4) + 4 = -20. La opción a) es correcta.. Detalle: La opción d) afirma que el error del estudiante es dividir entre 6 (esa división es el procedimiento correcto) y que debía restar 6 para obtener 6x = -24 y x = -30. Esa cadena es falsa: 6x = -24 implica x = -4, no -30. La opción a) sí es correcta, y la retroalimentación CORRECT_REINFORCEMENT usa {concept} sin resolver.
- Solución propia: 6x + 4 = -20 → 6x = -20 - 4 = -24 → x = -4. Verificación: 6(-4) + 4 = -24 + 4 = -20. El error del estudiante está en trasponer +4 como +4 en lugar de -4.. Detalle: La opción a es correcta (x = -4). Sin embargo, la opción d contiene un cálculo falso: afirma que 6x = -24 conduce a x = -30, cuando en realidad x = -4. Además, su explicación dice que el error es dividir entre 6 y luego que dividir es la operación correcta, lo que se contradice. El artefacto enseña así un procedimiento y un resultado incorrectos.

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Resolver ecuaciones de primer grado con una incógnita en Z (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Resolvemos paso a paso las ecuaciones 3x + 5 = 14 y 9z = -18. En ambas, la meta es dejar sola la incógnita aplicando la misma operación en los dos miembros de la igualdad.

La recta y = 3x + 5 corta al eje y en 5 y sube tres unidades por cada unidad de x. La recta horizontal y = 14 la intersecta cuando x = 3, valor que resuelve la ecuación 3x + 5 = 14.

Restar 5 en ambos miembros: Para deshacer el +5 del primer miembro, restamos 5 en los dos lados de la igualdad.
3x = 9
Dividir entre 3: Como 3 multiplica a la incógnita, dividimos ambos miembros entre 3.
x = 3
Verificar la primera ecuación: Reemplazamos x = 3 en la ecuación original y comprobamos la igualdad.
3(3) + 5 = 14
Dividir entre 9 en la segunda ecuación: En 9z = -18, el 9 multiplica a z; dividimos ambos miembros entre 9 y conservamos el signo negativo del cociente.
z = -2
Verificar la segunda ecuación: Reemplazamos z = -2 en la ecuación original y comprobamos la igualdad.
9(-2) = -18
Resultado: x = 3 y z = -2

Al trasponer un término se cambia su signo: si 3x + 5 = 14, pasar el 5 al otro miembro da 3x = 14 - 5, no 14 + 5. En 9z = -18, dividir entre 9 conserva el signo: z = -2; escribir z = 2 pierde el signo del resultado.

Para resolver una ecuación de primer grado se deshacen las operaciones en orden inverso: primero sumas o restas y luego multiplicaciones o divisiones, siempre en ambos miembros. Verificar consiste en reemplazar la solución obtenida y comprobar que la igualdad se cumple.
Figura 1 del artefacto, tal como se dibuja:
  Gráfico cartesiano: eje x «x» de -6 a 6; eje y «y» de -10 a 20
    Rectas: y = 3x + 5: y = 3x + 5; y = 14: y = 0x + 14
Pista 1: Revisa el signo del término que traspones al otro miembro.
Pista 2: Comprueba cada solución reemplazándola en la ecuación original.
Retroalimentación (SOCRATIC_HINT): Para despejar, pregúntate: {guiding_question}. Recuerda que {rule}.

[N2.A2] Ejercicio de práctica
Resuelve las siguientes ecuaciones en el conjunto de los números enteros: a) x + 8 = 3; b) 2x - 6 = 10; c) 7m = -21. Al terminar, verifica cada solución reemplazándola en su ecuación.

¿Cuál conjunto de soluciones es correcto para las tres ecuaciones?
Pregunta: ¿Cuál conjunto de soluciones es correcto para las tres ecuaciones?
  a) x = -5, x = 8, m = -3 (marcada como correcta)
     Explicación: Correcto: en x + 8 = 3 se resta 8 y resulta x = -5; en 2x - 6 = 10 se suma 6 y se divide entre 2, obteniendo x = 8; en 7m = -21 se divide entre 7 y resulta m = -3.
  b) x = -5, x = 8, m = 3
     Explicación: Se perdió el signo negativo al dividir -21 entre 7; el cociente debe ser negativo.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) x = 5, x = 8, m = -3
     Explicación: Al pasar el 8 al otro miembro no se cambió su signo: debía obtenerse 3 - 8 = -5, no 8 - 3 = 5.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  d) x = -5, x = 2, m = -3
     Explicación: Se restó 6 en lugar de sumarlo y luego se dividió: lo correcto es deshacer primero la resta sumando 6, de modo que 2x = 16 y x = 8.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: En la ecuación 2x - 6 = 10, primero deshaz la resta y después la multiplicación.
Pista 2: Al dividir un número negativo entre uno positivo, el cociente es negativo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Si obtuviste {student_error}, revisa el signo al trasponer. Recuerda que {rule}.

[N2.A3] Evaluación formativa
Un estudiante resuelve la ecuación 6x + 4 = -20 del siguiente modo: escribe 6x = -20 + 4, luego 6x = -16 y finalmente x = -16/6 = -8/3. Analiza el procedimiento y determina si la solución es correcta.

¿Qué error cometió el estudiante y cuál es la solución correcta?
Pregunta: ¿Qué error cometió el estudiante y cuál es la solución correcta?
  a) Al trasponer el 4 debía restarlo: 6x = -20 - 4 = -24, entonces x = -4. (marcada como correcta)
     Explicación: Correcto: para deshacer el +4 se resta 4 en ambos miembros; luego se divide -24 entre 6 y se obtiene x = -4.
  b) No hay error; x = -8/3 es correcta porque -20 + 4 = -16.
     Explicación: El estudiante trasladó el 4 sin cambiar su signo; además, la solución obtenida no es un número entero y no satisface la ecuación original.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) Debía dividir primero entre 6: 6x + 4 = -20 se convierte en x + 4 = -20/6, entonces x = -20/6 - 4.
     Explicación: Se dividió solo una parte del primer miembro; la división entre 6 debe aplicarse a todo el miembro o realizarse después de restar 4.
     Error conceptual que diagnostica: ORDER_OF_OPERATIONS_ERROR
  d) El error es dividir entre 6; debía restar 6: 6x = -24, entonces x = -30.
     Explicación: Se aplicó la operación inversa equivocada: como 6 multiplica a x, corresponde dividir entre 6, no restar 6.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Piensa qué operación deshace el +4 en el miembro izquierdo.
Pista 2: Comprueba la solución propuesta reemplazándola en la ecuación original.
Retroalimentación (MISCONCEPTION_REMEDIATION): Cuando {student_error}, recuerda que {rule}.
Retroalimentación (CORRECT_REINFORCEMENT): ¡Bien! Aplicaste correctamente {concept} para encontrar y comprobar la solución.
```

## R018 · artefacto N1.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: Datos verificables: la piel es una barrera física y los fluidos corporales tienen acción antimicrobiana. Resuelto de forma independiente: el jugo gástrico es muy ácido (pH aproximado 1,5 a 3,5); el sudor es levemente ácido (pH aproximado 4,5 a 6,5); la saliva es casi neutra (pH aproximado 6,2 a 7,6) y su acción antimicrobiana se debe sobre todo a enzimas como la lisozima y a otras proteínas, no a la acidez. Por tanto, presentar la saliva como parte de un 'foso lleno de agua ácida' es inexacto.. Detalle: El texto agrupa sudor, saliva y jugo gástrico como 'agua ácida'. La saliva no es ácida, así que se enseña un dato falso, aunque secundario a la idea central de la analogía. Además, la retroalimentación SOCRATIC_HINT tiene marcadores sin sustituir ({concept} y {rule}) que llegarían al estudiante. La frase 'neutralizándolas de inmediato' también exagera el efecto de la lisozima.
- Solución propia: Los fluidos citados no son igual de ácidos: el jugo gástrico es muy ácido (pH aproximado 1,5 a 3,5), el sudor es levemente ácido (pH aproximado 4,5 a 6,5) y la saliva está cerca de la neutralidad (pH aproximado 6,2 a 7,6). Por tanto, describir sudor, saliva y jugo gástrico como un 'foso lleno de agua ácida' es una generalización imprecisa.. Detalle: La analogía atribuye acidez a los tres fluidos por igual, lo que es falso para la saliva y solo parcialmente cierto para el sudor. El error no cambia la idea central (los fluidos frenan microorganismos), pero enseña una propiedad incorrecta. Además, la retroalimentación contiene marcadores sin rellenar ({concept} y {rule}) que llegarían al estudiante tal cual.
- Solución propia: Valores de referencia: saliva de pH aproximadamente 6,2 a 7,6 (casi neutra, no ácida); sudor levemente ácido (pH aproximadamente 4,5 a 6,5); jugo gástrico fuertemente ácido (pH aproximadamente 1,5 a 3,5). Solo el jugo gástrico es claramente ácido.. Detalle: La analogía presenta el sudor, la saliva y el jugo gástrico como un foso de agua ácida. La saliva no es ácida, por lo que el texto transmite un dato falso, aunque sea dentro de la metáfora. Además, la retroalimentación SOCRATIC_HINT contiene los marcadores sin resolver {concept} y {rule}, que llegarían al estudiante tal cual.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Barreras primarias y secundarias de defensa (nivel de Bloom declarado: Recordar)

[N1.A1] Analogía contextual
Piensa en un castillo antiguo protegido contra posibles invasores. Tiene una gran muralla de piedra que rodea todo el perímetro, un foso lleno de agua que dificulta el paso y centinelas apostados en las puertas de entrada para revisar a cualquiera que intente cruzar.

El cuerpo humano utiliza un sistema similar llamado barreras primarias de defensa. La piel actúa como la muralla de piedra que recubre todo el cuerpo impidiendo el paso directo de microbios. Los fluidos corporales, como el sudor, la saliva y el jugo gástrico, funcionan como el foso lleno de agua ácida, destruyendo o frenando microorganismos antes de que puedan ingresar a los tejidos internos.
Pista 1: Compara la función de la piel con la parte más externa que cubre y resguarda a una construcción.
Retroalimentación (SOCRATIC_HINT): Al pensar en {concept}, recuerda que {rule}. ¿Qué función cumple esta defensa externa frente a los patógenos?

[N1.A2] Explicación teórica
Todos los días estamos en contacto con millones de microorganismos como bacterias, virus y hongos. A pesar de esto, rara vez nos enfermamos gracias a las barreras naturales de defensa que posee nuestro cuerpo.

Las barreras primarias son mecanismos de defensa inespecíficos que impiden la entrada de patógenos al interior del organismo. Se dividen en barreras físicas (como la piel y las mucosas), químicas (como el ácido clorhídrico del estómago y la lisozima en las lágrimas) y biológicas (como las bacterias beneficiosas de la flora intestinal).

Esquema ramificado que se origina en las barreras primarias del cuerpo y se divide en tres categorías: barreras físicas como la piel, barreras químicas como los fluidos con enzimas, y barreras biológicas como las bacterias comensales protectoras.

La piel forma una capa compacta e impermeable de células queratinizadas que bloquea mecánicamente a los microbios. En los orificios naturales donde la piel no está presente, las membranas mucosas atrapan el polvo y los agentes extraños con mucosidad pegajosa. Además, las lágrimas y la saliva contienen una enzima llamada lisozima que disuelve la pared celular de muchas bacterias, neutralizándolas de inmediato en la superficie.

En conjunto, estas barreras constituyen la primera línea defensiva del sistema inmunitario, impidiendo que la mayoría de los patógenos ingresen al torrente sanguíneo o a los órganos.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (bifurcación):
    [inicio] Barreras primarias del cuerpo
    [paso] Barreras físicas: Piel y vellosidades
    [paso] Barreras químicas: Lágrimas, sudor y jugo gástrico
    [fin] Barreras biológicas: Flora bacteriana benéfica
    «Barreras primarias del cuerpo» → «Barreras físicas: Piel y vellosidades» (Estructurales)
    «Barreras primarias del cuerpo» → «Barreras químicas: Lágrimas, sudor y jugo gástrico» (Sustancias)
    «Barreras primarias del cuerpo» → «Barreras biológicas: Flora bacteriana benéfica» (Microorganismos)
Pista 1: Distingue entre una barrera física estructural y una barrera química secretada en forma de líquido.
Retroalimentación (CORRECT_REINFORCEMENT): Has identificado correctamente que {concept} actúa conforme a la regla: {rule}.
```

## R019 · artefacto N4.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: -15 + 5x = 10; sumo 15 en ambos miembros: 5x = 25; x = 5. Comprobación: -15 + 5·5 = 10. Respuesta correcta: 5 semanas (opción a).. Detalle: La opción a) es correcta y verificable. En la opción b) el procedimiento descrito (10 - 15 = -5 y luego dividir entre 5) da -1, no 1 semana, por lo que el valor enunciado no coincide con su propia explicación. Las opciones c) (25 - 5 = 20) y d) (-15 + 5 = -10; -10x = 10; x = -1) sí son coherentes con sus explicaciones.
- Solución propia: -15 + 5x = 10; sumando 15 en ambos miembros: 5x = 25; dividiendo entre 5: x = 5. Comprobación: -15 + 5(5) = -15 + 25 = 10. Respuesta: 5 semanas.. Detalle: La respuesta marcada como correcta (a, 5 semanas) es correcta y su explicación es válida. Sin embargo, la explicación del distractor b contiene un error aritmético: afirma que al operar 10 - 15 = -5 y dividir entre 5 se obtiene 1 semana, pero -5 / 5 = -1, no 1. Además, el resultado -1 coincide con el del distractor d, por lo que el distractor b queda inconsistente con su propio error diagnosticado (SIGN_CHANGE_TRANSPOSITION_ERROR). Los distractores c (25 - 5 = 20) y d (-10x = 10, x = -1) sí son consistentes con sus explicaciones. Las plantillas de retroalimentación contienen marcadores sin completar ({student_error}, {rule}, {concept}, {guiding_question}), lo que impide su uso directo, aunque no es un resultado verificable.
- Solución propia: Con -15 + 5x = 10, se suma 15 en ambos miembros: 5x = 25, y al dividir entre 5 resulta x = 5 semanas. La opción a) es correcta. Las pistas coinciden: 15 de deuda más 10 a favor dan 25 unidades. Para la opción b), 10 - 15 = -5 y -5 ÷ 5 = -1, no 1 como se indica.. Detalle: La respuesta marcada como correcta (5 semanas) y su explicación son correctas. Las opciones c) (25 - 5 = 20) y d) (-15 + 5 = -10, -10x = 10, x = -1) son coherentes con sus explicaciones. En la opción b) el valor declarado (1 semana) no coincide con el cálculo de su propia explicación, que da -1 semana. Ese resultado erróneo aparece en un distractor y enseña un cálculo falso (-5 ÷ 5 = 1). Además, las plantillas de retroalimentación contienen marcadores sin completar ({student_error}, {rule}, {concept}, {guiding_question}), que no son resultados verificables pero sí dejan el material incompleto.

**openrouter** lo marca con error en 3 muestra(s):
- Solución propia: -15 + 5x = 10 -> 5x = 10 + 15 = 25 -> x = 25/5 = 5 semanas. Comprobación: -15 + 5(5) = -15 + 25 = 10, correcto; además 10 - (-15) = 25 unidades de desplazamiento en la recta numérica, coherente con 5 cuotas de 5 dólares. La respuesta marcada como correcta (a, 5 semanas) coincide con mi solución.. Detalle: El resultado central, la figura y las pistas son correctos, y las explicaciones de los distractores c (25 - 5 = 20) y d (-10x = 10 -> x = -1) son consistentes con sus valores. Hay un error menor en el distractor b: su explicación describe el procedimiento erróneo 10 - 15 = -5 y dividir para 5, que produce -1, no la '1 semana' que ofrece la opción; es una inconsistencia interna de redacción que no afecta la respuesta correcta ni el funcionamiento del ítem.
- Solución propia: -15 + 5x = 10 → 5x = 10 + 15 = 25 → x = 25/5 = 5 semanas. Verificación: -15 + 5(5) = -15 + 25 = 10 ✓. El desplazamiento en la recta numérica también cuadra: de -15 a +10 hay 25 unidades (15 de deuda + 10 de ahorro), y 25/5 = 5 cuotas.. Detalle: La clave marcada (a, 5 semanas) y su explicación son correctas y verificables; la pista 1 (15 + 10 = 25 unidades) y la pista 2 (sumar 15 en ambos miembros) también son coherentes, y los distractores c (25 - 5 = 20) y d (-10x = 10 → x = -1) son internamente consistentes con sus explicaciones. Sin embargo, la explicación del distractor b es internamente contradictoria: describe '10 - 15 = -5 y dividiendo luego para 5', lo que produce x = -1, no '1 semana' como afirma la opción; además ese resultado coincide con el valor del distractor d, generando cruce entre ambos diagnósticos. Es un error de redacción que no altera la clave ni el resultado principal.
- Solución propia: De -15 + 5x = 10 se obtiene 5x = 10 + 15 = 25, luego x = 5 semanas. Verificación: -15 + 5(5) = -15 + 25 = 10 ✓. La opción marcada como correcta (a) coincide con mi solución.. Detalle: El resultado principal es correcto (x = 5), así como la pista 1 (salto de 25 unidades de -15 a 10), la pista 2 (sumar 15 en ambos miembros) y los distractores c (25 - 5 = 20 ✓) y d (-15 + 5x tratado como -10x da -10x = 10 → x = -1 ✓). Sin embargo, la explicación del distractor b es internamente inconsistente: el procedimiento descrito (trasladar -15 sin cambiar el signo, dando 10 - 15 = -5 y dividiendo para 5) produce x = -1, no 1 semana; el valor listado no corresponde al error que se dice diagnosticar (SIGN_CHANGE_TRANSPOSITION_ERROR).

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución y verificación de problemas contextualizados (nivel de Bloom declarado: Aplicar)

[N4.A1] Evaluación formativa
En una cooperativa estudiantil, Carlos tiene un saldo deudor de 15 dólares, registrado como -15. Para cubrirlo y generar ahorro, abona semanalmente una cuota fija de 5 dólares. Tras x semanas, revisa su estado de cuenta y encuentra que tiene 10 dólares a su favor (+10). La situación se modela con la ecuación -15 + 5x = 10. Observa en la recta numérica el avance necesario desde el saldo deudor inicial hasta el saldo a favor final.

La recta numérica destaca el punto inicial en -15 y el punto final en 10. Una flecha de salto indica un desplazamiento positivo de 25 unidades entre ambos valores, que corresponde a la cantidad total abonada mediante cuotas de 5 dólares.

¿Cuántas semanas demoró Carlos en alcanzar el saldo de 10 dólares a favor?
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -20 a 15, marcas cada 5
    Punto «Saldo inicial (-15)» en -15 (lleno, incluido)
    Punto «Saldo final (+10)» en 10 (lleno, incluido)
    Salto «+25 necesarios» de -15 a 10
Pregunta: ¿Cuántas semanas demoró Carlos en alcanzar el saldo de 10 dólares a favor?
  a) Demoró 5 semanas. (marcada como correcta)
     Explicación: Al sumar 15 en ambos miembros se obtiene 5x = 25, y al dividir entre 5 resulta x = 5 semanas, valor que verifica la igualdad y tiene sentido en el contexto.
  b) Demoró 1 semana.
     Explicación: Se trasladó el término -15 al segundo miembro sin cambiar su signo, operando erróneamente 10 - 15 = -5 y dividiendo luego para 5.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) Demoró 20 semanas.
     Explicación: Tras obtener 5x = 25, se aplicó una resta en lugar de la operación inversa de la multiplicación, restando 5 en vez de dividir entre 5.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
  d) Demoró -1 semana.
     Explicación: Se sumaron términos no semejantes al combinar -15 con +5 para formar -10x = 10, lo que produce una cantidad negativa imposible para el tiempo transcurrido.
     Error conceptual que diagnostica: LITERAL_CONCATENATION_ERROR
Pista 1: Observa que para pasar de -15 a +10 no basta con subir 5 unidades; debes cubrir los 15 de deuda y acumular 10 a favor, es decir, 25 unidades en total.
Pista 2: Para despejar el término con la incógnita 5x en la ecuación -15 + 5x = 10, suma 15 en ambos miembros de la igualdad.
Retroalimentación (MISCONCEPTION_REMEDIATION): Identificamos que ocurrió {student_error}. Considera que {rule}.
Retroalimentación (SOCRATIC_HINT): Para comprobar el valor de {concept}, reflexiona: {guiding_question}.
```

## R020 · artefacto N2.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: Sistema 2x + y = 11 y x - y = 1. Sumando ambas ecuaciones: 3x = 12, x = 4. Reemplazando en x - y = 1: y = 3. Comprobación: 2(4) + 3 = 11 y 4 - 3 = 1. Solución: (4, 3).. Detalle: El par (4, 3), los pasos de sustitución (y = x - 1; 2x + (x - 1) = 11; 3x = 12) y la verificación son correctos, y la descripción gráfica del cruce en (4, 3) también. Hay un error en la nota de 'error frecuente': al sustituir y = x - 1 en x - y = 1 se obtiene x - (x - 1) = 1, es decir 1 = 1, no 0 = 0 como afirma el texto. La conclusión (la sustitución no aporta información nueva) es correcta, pero la igualdad que se presenta como resultado es falsa. Además, la etiqueta de la figura 'y = 1x + -1' es una notación poco limpia, aunque no altera ningún resultado.
- Solución propia: Sumando las ecuaciones 2x + y = 11 y x - y = 1 se obtiene 3x = 12, luego x = 4 e y = 4 - 1 = 3. Par (4, 3). Verificación: 2(4) + 3 = 11 y 4 - 3 = 1. Si se sustituye y = x - 1 en x - y = 1 se obtiene x - (x - 1) = 1, es decir 1 = 1 (identidad), no 0 = 0.. Detalle: La solución (4, 3), su verificación y la descripción gráfica (la recta y = -2x + 11 desciende, la recta y = x - 1 sube, y se cortan en (4, 3)) son correctas. Sin embargo, el texto afirma que sustituir y = x - 1 en x - y = 1 produce 0 = 0; el resultado correcto es 1 = 1. Es un dato numérico falso que enseña un resultado incorrecto, aunque no altera la solución del sistema.

**openrouter** lo marca con error en 2 muestra(s):
- Solución propia: De x - y = 1 despejo y = x - 1; sustituyo en 2x + y = 11: 2x + (x - 1) = 11 → 3x - 1 = 11 → 3x = 12 → x = 4; luego y = 4 - 1 = 3. Solución (4, 3). Verificación: 2(4) + 3 = 11 y 4 - 3 = 1. Las rectas y = -2x + 11 y y = x - 1 se cortan en (4, 3).. Detalle: El resultado del artefacto ((4, 3)) coincide con mi solución y la gráfica es coherente (pendientes y punto de corte correctos). Error menor: afirma que sustituir y = x - 1 dentro de la misma ecuación x - y = 1 'produce 0 = 0'; en realidad produce 1 = 1 (el punto pedagógico de que es una identidad sin información nueva sigue siendo válido). Además, la especificación de la figura usa la notación no convencional 'y = 1x + -1'.
- Solución propia: De x - y = 1 se despeja y = x - 1; sustituyendo en 2x + y = 11: 2x + (x - 1) = 11 → 3x = 12 → x = 4, y = 4 - 1 = 3. Solución (4, 3); verifica 2(4) + 3 = 11 y 4 - 3 = 1. En la gráfica, y = -2x + 11 (decreciente) y y = x - 1 (creciente) se cortan en (4, 3).. Detalle: El resultado principal y la gráfica son correctos. Hay un desliz menor en la nota de errores: se afirma que sustituir y = x - 1 en la misma ecuación x - y = 1 'produce 0 = 0', cuando en realidad produce 1 = 1 (x - (x - 1) = 1). Ambas son identidades, así que la conclusión pedagógica (cierta pero sin información nueva) se sostiene; no cambia ningún resultado. Además, la especificación de la figura escribe 'y = 1x + -1', notación interna descuidada.

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Resolución por sustitución (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Resuelve por sustitución el sistema formado por 2x + y = 11 y x - y = 1. En la gráfica se ven las dos rectas correspondientes: se cruzan en el punto que buscamos.

La recta y = -2x + 11 baja de izquierda a derecha y la recta y = x - 1 sube. Se cruzan exactamente en el punto (4, 3), que es la solución del sistema.

Elegir y despejar una incógnita: De la segunda ecuación conviene despejar y, porque su coeficiente es -1 y el despeje queda sencillo.
y = x - 1
Sustituir en la otra ecuación: Reemplazamos y por la expresión x - 1 en la primera ecuación. Así queda una sola incógnita y se usan paréntesis para no perder signos.
2x + (x - 1) = 11
Resolver la ecuación de una incógnita: Reducimos términos semejantes y despejamos x: sumamos 1 en ambos miembros y dividimos entre 3.
3x = 12, entonces x = 4
Hallar la otra incógnita: Volvemos al despeje del primer paso y reemplazamos x = 4; ahora ya tenemos el par ordenado completo.
y = 4 - 1 = 3
Verificar en las dos ecuaciones: Comprobamos que el par cumple las dos condiciones originales, no solo una.
2(4) + 3 = 11 y 4 - 3 = 1
Resultado: x = 4, y = 3; la solución es el par ordenado (4, 3).

Un error frecuente es detenerse cuando se obtiene x = 4 y responder solo ese valor: falta calcular y, porque la solución de un sistema es el par ordenado completo. Otro error es sustituir y = x - 1 dentro de la misma ecuación x - y = 1; eso produce 0 = 0, que es cierto pero no aporta información nueva. La sustitución debe hacerse siempre en la otra ecuación.

El método de sustitución sigue tres ideas: despejar una incógnita en una ecuación, reemplazarla en la otra para quedarse con una sola incógnita, y volver al despeje para encontrar el segundo valor. El paso de verificación confirma que el par ordenado cumple ambas ecuaciones.
Figura 1 del artefacto, tal como se dibuja:
  Gráfico cartesiano: eje x «x» de -1 a 8; eje y «y» de -2 a 13
    Rectas: y = -2x + 11: y = -2x + 11; y = x - 1: y = 1x + -1
Pista 1: Antes de empezar, mira qué incógnita tiene coeficiente 1 o -1: esa es la más fácil de despejar.
Pista 2: No olvides volver al despeje para encontrar el segundo valor del par ordenado.
Retroalimentación (SOCRATIC_HINT): Ya despejaste una incógnita. ¿En cuál de las dos ecuaciones debes reemplazarla para avanzar con {concept}?
Retroalimentación (CORRECT_REINFORCEMENT): Aplicaste {concept} correctamente: despejaste, sustituiste y completaste el par ordenado.

[N2.A2] Ejercicio de práctica
En una tienda, un cliente compra cuadernos y esferos. La primera condición del pedido se escribe x + y = 10 y la segunda, 3x - y = 2, donde x es el número de cuadernos y y el número de esferos. Resuelve el sistema por sustitución y elige el par ordenado que lo satisface.

¿Cuál es el par ordenado (x, y) que resuelve el sistema x + y = 10 y 3x - y = 2?
Pregunta: ¿Cuál es el par ordenado (x, y) que resuelve el sistema x + y = 10 y 3x - y = 2?
  a) (3, 7) (marcada como correcta)
     Explicación: Correcto: al despejar y = 10 - x y sustituir en la segunda ecuación, se obtiene x = 3; luego y = 10 - 3 = 7, y el par cumple ambas ecuaciones.
  b) (6, 4)
     Explicación: Al sustituir 3x - (10 - x) = 2 se reparte mal el signo negativo y se escribe 3x - 10 - x = 2, lo que lleva a 2x = 12 y a un par que no cumple la segunda ecuación.
     Error conceptual que diagnostica: SIGN_DISTRIBUTION_ERROR
  c) x = 3, y = 10
     Explicación: Se despejó x correctamente pero no se volvió al despeje para calcular y: se copió el 10 de la primera ecuación. Falta completar el par ordenado.
     Error conceptual que diagnostica: SOLVE_FOR_ONE_VARIABLE_ONLY
Pista 1: Despeja la incógnita de coeficiente 1 en la ecuación más simple y sustituye en la otra.
Pista 2: Al reemplazar y = 10 - x dentro de 3x - y, usa paréntesis para conservar el signo negativo.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}, y comprueba tu par en las dos ecuaciones antes de responder.
Retroalimentación (SOCRATIC_HINT): Piensa en {concept}: {guiding_question}
```

## R021 · artefacto N1.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: La afirmación de que el vidrio y los átomos permanecen en un sistema cerrado respecto a la materia es correcta: la Tierra no recibe ni pierde carbono de forma significativa. La afirmación temporal de que cada átomo de carbono de los músculos o de la madera del pupitre ha circulado durante millones de años entre organismos, atmósfera, océanos y rocas no se sostiene como generalización. El carbono de los tejidos blandos se renueva en años o décadas, aunque el átomo, como tal, sea muy antiguo.. Detalle: —
- Solución propia: La Tierra es prácticamente un sistema cerrado para el carbono y el oxígeno: la materia casi no entra ni sale del planeta, y los átomos solo cambian de compuesto y de lugar. Es falso generalizar que cada átomo de carbono de los músculos o de la madera del pupitre haya circulado durante millones de años. El carbono de los tejidos se renueva continuamente a partir de alimentos y del CO2 atmosférico, y los tiempos de permanencia varían mucho según el depósito (días a décadas en organismos, millones de años en rocas).. Detalle: —

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Reservorios y flujos del carbono y del oxígeno (nivel de Bloom declarado: Comprender)

[N1.A1] Analogía contextual
Imagina una ciudad aislada donde está prohibido fabricar vidrio nuevo y tirar basura fuera de sus murallas. Todas las botellas de jugo se distribuyen en envases de vidrio retornable. Cuando una persona termina su bebida, deposita la botella en un contenedor vecinal; los camiones la llevan a una planta de lavado o fundición, y la envasadora vuelve a llenarla con jugo fresco. En esta ciudad, la cantidad total de vidrio nunca cambia: solo pasa de estar en la fábrica, a estar en las mesas familiares, a estar en los centros de acopio y de vuelta a la fábrica.

Ciclo cerrado que conecta tres etapas: envasado y distribución, uso doméstico del envase y recolección para reingreso a la fábrica, mostrando que el vidrio no sale del sistema ni desaparece.

De forma análoga a las botellas de esa ciudad, los átomos de carbono y oxígeno en la Tierra forman parte de un sistema cerrado respecto a la materia. El planeta no recibe cargamentos de carbono del espacio exterior ni los expulsa fuera de la atmósfera. Cada átomo de carbono que forma tus músculos o la madera de un pupitre ha circulado durante millones de años entre organismos vivos, la atmósfera, los océanos y las rocas, transformándose químicamente pero conservándose intacto en cantidad.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (ciclo):
    [paso] Envasado y distribución
    [paso] Uso doméstico del envase
    [paso] Recolección y triturado
    «Envasado y distribución» → «Uso doméstico del envase» (Distribución)
    «Uso doméstico del envase» → «Recolección y triturado» (Desecho clasificado)
    «Recolección y triturado» → «Envasado y distribución» (Reingreso a fundición)
Pista 1: Observa que en un sistema cerrado ningún elemento desaparece: los mismos átomos cambian de lugar y combinación química.
Retroalimentación (SOCRATIC_HINT): Recuerda que en un ciclo cerrado de materia {concept}. Pregúntate: {guiding_question}.

[N1.A2] Explicación teórica
Los elementos químicos esenciales para la vida no permanecen fijos en un solo lugar. El carbono y el oxígeno viajan constantemente entre distintos depósitos terrestres impulsados por procesos biológicos, geológicos y químicos.

Un reservorio biogeoquímico es un compartimento natural del planeta donde se almacena una cantidad significativa de un elemento químico por un periodo determinado. Los cuatro reservorios primarios son la atmósfera, la hidrosfera, la litosfera y la biósfera. Un flujo biogeoquímico es la velocidad o proceso físico-químico mediante el cual el elemento se transfiere de un reservorio a otro.

En el caso del carbono y del oxígeno, los cuatro reservorios interactúan continuamente:

1. Atmósfera: Contiene dióxido de carbono y oxígeno gaseoso libre. Es un reservorio de intercambio rápido.

2. Biósfera: Formada por la masa de todos los seres vivos. Es crucial comprender que los organismos autótrofos, como árboles y algas, construyen casi toda su biomasa fijando dióxido de carbono gaseoso del aire mediante fotosíntesis, y no absorbiendo el carbono del suelo a través de sus raíces.

3. Hidrosfera: Los océanos y lagos disuelven grandes volúmenes de dióxido de carbono y oxígeno, almacenando carbonatos que emplean corales y moluscos para sus conchas.

4. Litosfera: Es el reservorio más grande y de intercambio más lento. Guarda carbono en forma de rocas calizas sedimentarias, carbón mineral y petróleo acumulados durante eras geológicas.

Muestra la transferencia del carbono desde la atmósfera hacia la biósfera por fotosíntesis, luego a la litosfera mediante restos orgánicos fósiles, y el retorno a la atmósfera a través de procesos geológicos o combustión.

En conclusión, el carbono y el oxígeno circulan entre reservorios rápidos como la atmósfera y la biósfera, y reservorios lentos como la litosfera. Este reciclaje continuo mantiene constante la disponibilidad de los elementos indispensables para la vida.
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (ciclo):
    [paso] Atmósfera (CO2 y O2)
    [paso] Biósfera (seres vivos)
    [paso] Litosfera y sedimentos
    «Atmósfera (CO2 y O2)» → «Biósfera (seres vivos)» (Fotosíntesis)
    «Biósfera (seres vivos)» → «Litosfera y sedimentos» (Fosilización y restos)
    «Litosfera y sedimentos» → «Atmósfera (CO2 y O2)» (Emisiones y combustión)
Pista 1: Recuerda que las plantas obtienen el carbono del gas atmosférico y no del suelo.
Pista 2: Distingue entre los reservorios donde el carbono se mueve en días y aquellos donde queda atrapado por millones de años.
Retroalimentación (SOCRATIC_HINT): Para comprender los reservorios, considera que {rule}. Reflexiona: {guiding_question}.
```

## R022 · artefacto N2.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 2 muestra(s):
- Solución propia: (2/3)x + 1/2 < 5/2 → (2/3)x < 2 → x < 3. Conjunto solución: todos los racionales menores que 3, es decir (-∞, 3). En la recta, círculo abierto en 3 y sombreado hacia la izquierda.. Detalle: El texto de la resolución es correcto (x < 3). Pero la figura rotula el intervalo como «x < 3»: [-1; 3), lo que afirma que el conjunto solución está acotado inferiormente en -1. Esto es falso: la solución se extiende hacia -∞, y el rango de la recta (-1 a 5) solo es un recorte visual. Además, la notación de intervalo es incorrecta para x < 3.
- Solución propia: Restando 1/2 en ambos miembros: (2/3)x < 2. Multiplicando por 3/2 (positivo, el sentido se conserva): x < 3. Conjunto solución: todos los racionales menores que 3.. Detalle: El procedimiento y el resultado x < 3 son correctos. Sin embargo, la figura rotula el conjunto como [-1; 3), notación de intervalo cerrado en -1 y acotado inferiormente, lo que contradice el texto (todos los racionales estrictamente menores que 3). Es un error de notación que presenta una forma falsa del conjunto solución, aunque no altera el resultado final. Además, la retroalimentación CORRECT_REINFORCEMENT contiene marcadores sin resolver ({concept}, {rule}).

**Nodo (tal como lo vio el juez):**

```text
Nodo N2: Resolución algebraica de inecuaciones en Q con coeficientes positivos (nivel de Bloom declarado: Aplicar)

[N2.A1] Ejemplo resuelto
Resuelve la siguiente inecuación en el conjunto de los números racionales y describe su conjunto solución: (2/3)x + 1/2 < 5/2. En la recta numérica adjunta se ilustra el intervalo resultante con su extremo abierto en 3.

La recta numérica muestra los valores enteros de -1 a 5. En el número 3 se sitúa un círculo sin rellenar que indica un extremo abierto, y hacia la izquierda se extiende el intervalo sombreado correspondiente a todos los números menores que 3.

Aislar el término con la incógnita: Restamos 1/2 en ambos miembros de la inecuación para agrupar los términos numéricos en el lado derecho.
(2/3)x < 5/2 - 1/2
Operar las fracciones del miembro derecho: Como tienen el mismo denominador, restamos directamente los numeradores: (5 - 1)/2 = 4/2 = 2.
(2/3)x < 2
Despejar la incógnita multiplicando por el inverso multiplicativo: Multiplicamos ambos miembros por 3/2. Al ser 3/2 un número racional positivo, el sentido de la desigualdad se mantiene inalterado.
x < 2 * (3/2) = 6/2 = 3
Resultado: x < 3 (todos los números racionales estrictamente menores que 3)

Un error frecuente consiste en tratar la inecuación como una ecuación ordinaria y escribir únicamente x = 3. Una inecuación no define un solo valor numérico, sino un conjunto infinito de números racionales que hacen verdadera la desigualdad.

Al resolver inecuaciones con coeficientes positivos, las propiedades aditivas y multiplicativas se aplican igual que en las ecuaciones lineales, preservando siempre la dirección de la desigualdad.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -1 a 5, marcas cada 1
    Punto «3 (no incluido)» en 3 (hueco, excluido)
    Intervalo «x < 3»: [-1; 3)
Pista 1: Resta 1/2 a ambos lados antes de despejar la fracción que acompaña a la variable.
Pista 2: Multiplicar o dividir por un número positivo nunca cambia el sentido del signo de desigualdad.
Retroalimentación (CORRECT_REINFORCEMENT): Muy bien aplicado el procedimiento para {concept}. Recuerda siempre que {rule}.

[N2.A2] Ejercicio de práctica
Resuelve la inecuación en el conjunto de los números racionales: (1/2)x + 3/4 <= 7/4. Luego, determina el conjunto solución e indica si el valor x = 2 satisface la desigualdad.

¿Cuál es el conjunto solución de la inecuación y qué ocurre con el valor x = 2?
Pregunta: ¿Cuál es el conjunto solución de la inecuación y qué ocurre con el valor x = 2?
  a) x <= 2, por lo que x = 2 sí pertenece al conjunto solución. (marcada como correcta)
     Explicación: Al restar 3/4 de ambos miembros queda (1/2)x <= 1, y al multiplicar por 2 se obtiene x <= 2. Dado que el operador es menor o igual, x = 2 es parte de la solución.
  b) La única solución es el valor exacto x = 2.
     Explicación: Se confunde la inecuación con una ecuación de solución única, ignorando que cualquier número racional menor que 2 también es solución.
     Error conceptual que diagnostica: INEQUALITY_AS_EQUATION
  c) x <= 1, por lo que x = 2 no pertenece al conjunto solución.
     Explicación: Se omite multiplicar por el denominador 2 en el paso final del despeje, dejando la expresión incompleta (1/2)x <= 1.
     Error conceptual que diagnostica: FRACTION_OPERATION_ERROR
  d) x <= 5, por lo que x = 2 sí pertenece pero el intervalo es mayor.
     Explicación: Se comete un error de signo al transponer 3/4: se sumó 7/4 + 3/4 = 10/4 = 5/2 y luego se multiplicó por 2, obteniendo 5.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
Pista 1: Comienza restando 3/4 en ambos miembros para aislar el término (1/2)x.
Pista 2: Multiplica el resultado por 2 para despejar la incógnita sin invertir el sentido de la desigualdad.
Pista 3: Observa con atención si el símbolo de desigualdad incluye o excluye el valor frontera.
Retroalimentación (MISCONCEPTION_REMEDIATION): Observamos que {student_error}. Recuerda que {rule}. {guiding_question}
Retroalimentación (SOCRATIC_HINT): Para avanzar en {concept}, reflexiona: {guiding_question}
```

## R023 · artefacto N4.A1

**Verificación determinista:** no calculable

**claude** lo marca con error en 3 muestra(s):
- Solución propia: -1/2 x + 3/4 <= 5/4; restando 3/4: -1/2 x <= 1/2; multiplicando por -2 e invirtiendo el sentido: x >= -1. Conjunto solución [-1, +inf). En la recta, punto cerrado en -1 con sombreado hacia la derecha.. Detalle: El procedimiento, el resultado x >= -1, la notación de intervalo [-1, +inf) y la descripción de la recta son correctos. Sin embargo, la Figura 1 rotula el mismo conjunto como «x ≥ -1»: [-1; 5], lo que presenta como intervalo acotado en 5 un conjunto que no lo es y contradice el texto. Además, la retroalimentación contiene variables sin resolver ({concept}, {rule}) y la figura incluye una descripción de construcción («tal como se dibuja») que no corresponde al contenido para el estudiante.
- Solución propia: -1/2 x + 3/4 <= 5/4; restando 3/4: -1/2 x <= 1/2; multiplicando por -2 e invirtiendo el sentido: x >= -1; conjunto solución [-1, +infinito), con corchete cerrado en -1.. Detalle: El resultado verbal y la notación de intervalo del texto son correctos. Sin embargo, la descripción de la Figura 1 indica 'Intervalo «x ≥ -1»: [-1; 5]', que contradice el intervalo [-1, +infinito) y enseña un conjunto solución falso (limitado en 5). El ejemplo del error frecuente (x = 0 cumple 3/4 <= 5/4 pero no x <= -1) es válido.
- Solución propia: -1/2 x + 3/4 <= 5/4 → -1/2 x <= 1/2 → x >= -1 (al multiplicar por -2 se invierte el sentido). Conjunto solución: [-1, +infinito).. Detalle: La resolución del texto es correcta (x >= -1, [-1, +infinito)), pero la etiqueta de la Figura 1 indica «Intervalo x ≥ -1: [-1; 5]», lo que presenta como solución un intervalo acotado en 5 que contradice el texto y el conjunto real. El error está en un resultado mostrado al estudiante y no solo en la presentación.

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución integral de inecuaciones en Q y graficación del conjunto solución (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejemplo resuelto
Resuelve la inecuación en el conjunto de los números racionales: -1/2 x + 3/4 <= 5/4. Luego, representa el conjunto solución en la recta numérica y exprésalo como intervalo. La recta numérica mostrada a continuación ilustra este conjunto solución a partir del valor frontera obtenido.

La recta numérica va desde -5 hasta 5 con marcas de unidad en unidad. En el número -1 se sitúa un punto cerrado que indica inclusión del valor, y a partir de este punto se extiende una franja sombreada continua hacia los valores positivos a la derecha, representando todos los números racionales mayores o iguales que -1.

Aislar el término con la incógnita: Restamos 3/4 en ambos miembros de la inecuación para dejar el término con x en el lado izquierdo.
-1/2 x <= 5/4 - 3/4
Operar las fracciones: Efectuamos la resta de fracciones con igual denominador en el miembro derecho.
-1/2 x <= 2/4 = 1/2
Multiplicar por el recíproco negativo e invertir el sentido: Multiplicamos ambos miembros por -2 para despejar x. Al multiplicar por una cantidad negativa, el sentido de la desigualdad se invierte de menor o igual (<=) a mayor o igual (>=).
x >= (1/2) * (-2)
Obtener el resultado final y notación de intervalo: Multiplicamos 1/2 por -2 para hallar el límite numérico y escribimos el conjunto en notación de intervalo con corchete cerrado en -1.
x >= -1, lo que equivale al intervalo [-1, +infinito)
Resultado: x >= -1 o en notación de intervalo [-1, +infinito)

Un error frecuente consiste en mantener el signo menor o igual al multiplicar por -2, obteniendo erróneamente x <= -1. Si probamos con x = 0, en la inecuación original tenemos 3/4 <= 5/4, lo cual es verdadero; sin embargo, 0 no cumpliría x <= -1, demostrando que olvidar invertir el signo produce un conjunto solución falso.

Para resolver inecuaciones con coeficientes racionales, se despeja la incógnita mediante sumas o restas de fracciones y, si el coeficiente de la incógnita es negativo, se invierte obligatoriamente el sentido de la desigualdad al multiplicar o dividir.
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -5 a 5, marcas cada 1
    Punto «-1» en -1 (lleno, incluido)
    Intervalo «x ≥ -1»: [-1; 5]
Pista 1: Observa qué operación necesitas aplicar para eliminar la fracción que acompaña a la incógnita y qué ocurre con el sentido de la desigualdad.
Retroalimentación (MISCONCEPTION_REMEDIATION): Para despejar correctamente la incógnita en este {concept}, recuerda que {rule}.

[N4.A2] Evaluación formativa
Resuelve la siguiente inecuación en el conjunto de los números racionales: -2/3 x + 1 > 7/3. Luego, determina su conjunto solución algebraico y cómo se representa en la recta numérica.

¿Cuál es el conjunto solución correcto de la inecuación y su correspondiente representación gráfica?
Pregunta: ¿Cuál es el conjunto solución correcto de la inecuación y su correspondiente representación gráfica?
  a) x < -2; en la recta numérica se representa con un punto abierto en -2 y una semirrecta sombreada hacia la izquierda. (marcada como correcta)
     Explicación: Correcto: al restar 1 (que equivale a 3/3) en ambos lados obtenemos 4/3. Luego, al multiplicar por -3/2 para despejar x, el sentido se invierte de mayor a menor, resultando x < -2, lo cual se grafica con punto abierto en -2 extendiéndose a la izquierda.
  b) x > -2; en la recta numérica se representa con un punto abierto en -2 y una semirrecta sombreada hacia la derecha.
     Explicación: Se despejaron los valores numéricos correctamente, pero no se invirtió el sentido de la desigualdad al dividir entre la fracción negativa -2/3.
     Error conceptual que diagnostica: INEQUALITY_SIGN_NOT_REVERSED
  c) x < -3; en la recta numérica se representa con un punto abierto en -3 y una semirrecta sombreada hacia la izquierda.
     Explicación: Se restó el número 1 directamente al numerador (7 - 1 = 6) sin convertirlo a fracción homogénea de denominador 3, generando un resultado numérico incorrecto.
     Error conceptual que diagnostica: FRACTION_OPERATION_ERROR
  d) x = -2; en la recta numérica se representa con un único punto cerrado en -2.
     Explicación: Se resolvió la inecuación como si fuera una ecuación de primer grado, devolviendo un único número en lugar de un intervalo de infinitos valores racionales que satisfacen la relación de orden.
     Error conceptual que diagnostica: SINGLE_VALUE_SOLUTION
Pista 1: Recuerda expresar el entero 1 como fracción con denominador 3 antes de restar.
Pista 2: ¿Qué ocurre con el símbolo mayor que (>) cuando multiplicas o divides toda la expresión por una cantidad negativa?
Retroalimentación (MISCONCEPTION_REMEDIATION): Has cometido el siguiente error: {student_error}. Recuerda la regla: {rule}.
```

## R024 · artefacto N4.A1

**Verificación determinista:** no coincide (ecuación -3 + x=-11: esperado -8, marcado -11)

**Nodo (tal como lo vio el juez):**

```text
Nodo N4: Resolución de problemas en contextos cotidianos y verificación (nivel de Bloom declarado: Aplicar)

[N4.A1] Ejercicio de práctica
En una estación meteorológica del páramo andino, la temperatura registrada a la medianoche fue de -3 °C. Durante la madrugada descendió varios grados hasta marcar -11 °C al amanecer. Si modelamos este cambio con la ecuación -3 + x = -11, observa la recta numérica que representa las dos temperaturas y el salto x hacia la izquierda para determinar la variación térmica producida.

La recta numérica va de -15 a 5 con marcas cada unidad. Presenta un punto en -3 rotulado como Inicio y un punto en -11 rotulado como Final, unidos por un salto rotulado x hacia la izquierda.

¿Cuál es el valor de x que resuelve la ecuación -3 + x = -11 y cómo se comprueba dicho resultado?
Figura 1 del artefacto, tal como se dibuja:
  Recta numérica de -15 a 5, marcas cada 1
    Punto «Inicio (-3)» en -3 (lleno, incluido)
    Punto «Final (-11)» en -11 (lleno, incluido)
    Salto «x» de -3 a -11
Pregunta: ¿Cuál es el valor de x que resuelve la ecuación -3 + x = -11 y cómo se comprueba dicho resultado?
  a) x = -8 °C, comprobando que -3 + (-8) = -11. (marcada como correcta)
     Explicación: Correcto. Para despejar x sumamos 3 en ambos miembros (-11 + 3 = -8). Al sustituir x por -8 en la expresión inicial, la igualdad se comprueba con exactitud.
  b) x = -14 °C, comprobando que -3 + (-14) = -11.
     Explicación: Se restó 3 en lugar de sumar el opuesto aditivo (+3), conservando erróneamente el signo negativo al despejar.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) x = 8 °C, comprobando que -3 + 8 = -11.
     Explicación: Se sumaron las magnitudes sin respetar las reglas de adición en Z: -11 + 3 da un resultado negativo, no positivo.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
  d) x = 14 °C, comprobando que -3 + 14 = -11.
     Explicación: Se ignoraron los signos negativos de las temperaturas originales al plantear el cálculo aritmético.
     Error conceptual que diagnostica: NEGATIVE_SIGN_ERROR
Pista 1: Para neutralizar el -3 en el miembro izquierdo, aplica la operación inversa sumando 3 en ambos lados.
Pista 2: Al resolver -11 + 3, recuerda conservar el signo del número con mayor valor absoluto.
Retroalimentación (SOCRATIC_HINT): Para despejar {concept}, debes aplicar la propiedad uniforme: {rule}. Pregúntate: {guiding_question}

[N4.A2] Evaluación formativa
Un comerciante inició su jornada con una deuda de 15 dólares (-15). Durante la tarde cobró 4 cuotas idénticas de igual valor c a clientes morosos, finalizando el día con un saldo favorable de 25 dólares (+25). Esta situación se modela con la ecuación lineal: 4c - 15 = 25. El diagrama esquematiza los pasos necesarios para resolver y verificar la ecuación.

Diagrama en cadena lineal de cuatro pasos: inicio con el planteamiento 4c - 15 = 25, neutralización del término independiente sumando 15, división entre el coeficiente 4, y finalización con la verificación por sustitución numérica.

¿Cuál es el valor monetario de cada cuota cobrada c y cuál es el procedimiento completo que lo verifica?
Figura 1 del artefacto, tal como se dibuja:
  Diagrama de bloques (cadena):
    [inicio] Planteamiento: 4c - 15 = 25
    [paso] Sumar 15 en ambos lados
    [paso] Dividir entre 4 ambos lados
    [fin] Verificar sustituyendo c
    «Planteamiento: 4c - 15 = 25» → «Sumar 15 en ambos lados» (Paso 1)
    «Sumar 15 en ambos lados» → «Dividir entre 4 ambos lados» (Paso 2)
    «Dividir entre 4 ambos lados» → «Verificar sustituyendo c» (Paso 3)
Pregunta: ¿Cuál es el valor monetario de cada cuota cobrada c y cuál es el procedimiento completo que lo verifica?
  a) c = 10 dólares. Al sumar 15 queda 4c = 40, luego se divide entre 4 (c = 10). Se comprueba calculando 4(10) - 15 = 40 - 15 = 25. (marcada como correcta)
     Explicación: Excelente. Neutralizaste la resta sumando 15 en ambos miembros, luego despejaste c dividiendo para 4 y confirmaste la solución por sustitución numérica directa.
  b) c = 2.5 dólares. Al restar 15 queda 4c = 10, luego se divide entre 4 (c = 2.5). Se comprueba calculando 4(2.5) + 15 = 25.
     Explicación: Error de transposición de signo: para neutralizar -15 se debe sumar 15 en el segundo miembro, no restarlo.
     Error conceptual que diagnostica: SIGN_CHANGE_TRANSPOSITION_ERROR
  c) c = 36 dólares. Al sumar 15 queda 4c = 40, luego se resta 4 (c = 36). Se comprueba calculando 4(36) - 15 = 25.
     Explicación: Error de operación inversa: el coeficiente 4 multiplica a la incógnita c, por lo que debe dividirse entre 4 y no restarse.
     Error conceptual que diagnostica: INVERSE_OPERATION_ERROR
Pista 1: Suma 15 en ambos miembros de la ecuación para dejar únicamente el término 4c a la izquierda.
Pista 2: Sustituye el valor hallado en el miembro izquierdo de la ecuación original para verificar que resulte 25.
Retroalimentación (MISCONCEPTION_REMEDIATION): Se ha detectado el siguiente error: {student_error}. Recuerda que la regla fundamental es: {rule}.
```

## R025 · artefacto N1.A1

**Verificación determinista:** no calculable

**openrouter** lo marca con error en 3 muestra(s):
- Solución propia: Para el sistema anunciado x + y = 7 y x - y = 1: sumando ambas ecuaciones, 2x = 8, luego x = 4 y y = 3; la solución es (4, 3). Para las rectas que se grafican, y = x + 1 e y = -x + 5: igualando, x + 1 = -x + 5 da x = 2 y y = 3; su intersección es (2, 3).. Detalle: La figura y la verificación no corresponden al sistema anunciado al inicio: (2, 3) no cumple x + y = 7 (da 2 + 3 = 5), y la comprobación 'en la primera, 2 + 1 = 3' solo valida y = x + 1, no x + y = 7. Lo mismo ocurre con el contraejemplo (3, 4). El texto afirma que (2, 3) 'es la única pareja de valores que cumple las dos ecuaciones', lo cual es falso para el sistema planteado en el primer párrafo; los cálculos son correctos solo para un segundo sistema que nunca se anuncia como tal.
- Solución propia: Para el sistema x + y = 7 y x - y = 1: sumando ambas ecuaciones, 2x = 8, luego x = 4 y y = 3; solución (4, 3). Las rectas correspondientes son y = -x + 7 e y = x - 1, que se cruzan en (4, 3).. Detalle: El artefacto enuncia el sistema x + y = 7 y x - y = 1, pero la gráfica muestra las rectas y = x + 1 e y = -x + 5, que se cruzan en (2, 3) y pertenecen a otro sistema. Además, la comprobación de (2, 3) y (3, 4) se hace contra esas rectas y no contra las ecuaciones enunciadas: con (2, 3), 2 + 3 = 5 ≠ 7 y 2 - 3 = -1 ≠ 1, por lo que afirmar que 'se cumple' en ambas es falso para el sistema dado. El punto de intersección mostrado ((2, 3)) contradice la solución real ((4, 3)) y se enseña una relación falsa entre el sistema y su gráfica.
- Solución propia: Para x+y=7 y x-y=1: sumando, 2x=8, x=4, y=3; la solución es (4,3). Para las rectas y=x+1 y y=-x+5: x+1=-x+5 da x=2, y=3; se cortan en (2,3).. Detalle: Los cálculos enunciados son correctos: (2,3) satisface y=x+1 (2+1=3) y y=-x+5 (-2+5=3), y (3,4) falla en la segunda (−3+5=2). Sin embargo, el texto abre con el sistema x+y=7 y x-y=1 (solución (4,3)) y luego grafica y verifica con un sistema distinto, y=x+1 y y=-x+5 (solución (2,3)), sin anunciar el cambio. Ningún resultado declarado es falso en su propio sistema, pero la incoherencia interna puede llevar a un estudiante a sustituir (2,3) en x+y=7 y x-y=1 y concluir falsamente que el texto enseña que es solución.

**Nodo (tal como lo vio el juez):**

```text
Nodo N1: Significado de la solución de un sistema 2x2 (nivel de Bloom declarado: Comprender)

[N1.A1] Explicación teórica
Un sistema de dos ecuaciones lineales con dos incógnitas, como x + y = 7 y x - y = 1, plantea dos condiciones sobre los mismos valores de x y de y. Resolverlo consiste en encontrar los valores que cumplen las dos condiciones a la vez.

La solución de un sistema 2x2 es el par ordenado (x, y) que satisface las dos ecuaciones simultáneamente. Un par que cumple solo una de ellas no es solución del sistema, aunque sí sea solución de esa ecuación.

Cada ecuación se representa como una recta en el plano: todos los puntos de la recta cumplen esa ecuación. El punto en el que se cruzan las dos rectas es el único que cumple ambas condiciones. En la gráfica se ven las rectas y = x + 1 y y = -x + 5, que se cruzan en el punto (2, 3).

La recta y = x + 1 sube de izquierda a derecha y la recta y = -x + 5 baja. Se cruzan en el punto (2, 3), que es la única pareja de valores que cumple las dos ecuaciones.

Para comprobar si un par es la solución se sustituyen sus valores en las dos ecuaciones. Con (2, 3): en la primera, 2 + 1 = 3, se cumple; en la segunda, -2 + 5 = 3, también se cumple. En cambio, con (3, 4): 3 + 1 = 4 se cumple, pero -3 + 5 = 2 no da 4, así que no es la solución del sistema. Verificar en las dos ecuaciones es parte de resolverlo.

La solución de un sistema es un par ordenado, no un valor suelto. Solo es válida si cumple las dos ecuaciones al mismo tiempo, y conviene comprobarla sustituyéndola en ambas.
Figura 1 del artefacto, tal como se dibuja:
  Gráfico cartesiano: eje x «x» de -6 a 6; eje y «y» de -6 a 12
    Rectas: y = x + 1: y = 1x + 1; y = -x + 5: y = -1x + 5
Pista 1: Comprueba el par en las dos ecuaciones, no solo en una.
Pista 2: Si un par falla en una de las dos ecuaciones, ya no puede ser la solución del sistema.
Retroalimentación (CORRECT_REINFORCEMENT): Un par ordenado es solución de {concept} solo si cumple las dos ecuaciones a la vez.
Retroalimentación (SOCRATIC_HINT): Antes de decidir, pregúntate: {guiding_question}

[N1.A2] Analogía contextual
Imagina el plano del colegio: cada lugar se ubica con dos datos, la fila y la columna. Si solo sabes que el laboratorio está en la fila 3, todavía puede estar en muchas columnas y no puedes encontrarlo. Necesitas una segunda pista, por ejemplo que esté en la columna 5. Cuando se cumplen las dos pistas a la vez, queda un único lugar: el cruce de la fila 3 con la columna 5.

Con las ecuaciones pasa lo mismo. Una ecuación por separado tiene infinitas parejas (x, y) que la cumplen, porque es una recta completa. La solución del sistema es la pareja que cumple las dos condiciones simultáneamente, igual que el cruce de la fila y la columna. Por eso, si un par cumple una ecuación pero falla la otra, no es la solución; la única pareja válida es la que satisface ambas.
Pista 1: Piensa en una sola pista de ubicación: ¿alcanza para encontrar el lugar exacto? Lo mismo ocurre con una sola ecuación.
Retroalimentación (SOCRATIC_HINT): Para que un par sea solución de {concept} debe cumplir {rule}. ¿Qué ocurre si solo cumple una parte?

[N1.A3] Evaluación formativa
Considera el sistema formado por las ecuaciones x + y = 7 y x - y = 1. Varias parejas cumplen una de las dos ecuaciones, pero solo una cumple las dos.

¿Cuál de los siguientes pares ordenados es la solución del sistema?
Pregunta: ¿Cuál de los siguientes pares ordenados es la solución del sistema?
  a) (4, 3) (marcada como correcta)
     Explicación: Correcto: 4 + 3 = 7 y 4 - 3 = 1, así que cumple las dos ecuaciones.
  b) (3, 4)
     Explicación: Invertiste el orden del par: (3, 4) cumple la primera ecuación porque 3 + 4 = 7, pero en la segunda da 3 - 4 = -1, no 1.
     Error conceptual que diagnostica: ORDERED_PAIR_ORDER_CONFUSION
  c) (6, 1)
     Explicación: Este par cumple solo la primera ecuación: 6 + 1 = 7, pero 6 - 1 = 5, no 1. Una sola ecuación no determina la solución del sistema.
     Error conceptual que diagnostica: SATISFIES_FIRST_EQUATION_ONLY
  d) (5, 4)
     Explicación: Este par cumple solo la segunda ecuación: 5 - 4 = 1, pero 5 + 4 = 9, no 7. Falta comprobarlo en la otra ecuación.
     Error conceptual que diagnostica: SATISFIES_SECOND_EQUATION_ONLY
Pista 1: Sustituye cada par en las dos ecuaciones antes de elegir.
Pista 2: Si un par falla en una ecuación, descártalo: la solución debe cumplir ambas.
Retroalimentación (MISCONCEPTION_REMEDIATION): Detectamos que {student_error}. Recuerda que {rule}.
Retroalimentación (SOCRATIC_HINT): Para reconocer la solución de {concept}, pregúntate: {guiding_question}
```
