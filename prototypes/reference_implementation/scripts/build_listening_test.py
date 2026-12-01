#!/usr/bin/env python3
"""
Arma el instrumento de la prueba de escucha (AUDIO_SYNTHESIS_PROTOCOL.md §6.4 y Anexo B; prerrequisito ``AR7``).
Sin llamadas a modelos ni síntesis de audio; solo biblioteca estándar.

Dos subcomandos, cada uno escribe en un directorio nuevo:

- ``plan``: lee el corpus congelado y la lista de configuraciones; elige los 24 ítems de la §6.4 (los objetivos
  de posición impar aportan su ``L1`` y los de posición par su ``L2``, más los 12 ``C``); asigna a cada fragmento
  un código aleatorio de 4 caracteres; ordena los fragmentos de cada evaluador con la semilla más su índice y los
  reparte en sesiones de 25 min de audio como máximo, con la duración estimada por la tasa de habla supuesta.
  Escribe ``privado/clave.csv`` (código → configuración e ítem; no se abre hasta terminar todas las sesiones),
  ``sesiones/<evaluador>_s<k>.csv`` (formulario vacío), ``INSTRUCCIONES.md`` y ``manifest.json``.
- ``stage``: con el audio de cada configuración (``audio/<ítem>_r1.wav`` y el ``MANIFEST.csv`` de su corrida),
  verifica el SHA-256 de cada WAV, lo normaliza a un mismo nivel RMS (decisión 6 de ``PLAN-listening-test.md``;
  aproximación, no la medición de nivel activo de ITU-T P.56) y lo copia como ``<código>.wav`` en la carpeta de su
  sesión; agrega los 3 fragmentos de práctica a cada sesión y rehace el reparto con la duración real, sin cambiar
  el orden ni los códigos.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_listening_test.py plan \
        --corpus ../../data/results/audio_corpus_congelado_2026-11-04/corpus_congelado.json \
        --configurations N,D0-realme7,D1,D2 --output-dir ../../data/results/listening_test_<fecha>

    ../../.venv/bin/python scripts/build_listening_test.py stage \
        --plan-dir ../../data/results/listening_test_<fecha> \
        --run N=../../data/results/audio_synthesis_<fecha>/N --run D0-realme7=... \
        --practice p1.wav p2.wav p3.wav --output-dir <carpeta local fuera de git>
"""

from __future__ import annotations

import argparse
import array
import csv
import json
import math
import random
import re
import sys
import wave
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_audio_corpus import _sha256_bytes, _sha256_file, _write_text  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

RATERS = ("evaluador_1", "evaluador_2")
DEFAULT_SEED = 20261104
DEFAULT_WORDS_PER_MINUTE = 150.0  # supuesto de la §6.2; la tasa real sale del humo (AR6)
MAX_SESSION_SECONDS = 25 * 60
PRACTICE_FRAGMENTS = 3
REPETITION = 1  # §4, punto 3: en N y D2 se usa la repetición 1
TARGET_RMS_DBFS = -26.0
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L
CODE_LENGTH = 4
CONFIGURATION = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")

QUALITY_QUESTION = "¿Cómo califica la calidad global de la voz en este fragmento?"
COMPREHENSION_QUESTION = (
    "¿Con qué facilidad seguiría un estudiante de 12 a 15 años esta explicación solo escuchándola, sin leer el texto?"
)
LABELS = {5: "Excelente", 4: "Buena", 3: "Regular", 2: "Mediocre", 1: "Mala"}
ANCHORS = {
    "calidad": {
        1: "Mala: voz muy artificial, cortes o ruidos que molestan.",
        3: "Regular: se entiende, con artificialidad o defectos evidentes.",
        5: "Excelente: voz natural, sin defectos audibles.",
    },
    "comprension": {
        1: "Un estudiante de 12–15 años no seguiría la explicación sin leer el texto.",
        3: "La seguiría con esfuerzo: ritmo, pausas o pronunciación poco ajustados.",
        5: "La seguiría sin esfuerzo: ritmo, pausas y pronunciación adecuados.",
    },
}
FORM_HEADER = ["codigo", "calidad", "comprension", "nota"]
KEY_HEADER = ["codigo", "evaluador", "sesion", "orden", "configuracion", "item_id", "categoria", "repeticion", "duracion_s"]


