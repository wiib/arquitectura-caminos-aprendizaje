#!/usr/bin/env python3
"""
Verbaliza la notación STEM de un texto en español antes de sintetizarlo a voz (AUDIO_SYNTHESIS_PROTOCOL.md,
``AU-D4`` y Anexo D). Sin llamadas a modelos ni dependencias externas. Lo importa el servicio al empaquetar
para derivar ``speech_text`` (ADR-014 §9) y lo expone la CLI ``scripts/verbalize_notation.py``.

Convierte los signos en palabras con reglas fijas y ordenadas: ``4x - 3 = 9`` → ``4x menos 3 igual a 9``,
``2/3`` → ``2 tercios``, ``x²`` → ``x al cuadrado``, ``CO2`` → ``ce o 2``. Las cifras se dejan como cifras: los
motores de voz las leen. La misma entrada produce siempre la misma salida; ``RULES_VERSION`` cambia con
cualquier cambio de reglas y se registra en cada corrida.

Las reglas salen de los contextos observados en los 12 caminos de la muestra regenerada
(``data/results/regenerated_sample_2026-10-26``) y de la revisión del corpus de audio (reglas versión 3). Límites
conocidos: la ``y`` variable se lee igual que la conjunción, ``→`` se lee siempre «entonces» y una sigla que no esté
en ``SPELLED_ACRONYMS`` ni en ``ACRONYMS`` se lee como palabra.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/verbalize_notation.py "x ≥ -2"
"""

from __future__ import annotations

import re

RULES_VERSION = "3"

# Marca interna de una multiplicación implícita con paréntesis; se reemplaza por «por» en la regla 8.
_PRODUCT = ""

LETTER_NAMES = {
    "A": "a", "B": "be", "C": "ce", "D": "de", "E": "e", "F": "efe", "G": "ge", "H": "hache", "I": "i",
    "J": "jota", "K": "ka", "L": "ele", "M": "eme", "N": "ene", "O": "o", "P": "pe", "Q": "cu", "R": "erre",
    "S": "ese", "T": "te", "U": "u", "V": "uve", "W": "uve doble", "X": "equis", "Y": "ye", "Z": "zeta",
}

# Símbolos de los elementos que pueden aparecer en las fórmulas de 8.º a 10.º.
ELEMENTS = {
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K",
    "Ca", "Fe", "Cu", "Zn", "Ag", "Au", "Hg", "Pb", "I", "Br", "Mn",
}

# Siglas que se deletrean con el nombre de cada letra (ADN → a de ene).
SPELLED_ACRONYMS = {"ADN", "ARN", "ATP", "CFC", "UV", "ppm", "pH"}

# Siglas que se leen como palabra y se dejan como están; cualquier otra palabra en mayúsculas se pasa a minúsculas
# (énfasis).
ACRONYMS = {"ONU"}

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}

# Fracciones numéricas: denominador → (singular, plural).
DENOMINATORS = {
    2: ("medio", "medios"), 3: ("tercio", "tercios"), 4: ("cuarto", "cuartos"), 5: ("quinto", "quintos"),
    6: ("sexto", "sextos"), 7: ("séptimo", "séptimos"), 8: ("octavo", "octavos"), 9: ("noveno", "novenos"),
    10: ("décimo", "décimos"),
}

# Unidades compuestas, de la más larga a la más corta: (forma escrita, singular, plural).
COMPOUND_UNITS = [
    ("kg·m/s²", "kilogramo metro por segundo al cuadrado", "kilogramo metro por segundo al cuadrado"),
    ("m/s²", "metro por segundo al cuadrado", "metros por segundo al cuadrado"),
    ("g/cm³", "gramo por centímetro cúbico", "gramos por centímetro cúbico"),
    ("kg/m³", "kilogramo por metro cúbico", "kilogramos por metro cúbico"),
    ("g/mL", "gramo por mililitro", "gramos por mililitro"),
    ("km/h", "kilómetro por hora", "kilómetros por hora"),
    ("m/s", "metro por segundo", "metros por segundo"),
    ("N/kg", "newton por kilogramo", "newtons por kilogramo"),
    ("cm³", "centímetro cúbico", "centímetros cúbicos"),
    ("cm²", "centímetro cuadrado", "centímetros cuadrados"),
    ("m³", "metro cúbico", "metros cúbicos"),
    ("m²", "metro cuadrado", "metros cuadrados"),
]

