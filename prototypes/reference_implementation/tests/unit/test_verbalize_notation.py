"""
Pruebas de la verbalización de la notación antes de la síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md, AU-D4).

Verifican los 12 tipos del Anexo C, los contextos ambiguos observados en la muestra regenerada (guion de viñeta,
compuesto o resta; punto medio como viñeta o producto; unidades frente a variables), los paréntesis de una
cuenta frente a los de un comentario (reglas versión 2), las correcciones de la revisión del corpus (reglas versión
3: barra entre unidades, aclaraciones de unidades, siglas deletreadas, pares e intervalos, llaves, corchetes y
puntos suspensivos) y el determinismo.
"""

import pytest

from scripts.verbalize_notation import RULES_VERSION, verbalize


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2/3", "2 tercios"),
        ("x²", "x al cuadrado"),
        ("x < 5", "x menor que 5"),
        ("x ≥ -2", "x mayor o igual que menos 2"),
        ("-3", "menos 3"),
        ("0,75", "0 coma 75"),
        ("2 · 4", "2 por 4"),
        ("4x - 3 = 9", "4x menos 3 igual a 9"),
        ("km/h", "kilómetros por hora"),
        ("CO2", "ce o 2"),
        ("3 × 10⁸", "3 por 10 a la 8"),
        ("4(3)", "4 por, abre paréntesis, 3, cierra paréntesis"),
    ],
)
def test_annex_c_types(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1/2", "un medio"),
        ("-1/2 < 3/4", "menos un medio menor que 3 cuartos"),
        ("3/12", "3 sobre 12"),
        ("y = 3x/4 + 1/2", "y igual a 3x sobre 4 más un medio"),
        ("y = (3/4)x - 2", "y igual a, abre paréntesis, 3 cuartos, cierra paréntesis, x menos 2"),
    ],
)
def test_fractions(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("- Fuerza neta: 20 N - 5 N = 15 N", "Fuerza neta: 20 newtons menos 5 newtons igual a 15 newtons"),
        ("relación causa-efecto", "relación causa efecto"),
        ("el intervalo [−3, +∞)", "el intervalo, abre corchete, menos 3 coma más infinito, cierra paréntesis"),
        ("Z = {…, –3, –2, 0}", "Z igual a, abre llave, puntos suspensivos, menos 3, menos 2, 0, cierra llave"),
        (
            "(-1)(6) y 3(x - 2) = 2x",
            "abre paréntesis, menos 1, cierra paréntesis, por, abre paréntesis, 6, cierra paréntesis, y 3 por, "
            "abre paréntesis, x menos 2, cierra paréntesis, igual a 2x",
        ),
    ],
)
def test_minus_versus_bullet_and_compound(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("· Paso 1: Comprobar", "Paso 1: Comprobar"),
        ("F_neta = m · a.", "F neta igual a m por a."),
        (
            "10·(1/5) = 2 y a·c = b·c",
            "10 por, abre paréntesis, un quinto, cierra paréntesis, "
            "igual a 2 y a por c igual a b por c",
        ),
        ("3 cuadernos · Total", "3 cuadernos, Total"),
    ],
)
def test_middle_dot_is_product_only_between_operands(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("7,8 g/cm³", "7 coma 8 gramos por centímetro cúbico"),
        ("0,0013 g/mL", "0 coma 0 0 13 gramos por mililitro"),
        ("a 6 m/s² hacia", "a 6 metros por segundo al cuadrado hacia"),
        ("1 kg y 1 L = 1000 mL", "1 kilogramo y 1 litro igual a 1000 mililitros"),
        ("marcó -3 °C", "marcó menos 3 grados Celsius"),
        ("el cociente m/V", "el cociente m sobre V"),
        ("3s + 4 y 2g + 4c = 80", "3s más 4 y 2g más 4c igual a 80"),
        ("13 USD o $8", "13 dólares o 8 dólares"),
    ],
)
def test_units_only_after_numbers_or_unambiguous(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("H2O y O₂", "hache 2 o y o 2"),
        ("a₁b₂ − a₂b₁", "a 1 b 2 menos a 2 b 1"),
        ("F1 y F2", "efe 1 y efe 2"),
        ("M4 y Paso", "M4 y Paso"),
    ],
)
def test_formulas_and_subscripts(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Es DOS veces el ADN y los CFC", "Es dos veces el a de ene y los ce efe ce"),
        ("(M.4.1.10, M.4.1.20)", "(eme punto 4 punto 1 punto 10, eme punto 4 punto 1 punto 20)"),
        ("en el siglo XIX", "en el siglo 19"),
        ("pendiente -1.5", "pendiente menos 1 punto 5"),
        ("x ÷ 3 = 15 ÷ 3 → x = 5.", "x entre 3 igual a 15 entre 3, entonces, x igual a 5."),
        ("17 ÷ 2 ≈ 8,5", "17 entre 2 es aproximadamente 8 coma 5"),
        ("5 + x ≠ 5x", "5 más x distinto de 5x"),
        ("x <= -3 y x >= 4", "x menor o igual que menos 3 y x mayor o igual que 4"),
    ],
)
def test_other_signs_and_emphasis(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        # Un solo término: también se lee «abre paréntesis… cierra paréntesis» (reglas versión 3).
        (
            "(2)(-3) = -6",
            "abre paréntesis, 2, cierra paréntesis, por, abre paréntesis, menos 3, cierra paréntesis, "
            "igual a menos 6",
        ),
        (
            "(3/4)(-9/2)",
            "abre paréntesis, 3 cuartos, cierra paréntesis, por, abre paréntesis, menos 9 medios, "
            "cierra paréntesis",
        ),
        # Una operación dentro: «abre paréntesis… cierra paréntesis», sin coma suelta al final.
        ("5(x + 2)", "5 por, abre paréntesis, x más 2, cierra paréntesis"),
        ("4(x + 2 - y/2)", "4 por, abre paréntesis, x más 2 menos y sobre 2, cierra paréntesis"),
        ("2(x + 5) = 16", "2 por, abre paréntesis, x más 5, cierra paréntesis, igual a 16"),
        ("Resuelve 3(x - 2).", "Resuelve 3 por, abre paréntesis, x menos 2, cierra paréntesis."),
        (
            "(x + 2)(x - 3)",
            "abre paréntesis, x más 2, cierra paréntesis, por, abre paréntesis, x menos 3, cierra paréntesis",
        ),
        # El paréntesis tras un espacio es un comentario y no cambia, aunque lleve una cuenta.
        ("Paso 2 (x = 7)", "Paso 2 (x igual a 7)"),
        ("la suma (multiplicación) es", "la suma (multiplicación) es"),
        # Pegados a una letra (funciones o producto con una letra): no cambian.
        ("mcm(2, 5, 10)", "mcm(2, 5, 10)"),
        ("a(b + c)", "a(b más c)"),
        ("f(x) = 2x", "f(x) igual a 2x"),
    ],
)
def test_implicit_product_parentheses(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        # Junto a un signo o con una letra pegada después: forman parte de una cuenta (reglas versión 3).
        ("x = -15 ÷ (-3) = 5", "x igual a menos 15 entre, abre paréntesis, menos 3, cierra paréntesis, igual a 5"),
        ("-(-6) = 6", "menos, abre paréntesis, menos 6, cierra paréntesis, igual a 6"),
        ("8 + (-10)", "8 más, abre paréntesis, menos 10, cierra paréntesis"),
        ("3x + (2x + 1) = 11", "3x más, abre paréntesis, 2x más 1, cierra paréntesis, igual a 11"),
        (
            "(4/3)(3/4)x = x",
            "abre paréntesis, 4 tercios, cierra paréntesis, por, "
            "abre paréntesis, 3 cuartos, cierra paréntesis, x igual a x",
        ),
        ("(3 + 5) · 2 = 16", "abre paréntesis, 3 más 5, cierra paréntesis, por 2 igual a 16"),
        ("(10 : 5) · 2", "abre paréntesis, 10: 5, cierra paréntesis, por 2"),
        (
            "x = (11·(-1) - 1·1)/(-2)",
            "x igual a, abre paréntesis, 11 por, abre paréntesis, menos 1, cierra paréntesis, menos 1 por 1, "
            "cierra paréntesis, sobre, abre paréntesis, menos 2, cierra paréntesis",
        ),
        # Tras una palabra o con palabras dentro: comentario, no cambia.
        ("Reemplazamos y por (2x + 1)", "Reemplazamos y por (2x más 1)"),
        ("17 ÷ 2 (redondeando)", "17 entre 2 (redondeando)"),
        ("En (1): 5 = 2(2) + 1", "En (1): 5 igual a 2 por, abre paréntesis, 2, cierra paréntesis, más 1"),
    ],
)
def test_parentheses_of_an_expression(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "(3, 4) no es (4, 3)",
            "abre paréntesis, 3 coma 4, cierra paréntesis, no es, abre paréntesis, 4 coma 3, "
            "cierra paréntesis",
        ),
        ("un par ordenado (x, y).", "un par ordenado, abre paréntesis, x coma y, cierra paréntesis."),
        ("Solución: (2, 4).", "Solución: abre paréntesis, 2 coma 4, cierra paréntesis."),
        ("(−∞, a]", "abre paréntesis, menos infinito coma a, cierra corchete"),
        # Una función o una lista de términos no es un par.
        ("mcm(2, 4)", "mcm(2, 4)"),
        ("sin signo (3x, 2n)", "sin signo (3x, 2n)"),
    ],
)
def test_ordered_pairs_and_intervals(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("se escribe S = { }.", "se escribe S igual a, abre llave, cierra llave."),
        ("S = {4}", "S igual a, abre llave, 4, cierra llave"),
        (
            "[ menos albedo ] [ deshielo ]",
            "abre corchete, menos albedo, cierra corchete, abre corchete, deshielo, "
            "cierra corchete",
        ),
        ("la forma 'Si ... entonces'", "la forma 'Si puntos suspensivos entonces'"),
    ],
)
def test_braces_brackets_and_ellipsis(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("El tanque se llena a razón de 15 L/min.", "El tanque se llena a razón de 15 litros por minuto."),
        ("1 g/mL y 2 mL/s", "1 gramo por mililitro y 2 mililitros por segundo"),
        ("5 m³/s en 5 min", "5 metros cúbicos por segundo en 5 minutos"),
        # Sin cifra antes, la barra entre letras es una fracción: m/V es masa sobre volumen.
        ("ρ = m/V", "ρ igual a m sobre V"),
        # La abreviatura que repite una unidad ya escrita se quita.
        ("en gramos (g) o kilogramos (kg)", "en gramos o kilogramos"),
        ("en centímetros cúbicos (cm³) o litros (L)", "en centímetros cúbicos o litros"),
        ("en partes por millón (ppm)", "en partes por millón"),
        ("masa (g) y volumen (mL o cm³)", "masa (g) y volumen (mililitros o centímetros cúbicos)"),
    ],
)
def test_unit_ratios_and_glosses(text, expected):
    assert verbalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Una disolución es ácida cuando su pH < 7.", "Una disolución es ácida cuando su pe hache menor que 7."),
        ("sube 37 ppm", "sube 37 pe pe eme"),
        ("el ATP y los rayos UV", "el a te pe y los rayos u uve"),
        ("la ONU y el ARN", "la ONU y el a erre ene"),
    ],
)
def test_spelled_acronyms(text, expected):
    assert verbalize(text) == expected


def test_plain_prose_and_lists_are_unchanged():
    text = "Primero, ordena los datos: 1, 2 y 3.\nLuego, ¿qué observas?"
    assert verbalize(text) == text


def test_is_deterministic_and_versioned():
    text = "Si 2x - 5 ≤ 3, entonces x ≤ 4 (M.4.1.10)."
    assert verbalize(text) == verbalize(text)
    assert RULES_VERSION == "3"
