"""
Códigos de las destrezas del currículo oficial (ADR-019, RU-D5).

El catálogo del portal usa códigos como «M.4.1.20» (Matemática) o «CN.4.1.1» (Ciencias Naturales); el RAG a veces
los antepone con «MINEDUC-». Una sola forma normalizada permite encontrar los caminos de una destreza.
"""

import re
from typing import Iterable, List, Optional

_PREFIX = re.compile(r"^MINEDUC-", re.IGNORECASE)
_CODE = re.compile(r"^[A-Z]{1,4}\.\d{1,2}\.\d{1,2}\.\d{1,3}$")


def normalize_standard_code(value: Optional[str]) -> Optional[str]:
    """Código en mayúsculas y sin prefijo; vacío → None. Lanza ValueError si no tiene la forma de una destreza."""
    if value is None:
        return None
    code = _PREFIX.sub("", value.strip()).upper()
    if not code:
        return None
    if not _CODE.match(code):
        raise ValueError(f"«{value}» no es un código de destreza del currículo (por ejemplo, M.4.1.20).")
    return code


def standard_codes_in(references: Iterable[str]) -> List[str]:
    """Códigos válidos de una lista de referencias, normalizados y sin repetir; ignora lo que no sea un código."""
    codes: List[str] = []
    for reference in references:
        try:
            code = normalize_standard_code(reference)
        except ValueError:
            continue
        if code and code not in codes:
            codes.append(code)
    return codes