# Unidades de varias letras: no coinciden con palabras del español y se expanden en cualquier posición.
WORD_UNITS = {
    "kg": ("kilogramo", "kilogramos"), "cm": ("centímetro", "centímetros"), "km": ("kilómetro", "kilómetros"),
    "mm": ("milímetro", "milímetros"), "mL": ("mililitro", "mililitros"),
}

# Unidades de una letra (y min): solo tras una cifra y un espacio, porque solas suelen ser variables (m, g, s).
LETTER_UNITS = {
    "min": ("minuto", "minutos"), "m": ("metro", "metros"), "g": ("gramo", "gramos"), "N": ("newton", "newtons"),
    "s": ("segundo", "segundos"), "h": ("hora", "horas"), "L": ("litro", "litros"),
}

# Unidades simples, de la más larga a la más corta, para la barra entre unidades y las aclaraciones.
SIMPLE_UNITS = dict(
    sorted(
        (
            {written: (singular, plural) for written, singular, plural in COMPOUND_UNITS if "/" not in written}
            | WORD_UNITS
            | LETTER_UNITS
        ).items(),
        key=lambda item: -len(item[0]),
    )
)

# Abreviaturas que aclaran, entre paréntesis, una unidad ya escrita: «kilogramos (kg)» → «kilogramos».
GLOSSES = SIMPLE_UNITS | {"ppm": ("parte por millón", "partes por millón")}

OPERATORS = [
    ("<=", " menor o igual que "), (">=", " mayor o igual que "),
    ("≤", " menor o igual que "), ("≥", " mayor o igual que "), ("≠", " distinto de "), ("≈", " es aproximadamente "),
    ("±", " más o menos "), ("<", " menor que "), (">", " mayor que "), ("=", " igual a "), ("+", " más "),
    ("×", " por "), ("÷", " entre "), ("∞", " infinito "), ("Δ", " delta "), ("√", " raíz cuadrada de "),
    ("π", " pi "), ("%", " por ciento "),
]

# Palabras que las reglas 2–8 escriben dentro de una cuenta; un paréntesis con otras palabras es un comentario.
MATH_WORDS = {word for pair in DENOMINATORS.values() for word in pair} | {
    "un", "sobre", "coma", "punto", "al", "cuadrado", "cubo", "la", "abre", "cierra", "paréntesis", "corchete",
}

# Signo de operación o relación junto a un paréntesis que forma parte de una cuenta.
SIGN = r"[+\-−–=·×÷<>≤≥≠≈±]"

# Elemento de un par ordenado o de un intervalo: número (decimal ya verbalizado), letra sola o infinito.
PAIR_ITEM = r"[-−–+]?(?:\d+(?: (?:coma|punto)(?: \d+)+)?|[^\W\d_]|∞)"

SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
NUMBER = r"(?<![\w,.])(-?\d+(?:[.,]\d+)?)"


def _unit(number: str | None, singular: str, plural: str) -> str:
    return singular if number in ("1", "-1") else plural


def _with_number(number: str | None, singular: str, plural: str) -> str:
    return (f"{number} " if number else "") + _unit(number, singular, plural)


