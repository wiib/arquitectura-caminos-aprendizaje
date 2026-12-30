"""EXPLORATORIO — cuántas veces se relee el prompt de sistema en una corrida T1-H con 1 o 2 espacios de caché.

En llama.cpp el puente nativo guarda el bloque de sistema ya procesado (llama_jni.cpp). Hasta la rama
feature/slm-cache-motivo tenía un solo espacio: en T1-H se alternan la instrucción del comentario y la del respaldo
T1, y cada cambio obligaba a releer la otra. Este script recorre las filas de un CSV del banco en orden, deduce qué
instrucción usó cada llamada al SLM (warm-up y respaldo T1: la de T1; comentario: la del comentario; sin SLM: ninguna)
y cuenta las relecturas con una caché LRU de N espacios. Con las filas medidas (tokens_prefijo_cache, ttft_ms) compara
el TTFT de los turnos de comentario con y sin caché.

No llama al modelo ni escribe archivos. Solo biblioteca estándar.

Uso: python tools/simular_cache_sistema.py <edge_bench_banco_*.csv>
"""
import csv
import statistics
import sys
from pathlib import Path


def instruccion(fila: dict) -> str | None:
    if fila.get("es_warmup", "").lower() == "true":
        return "T1"
    modo = fila.get("modo_t1", "")
    if modo == "T1-H_sin_slm":
        return None
    return "comentario" if modo == "T1-H_comentario" else "T1"


def relecturas(secuencia: list[str], espacios: int) -> list[bool]:
    """Para cada llamada, True si su instrucción no estaba en la caché LRU de [espacios] entradas."""
    cache: list[str] = []
    fallos = []
    for s in secuencia:
        fallos.append(s not in cache)
        if s in cache:
            cache.remove(s)
        cache.insert(0, s)
        del cache[espacios:]
    return fallos


def main(ruta: Path) -> None:
    filas = list(csv.DictReader(ruta.open(encoding="utf-8")))
    llamadas = [(f, i) for f in filas if (i := instruccion(f)) is not None]
    secuencia = [i for _, i in llamadas]
    print(f"{ruta.name}: {len(llamadas)} llamadas al SLM ({secuencia.count('comentario')} de comentario)")
    for n in (1, 2):
        fallos = relecturas(secuencia, n)
        com = sum(f for f, (_, i) in zip(fallos, llamadas) if i == "comentario")
        print(f"  {n} espacio(s): {sum(fallos)} relecturas del sistema, {com} en turnos de comentario")
    con = [int(f["ttft_ms"]) for f, i in llamadas if i == "comentario" and f.get("tokens_prefijo_cache") not in ("", "0")]
    sin = [int(f["ttft_ms"]) for f, i in llamadas if i == "comentario" and f.get("tokens_prefijo_cache") == "0"]
    if con and sin:
        print(f"  TTFT medido del comentario: con caché mediana {statistics.median(con) / 1000:.1f} s (n={len(con)}), "
              f"sin caché {statistics.median(sin) / 1000:.1f} s (n={len(sin)})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