class ListeningTestError(ValueError):
    """La entrada no permite armar el instrumento."""


# --------------------------------------------------------------------------------------------------- plan


def select_items(corpus: dict[str, Any]) -> list[dict[str, Any]]:
    """Los 24 ítems de la §6.4: L1 de los objetivos impares, L2 de los pares (orden del corpus) y los 12 C."""
    by_category: dict[str, list[dict[str, Any]]] = {}
    for item in corpus["items"]:
        by_category.setdefault(item["category"], []).append(item)
    l1, l2, short = by_category.get("L1", []), by_category.get("L2", []), by_category.get("C", [])
    if not (len(l1) == len(l2) == len(short) == 12):
        raise ListeningTestError("El corpus debe tener 12 ítems L1, 12 L2 y 12 C.")
    long_items = []
    for position, (first, second) in enumerate(zip(l1, l2), start=1):
        if first.get("objective_id") != second.get("objective_id"):
            raise ListeningTestError(f"{first['item_id']} y {second['item_id']} no son del mismo objetivo.")
        long_items.append(first if position % 2 == 1 else second)
    return long_items + short


def parse_configurations(value: str) -> list[str]:
    configurations = [part.strip() for part in value.split(",") if part.strip()]
    if not configurations:
        raise ListeningTestError("Indique al menos una configuración.")
    if len(set(configurations)) != len(configurations):
        raise ListeningTestError("Hay configuraciones repetidas.")
    invalid = [name for name in configurations if not CONFIGURATION.fullmatch(name)]
    if invalid:
        raise ListeningTestError(f"Nombres de configuración inválidos: {', '.join(invalid)}.")
    return configurations


def estimated_seconds(item: dict[str, Any], words_per_minute: float) -> float:
    return round(item["verbalized_words"] / words_per_minute * 60, 1)