def _unit_ratio(m: re.Match) -> str:
    """Barra entre dos unidades tras una cifra: 15 L/min → 15 litros por minuto."""
    number, numerator, denominator, power = m.group(1), m.group(2), m.group(3), m.group(4)
    if denominator + power in SIMPLE_UNITS:
        denominator, power = denominator + power, ""
    per = SIMPLE_UNITS[denominator][0] + {"²": " al cuadrado", "³": " al cubo", "": ""}[power]
    return f"{_with_number(number, *SIMPLE_UNITS[numerator])} por {per}"


def _units(text: str) -> str:
    for written, (singular, plural) in GLOSSES.items():
        text = re.sub(
            r"(?i:\b(" + re.escape(plural) + "|" + re.escape(singular) + r"))\s*\(\s*" + re.escape(written) + r"\s*\)",
            r"\1",
            text,
        )
    units = "|".join(re.escape(written) for written in SIMPLE_UNITS)
    text = re.sub(NUMBER + r"\s?(" + units + r")/(" + units + r")([²³]?)(?![\w²³])", _unit_ratio, text)
    for written, singular, plural in COMPOUND_UNITS:
        text = re.sub(
            r"(?:" + NUMBER + r"\s?)?(?<![A-Za-z])" + re.escape(written) + r"(?![\w²³])",
            lambda m, s=singular, p=plural: _with_number(m.group(1), s, p),
            text,
        )
    text = re.sub(
        r"(?:" + NUMBER + r"\s?)?\b(" + "|".join(WORD_UNITS) + r")\b",
        lambda m: _with_number(m.group(1), *WORD_UNITS[m.group(2)]),
        text,
    )
    text = re.sub(
        NUMBER + r" (" + "|".join(LETTER_UNITS) + r")(?![\w/(])",
        lambda m: _with_number(m.group(1), *LETTER_UNITS[m.group(2)]),
        text,
    )
    text = re.sub(r"(?:" + NUMBER + r"\s?)?°C", lambda m: _with_number(m.group(1), "grado Celsius", "grados Celsius"), text)
    text = text.replace("°", " grados")
    text = re.sub(r"\$\s?(\d[\d.,]*|_+)", r"\1 dólares", text)
    return re.sub(r"\bUSD\b", "dólares", text)


def _formula(m: re.Match) -> str:
    token = m.group(0)
    if not re.search(r"[0-9₀-₉]", token):
        return token
    parts = re.findall(r"([A-Z][a-z]?)([0-9₀-₉]*)", token)
    if not all(symbol in ELEMENTS for symbol, _ in parts):
        return token
    words = []
    for symbol, count in parts:
        words.extend(LETTER_NAMES[ch.upper()] for ch in symbol)
        if count:
            words.append(count.translate(SUBSCRIPTS))
    return " ".join(words)


def _fraction(m: re.Match) -> str:
    numerator, denominator = int(m.group(1)), int(m.group(2))
    if denominator not in DENOMINATORS:
        return f"{numerator} sobre {denominator}"
    singular, plural = DENOMINATORS[denominator]
    return f"un {singular}" if numerator == 1 else f"{numerator} {plural}"


def _decimal(m: re.Match) -> str:
    whole, separator, decimals = m.group(1), m.group(2), m.group(3)
    digits = decimals.lstrip("0")
    spoken = ["0"] * (len(decimals) - len(digits)) + ([digits] if digits else [])
    return f"{whole} {'coma' if separator == ',' else 'punto'} {' '.join(spoken)}"


def _superscript(m: re.Match) -> str:
    power = m.group(0).translate(SUPERSCRIPTS)
    if power == "2":
        return " al cuadrado"
    if power == "3":
        return " al cubo"
    return " a la " + (f"menos {power[1:]}" if power.startswith("-") else power)


def _roman(m: re.Match) -> str:
    values = [ROMAN[ch] for ch in m.group(2)]
    total = sum(-v if i + 1 < len(values) and v < values[i + 1] else v for i, v in enumerate(values))
    return f"{m.group(1)}{total}"


def _is_operand(text: str, index: int, step: int) -> bool:
    """Indica si junto al punto medio hay un operando: cifra, paréntesis, potencia o variable de una letra."""
    while 0 <= index < len(text) and text[index] in " \t":
        index += step
    if not 0 <= index < len(text):
        return False
    ch = text[index]
    if ch.isdigit() or ch in (")²³" if step < 0 else "(-−"):
        return True
    neighbour = index + step
    return ch.isalpha() and not (0 <= neighbour < len(text) and text[neighbour].isalpha())


def _is_math(content: str) -> bool:
    """Indica si el contenido de un paréntesis es solo notación: sin palabras salvo las que escriben las reglas 2–8."""
    return all(word in MATH_WORDS for word in re.findall(r"[^\W\d_]{2,}", content))


def _product_parenthesis(m: re.Match) -> str:
    """Paréntesis de una cuenta: se lee «abre paréntesis… cierra paréntesis», aunque tenga un solo término."""
    before, after = m.string[: m.start()], m.string[m.end():]
    product = before.endswith(_PRODUCT) or after.startswith(_PRODUCT)
    beside_sign = bool(re.search(SIGN + r"\s*$|\ssobre\s*$", before) or re.match(r"\s*" + SIGN, after))
    letter_after = bool(re.match(r"[^\W\d_]", after))
    content = m.group(1).strip()
    if re.search(r"[^\W\d_]$", before) or not (product or ((beside_sign or letter_after) and _is_math(content))):
        return m.group(0)
    return f", abre paréntesis, {content}, cierra paréntesis, "


def _pair(m: re.Match) -> str:
    """Par ordenado o intervalo: (3, 4) → abre paréntesis, 3 coma 4, cierra paréntesis."""
    opening = "abre paréntesis" if m.group(1) == "(" else "abre corchete"
    closing = "cierra paréntesis" if m.group(4) == ")" else "cierra corchete"
    return f", {opening}, {m.group(2)} coma {m.group(3)}, {closing}, "


def _middle_dot(m: re.Match) -> str:
    product = _is_operand(m.string, m.start() - 1, -1) and _is_operand(m.string, m.end(), 1)
    return " por " if product else ", "