def _codes(count: int, rng: random.Random) -> list[str]:
    if count > len(CODE_ALPHABET) ** CODE_LENGTH:
        raise ListeningTestError("Hay más fragmentos que códigos posibles.")
    codes: list[str] = []
    seen: set[str] = set()
    while len(codes) < count:
        code = "".join(rng.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if code not in seen:
            seen.add(code)
            codes.append(code)
    return codes


def split_sessions(durations: list[float], max_seconds: float) -> list[int]:
    """Número de sesión (desde 1) de cada fragmento, en orden, sin pasar el tope de audio por sesión."""
    sessions: list[int] = []
    session, used = 1, 0.0
    for duration in durations:
        if duration > max_seconds:
            raise ListeningTestError(f"Un fragmento de {duration} s supera el tope de {max_seconds} s por sesión.")
        if used + duration > max_seconds:
            session, used = session + 1, 0.0
        sessions.append(session)
        used += duration
    return sessions


def build_plan(
    corpus: dict[str, Any],
    configurations: list[str],
    seed: int = DEFAULT_SEED,
    words_per_minute: float = DEFAULT_WORDS_PER_MINUTE,
    max_session_seconds: float = MAX_SESSION_SECONDS,
) -> list[dict[str, Any]]:
    """Filas de la clave: un fragmento por evaluador, configuración e ítem, en el orden de escucha de cada uno."""
    items = select_items(corpus)
    codes = iter(_codes(len(RATERS) * len(configurations) * len(items), random.Random(seed)))
    rows: list[dict[str, Any]] = []
    for index, rater in enumerate(RATERS, start=1):
        fragments = [
            {
                "codigo": next(codes),
                "evaluador": rater,
                "configuracion": configuration,
                "item_id": item["item_id"],
                "categoria": item["category"],
                "repeticion": REPETITION,
                "duracion_s": estimated_seconds(item, words_per_minute),
            }
            for configuration in configurations
            for item in items
        ]
        random.Random(seed + index).shuffle(fragments)
        for order, (fragment, session) in enumerate(
            zip(fragments, split_sessions([f["duracion_s"] for f in fragments], max_session_seconds)), start=1
        ):
            rows.append({**fragment, "sesion": session, "orden": order})
    return rows


def _instructions(sessions: dict[str, int], practice: bool) -> str:
    lines = [
        "# Prueba de escucha — instrucciones",
        "",
        "Prueba de la §6.4 de `thesis/AUDIO_SYNTHESIS_PROTOCOL.md`. Cada fragmento es la lectura en voz alta de un",
        "texto del corpus. Usted no sabe qué voz lo produjo; no intente averiguarlo.",
        "",
        "## Antes de empezar",
        "",
        "- Use siempre el mismo audífono y el mismo volumen del equipo, en un lugar silencioso. Anote el audífono y el",
        "  volumen en la primera fila de `nota` de cada sesión.",
        "- No abra la carpeta `privado/` ni las hojas del otro evaluador hasta que los dos terminen todas las sesiones.",
        "- Haga una sesión por vez, con una pausa entre sesiones. Puede repetir la escucha de un fragmento.",
        "",
        "## En cada sesión",
        "",
    ]
    if practice:
        lines += [
            f"1. Escuche los {PRACTICE_FRAGMENTS} fragmentos de práctica (`practica_<n>.wav`). No se puntúan: sirven para",
            "   fijar la escala.",
            "2. Escuche los fragmentos en el orden del formulario (`<código>.wav`).",
        ]
    else:
        lines += ["1. Escuche los fragmentos en el orden del formulario."]
    lines += [
        "3. Para cada fragmento, puntúe en la misma escucha las dos escalas, con un número entero del 1 al 5:",
        f"   - `calidad`: {QUALITY_QUESTION}",
        f"   - `comprension`: {COMPREHENSION_QUESTION}",
        "4. Use `nota` para un defecto puntual (un corte, una palabra mal leída). No deje celdas de puntuación vacías.",
        "",
        "## Escala (1–5)",
        "",
        "| Puntuación | Etiqueta | Calidad global | Facilidad de comprensión |",
        "| ---: | :--- | :--- | :--- |",
    ]
    for score in (5, 4, 3, 2, 1):
        quality = ANCHORS["calidad"].get(score, "Intermedia entre los descriptores adyacentes.")
        comprehension = ANCHORS["comprension"].get(score, "Intermedia entre los descriptores adyacentes.")
        lines.append(f"| {score} | {LABELS[score]} | {quality} | {comprehension} |")
    lines += ["", "## Sesiones", ""]
    lines += [f"- `{rater}`: {count} sesiones." for rater, count in sessions.items()]
    return "\n".join(lines) + "\n"


def _write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def _session_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {rater: max((row["sesion"] for row in rows if row["evaluador"] == rater), default=0) for rater in RATERS}


def _write_instrument(output_dir: Path, rows: list[dict[str, Any]], practice: bool) -> None:
    _write_csv(output_dir / "privado" / "clave.csv", KEY_HEADER, [[row[key] for key in KEY_HEADER] for row in rows])
    for rater in RATERS:
        own = [row for row in rows if row["evaluador"] == rater]
        for session in sorted({row["sesion"] for row in own}):
            _write_csv(
                output_dir / "sesiones" / f"{rater}_s{session}.csv",
                FORM_HEADER,
                [[row["codigo"], "", "", ""] for row in own if row["sesion"] == session],
            )
    _write_text(output_dir / "INSTRUCCIONES.md", _instructions(_session_counts(rows), practice))


def _record(rows: list[dict[str, Any]], configurations: list[str]) -> dict[str, Any]:
    """Datos que el manuscrito debe informar (hallazgos de audio, recomendación 8; decisión 10 del plan)."""
    return {
        "raters": len(RATERS),
        "fragments_per_rater": {rater: sum(1 for row in rows if row["evaluador"] == rater) for rater in RATERS},
        "fragments_per_configuration_and_rater": {
            configuration: sum(1 for row in rows if row["configuracion"] == configuration) // len(RATERS)
            for configuration in configurations
        },
        "sessions": _session_counts(rows),
        "scale": "ACR de 5 puntos (ITU-T P.800, Anexo B), incrementos de 1",
        "labels": {str(score): label for score, label in LABELS.items()},
        "anchors": {name: {str(k): v for k, v in anchors.items()} for name, anchors in ANCHORS.items()},
        "questions": {"calidad": QUALITY_QUESTION, "comprension": COMPREHENSION_QUESTION},
        "blinding": "parcial: códigos aleatorios, pero las voces se distinguen al oído (§6.4)",
        "headphones_and_volume": "lo anota cada evaluador en su formulario",
    }


def _outputs(output_dir: Path) -> dict[str, str]:
    return {
        path.relative_to(output_dir).as_posix(): _sha256_file(path)
        for path in sorted(output_dir.rglob("*"))
        if path.is_file() and path.name != "manifest.json"
    }


def write_plan(
    corpus_path: Path,
    configurations: list[str],
    output_dir: Path,
    seed: int = DEFAULT_SEED,
    words_per_minute: float = DEFAULT_WORDS_PER_MINUTE,
) -> dict[str, Any]:
    if output_dir.exists():
        raise ListeningTestError(f"Ya existe {output_dir}; use un directorio nuevo.")
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    rows = build_plan(corpus, configurations, seed, words_per_minute)
    code = _git_state()
    _write_instrument(output_dir, rows, practice=True)
    manifest = {
        "stage": "plan",
        "built_at": _now(),
        "code": code,
        "script": {"path": "scripts/build_listening_test.py", "sha256": _sha256_file(Path(__file__))},
        "corpus": {
            "path": corpus_path.as_posix(),
            "sha256": _sha256_file(corpus_path),
            "rules_version": corpus.get("rules_version"),
        },
        "seed": seed,
        "configurations": configurations,
        "items": [item["item_id"] for item in select_items(corpus)],
        "durations": f"estimadas a {words_per_minute} palabras por minuto (supuesto); stage usa la duración real",
        "max_session_seconds": MAX_SESSION_SECONDS,
        "record": _record(rows, configurations),
        "outputs": _outputs(output_dir),
    }
    _write_text(output_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


# --------------------------------------------------------------------------------------------------- stage


def read_wav(path: Path) -> tuple[wave._wave_params, array.array]:
    """Muestras PCM de 16 bits de un WAV; otros formatos no se aceptan."""
    with wave.open(str(path), "rb") as handle:
        params = handle.getparams()
        if params.sampwidth != 2 or params.comptype != "NONE":
            raise ListeningTestError(f"{path.name}: se espera PCM de 16 bits y tiene {params.sampwidth * 8} bits.")
        samples = array.array("h")
        samples.frombytes(handle.readframes(params.nframes))
    if sys.byteorder == "big":
        samples.byteswap()
    return params, samples


def rms_dbfs(samples: array.array) -> float:
    if not samples:
        return float("-inf")
    rms = math.sqrt(sum(value * value for value in samples) / len(samples))
    return 20 * math.log10(rms / 32768) if rms else float("-inf")


def normalize(samples: array.array, target_dbfs: float = TARGET_RMS_DBFS) -> tuple[array.array, dict[str, Any]]:
    """Ganancia lineal hasta el nivel RMS objetivo, limitada para que el pico no recorte."""
    level = rms_dbfs(samples)
    if level == float("-inf"):
        raise ListeningTestError("El audio está en silencio; no se puede normalizar.")
    gain = 10 ** ((target_dbfs - level) / 20)
    peak = max(abs(value) for value in samples)
    limited = peak * gain > 32767
    if limited:
        gain = 32767 / peak
    scaled = array.array("h", (max(-32768, min(32767, round(value * gain))) for value in samples))
    return scaled, {
        "rms_dbfs_before": round(level, 2),
        "rms_dbfs_after": round(rms_dbfs(scaled), 2),
        "gain_db": round(20 * math.log10(gain), 2),
        "limited_by_peak": limited,
    }


def write_wav(path: Path, params: wave._wave_params, samples: array.array) -> None:
    data = array.array("h", samples)
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(params.nchannels)
        handle.setsampwidth(2)
        handle.setframerate(params.framerate)
        handle.writeframes(data.tobytes())


def read_run_manifest(run_dir: Path) -> dict[str, dict[str, str]]:
    path = run_dir / "MANIFEST.csv"
    if not path.exists():
        raise ListeningTestError(f"{run_dir}: falta MANIFEST.csv.")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["file"]: row for row in csv.DictReader(handle)}


def parse_runs(values: list[str]) -> dict[str, Path]:
    runs: dict[str, Path] = {}
    for value in values:
        name, sep, path = value.partition("=")
        if not sep or not name or not path:
            raise ListeningTestError(f"--run espera CONFIGURACIÓN=DIRECTORIO y recibió {value!r}.")
        if name in runs:
            raise ListeningTestError(f"--run repite la configuración {name}.")
        runs[name] = Path(path)
    return runs


def _verified_audio(run_dir: Path, entries: dict[str, dict[str, str]], item_id: str) -> Path:
    name = f"audio/{item_id}_r{REPETITION}.wav"
    entry = entries.get(name)
    if entry is None:
        raise ListeningTestError(f"{run_dir}: MANIFEST.csv no tiene {name}.")
    path = run_dir / name
    if not path.exists():
        raise ListeningTestError(f"{run_dir}: falta {name}.")
    if _sha256_bytes(path.read_bytes()) != entry["sha256"]:
        raise ListeningTestError(f"{run_dir}: {name} no coincide con su SHA-256 de MANIFEST.csv.")
    return path


def stage(
    plan_dir: Path,
    runs: dict[str, Path],
    practice: list[Path],
    output_dir: Path,
    max_session_seconds: float = MAX_SESSION_SECONDS,
) -> dict[str, Any]:
    if output_dir.exists():
        raise ListeningTestError(f"Ya existe {output_dir}; use un directorio nuevo.")
    plan_manifest = json.loads((plan_dir / "manifest.json").read_text(encoding="utf-8"))
    configurations = plan_manifest["configurations"]
    if set(runs) != set(configurations):
        raise ListeningTestError(
            f"--run debe cubrir exactamente las configuraciones del plan: {', '.join(configurations)}."
        )
    if len(practice) != PRACTICE_FRAGMENTS:
        raise ListeningTestError(f"Se esperan {PRACTICE_FRAGMENTS} fragmentos de práctica.")
    with (plan_dir / "privado" / "clave.csv").open(encoding="utf-8-sig", newline="") as handle:
        key = list(csv.DictReader(handle))
    entries = {name: read_run_manifest(path) for name, path in runs.items()}

    # Se verifica y normaliza todo antes de escribir, para no dejar un instrumento a medias.
    staged: list[tuple[dict[str, Any], wave._wave_params, array.array, dict[str, Any]]] = []
    cache: dict[tuple[str, str], tuple[wave._wave_params, array.array, dict[str, Any]]] = {}
    for row in key:
        source_key = (row["configuracion"], row["item_id"])  # los dos evaluadores escuchan el mismo archivo
        if source_key not in cache:
            source = _verified_audio(runs[row["configuracion"]], entries[row["configuracion"]], row["item_id"])
            params, samples = read_wav(source)
            scaled, level = normalize(samples)
            level["source_sha256"] = _sha256_bytes(source.read_bytes())
            cache[source_key] = (params, scaled, level)
        params, scaled, level = cache[source_key]
        duration = round(params.nframes / params.framerate, 3)
        staged.append(({**row, "duracion_s": duration}, params, scaled, dict(level)))
    practice_audio = []
    for path in practice:
        params, samples = read_wav(path)
        scaled, level = normalize(samples)
        practice_audio.append((params, scaled, {**level, "source_sha256": _sha256_bytes(path.read_bytes())}))

    rows: list[dict[str, Any]] = []
    for rater in RATERS:
        own = sorted((entry for entry in staged if entry[0]["evaluador"] == rater), key=lambda e: int(e[0]["orden"]))
        sessions = split_sessions([entry[0]["duracion_s"] for entry in own], max_session_seconds)
        for (row, _, _, _), session in zip(own, sessions):
            row["sesion"] = session
            rows.append(row)
    code = _git_state()
    _write_instrument(output_dir, rows, practice=True)
    levels: dict[str, dict[str, Any]] = {}
    for row, params, scaled, level in staged:
        folder = output_dir / "sesiones" / f"{row['evaluador']}_s{row['sesion']}"
        folder.mkdir(parents=True, exist_ok=True)
        write_wav(folder / f"{row['codigo']}.wav", params, scaled)
        levels[row["codigo"]] = level
    for folder in sorted({output_dir / "sesiones" / f"{row['evaluador']}_s{row['sesion']}" for row in rows}):
        for number, (params, scaled, _) in enumerate(practice_audio, start=1):
            write_wav(folder / f"practica_{number}.wav", params, scaled)
    manifest = {
        "stage": "stage",
        "built_at": _now(),
        "code": code,
        "script": {"path": "scripts/build_listening_test.py", "sha256": _sha256_file(Path(__file__))},
        "plan": {"path": plan_dir.as_posix(), "manifest_sha256": _sha256_file(plan_dir / "manifest.json")},
        "runs": {
            name: {"path": path.as_posix(), "manifest_csv_sha256": _sha256_file(path / "MANIFEST.csv")}
            for name, path in runs.items()
        },
        "normalization": {
            "method": "ganancia lineal al nivel RMS objetivo, limitada por el pico; aproximación, no ITU-T P.56",
            "target_rms_dbfs": TARGET_RMS_DBFS,
            "fragments": levels,
            "practice": [level for _, _, level in practice_audio],
        },
        "max_session_seconds": max_session_seconds,
        "record": _record(rows, configurations),
        "outputs": _outputs(output_dir),
    }
    _write_text(output_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


# --------------------------------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Lista, códigos, sesiones y formularios, sin audio.")
    plan.add_argument("--corpus", type=Path, required=True, help="corpus_congelado.json (o corpus.json).")
    plan.add_argument("--configurations", required=True, help="Configuraciones separadas por comas: N,D0-realme7,D1,D2.")
    plan.add_argument("--seed", type=int, default=DEFAULT_SEED)
    plan.add_argument("--words-per-minute", type=float, default=DEFAULT_WORDS_PER_MINUTE)
    plan.add_argument("--output-dir", type=Path, required=True)
    staging = commands.add_parser("stage", help="Audio verificado y normalizado en la carpeta de cada sesión.")
    staging.add_argument("--plan-dir", type=Path, required=True)
    staging.add_argument("--run", action="append", default=[], help="CONFIGURACIÓN=DIRECTORIO de la corrida.")
    staging.add_argument("--practice", type=Path, nargs="+", required=True, help="Los 3 WAV de práctica.")
    staging.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command == "plan":
            manifest = write_plan(
                args.corpus, parse_configurations(args.configurations), args.output_dir, args.seed, args.words_per_minute
            )
        else:
            manifest = stage(args.plan_dir, parse_runs(args.run), args.practice, args.output_dir)
    except ListeningTestError as exc:
        print(exc, file=sys.stderr)
        return 1
    record = manifest["record"]
    print(f"Instrumento ({manifest['stage']}) en {args.output_dir}: {record['fragments_per_rater']} fragmentos, sesiones {record['sessions']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