def verbalize(text: str) -> str:
    """Devuelve el texto con la notación escrita como palabras, aplicando las reglas en orden fijo."""
    # 1. Viñetas al inicio de línea y marcas de lista.
    text = re.sub(r"(?m)^[ \t]*[-•·✔✓*][ \t]+", "", text)
    text = re.sub(r"[•✔✓]", "", text)
    # 2. Códigos curriculares (M.4.1.10 → eme punto 4 punto 1 punto 10) y siglos en números romanos.
    text = re.sub(
        r"\b([A-Z])\.(\d+(?:\.\d+)+)\b",
        lambda m: LETTER_NAMES[m.group(1)] + " punto " + " punto ".join(m.group(2).split(".")),
        text,
    )
    text = re.sub(r"(\b[Ss]iglo )([IVXLC]+)\b", _roman, text)
    # 3. Unidades, temperatura y monedas.
    text = _units(text)
    # 4. Fórmulas químicas: al menos una cifra y solo símbolos de elementos (CO2 → ce o 2).
    text = re.sub(r"\b(?:[A-Z][a-z]?[0-9₀-₉]*)+\b", _formula, text)
    # 5. Fracciones numéricas y barra restante.
    text = re.sub(r"(?<![\d,.])(\d+)\s?/\s?(\d+)(?![\d,.]\d)", _fraction, text)
    text = text.replace("y/o", "y o")
    text = re.sub(r"\s?/\s?", " sobre ", text)
    # 6. Superíndices y subíndices.
    text = re.sub(r"⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+", _superscript, text)
    text = re.sub(r"[₀-₉]+", lambda m: " " + m.group(0).translate(SUBSCRIPTS) + " ", text)
    # 7. Decimales con coma o con punto.
    text = re.sub(r"(\d+)([,.])(\d+)", _decimal, text)
    # 8. Pares ordenados e intervalos: (3, 4) y [a, +∞). Después, los paréntesis de una cuenta: pegados a una cifra
    # o a otro paréntesis (multiplicación implícita: 4(3), (-1)(6)), junto a un signo (÷ (-3), 3x + (2x + 1)) o con
    # una letra pegada después ((3/4)x). Se leen «abre paréntesis… cierra paréntesis», aunque tengan un solo término.
    # El punto medio junto a un paréntesis es un producto. Los paréntesis de un comentario y los pegados a una letra
    # (funciones: mcm(2, 4), f(x)) no cambian.
    text = re.sub(
        r"(?<![^\W\d_])([(\[])\s*(" + PAIR_ITEM + r")\s*,\s+(" + PAIR_ITEM + r")\s*([)\]])", _pair, text
    )
    text = re.sub(r"\s*·\s*(?=\()|(?<=\))\s*·\s*", _PRODUCT, text)
    text = re.sub(r"(?<=[\d)])\(", _PRODUCT + "(", text)
    previous = None
    while previous != text:  # de adentro hacia afuera, para los paréntesis anidados
        previous, text = text, re.sub(r"\(([^()]*)\)", _product_parenthesis, text)
    text = text.replace(_PRODUCT, " por ")
    text = re.sub(r"\)(?=[^\W\d_])", ") ", text)
    # 9. Punto medio: producto entre operandos; en otro lugar, pausa.
    text = re.sub(r"\s*·\s*", _middle_dot, text)
    # 10. Operadores y relaciones.
    for sign, words in OPERATORS:
        text = text.replace(sign, words)
    # 11. Menos: el signo − y la raya corta ante una cifra (–3); el guion entre dos palabras es un compuesto
    # (causa-efecto).
    text = re.sub(r"−|–(?=\d)", " menos ", text)
    text = re.sub(r"(?<=[^\W\d_]{2})-(?=[^\W\d_]{2})", " ", text)
    text = text.replace("-", " menos ")
    # 12. Flechas, rayas, guiones bajos, llaves, corchetes y puntos suspensivos.
    text = text.replace("→", ", entonces, ").replace("↔", " equivale a ").replace("←", ", ")
    for sign, words in (("{", "abre llave"), ("}", "cierra llave"), ("[", "abre corchete"), ("]", "cierra corchete")):
        text = text.replace(sign, f", {words}, ")
    text = re.sub(r"…|\.{3}", " puntos suspensivos ", text)
    text = re.sub(r"[—–|]", ", ", text)
    text = re.sub(r"_{2,}", " espacio en blanco ", text)
    text = text.replace("_", " ")
    # 13. Siglas deletreadas (ADN → a de ene) y mayúsculas de énfasis (DOS → dos), salvo las siglas que se leen
    # como palabra.
    text = re.sub(
        r"\b(" + "|".join(sorted(SPELLED_ACRONYMS, key=len, reverse=True)) + r")\b",
        lambda m: " ".join(LETTER_NAMES[ch.upper()] for ch in m.group(0)),
        text,
    )
    text = re.sub(
        r"\b[A-ZÁÉÍÓÚÑ]{2,}\b",
        lambda m: m.group(0) if m.group(0) in ACRONYMS else m.group(0).lower(),
        text,
    )
    # 14. Espacios y pausas repetidas.
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"[ \t]+([,.;:)\]])", r"\1", text)
    text = re.sub(r"([(\[¿¡])[ \t]+", r"\1", text)
    text = re.sub(r",(\s*,)+", ",", text)
    text = re.sub(r",\s*([.;:?!])", r"\1", text)
    text = re.sub(r"([.;:?!])[ \t]*,", r"\1", text)
    text = re.sub(r"(?m)^[ \t]*,[ \t]*|[ \t]*,[ \t]*$", "", text)
    return "\n".join(line.strip() for line in text.split("\n"))
