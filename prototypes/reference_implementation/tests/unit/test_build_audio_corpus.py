"""
Pruebas de la construcción del corpus de síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md §2.4 y §6.1; AR2).

Verifican la regla de selección determinista (primer artefacto de cada tipo en el orden de los nodos), la
validación de los 24 ítems de notación, que las hojas de lecturas N no muestran el texto verbalizado, los SHA-256,
la reproducibilidad byte a byte y que no se sobrescribe un directorio existente. Sin llamadas a modelos.
"""

import csv
import hashlib
import json

import pytest

from scripts.build_audio_corpus import (
    NOTATION_TYPES,
    RATERS,
    CorpusError,
    build_corpus,
    load_notation_items,
    select_sample_items,
    write_corpus,
)
from scripts.verbalize_notation import RULES_VERSION


def _artifact(artifact_id, artifact_type, text, hints=None):
    return {
        "artifact_id": artifact_id,
        "artifact_type": artifact_type,
        "content_payload": {"text_content": text, "hints": hints or []},
        "origin": "AI_GENERATED",
    }


def _bundle(index):
    return {
        "bundle_id": f"b{index}",
        "version": "1.0.0",
        "curriculum_metadata": {"subject": "MATHEMATICS" if index <= 6 else "NATURAL_SCIENCES"},
        "nodes": [
            {
                "node_id": "node_01",
                "artifacts": [
                    _artifact("a1", "CONTEXTUAL_ANALOGY", "Analogía."),
                    _artifact("a2", "PRACTICE_EXERCISE", "Resuelve.", [f"Pista {index}: 2/3 de x.", "Segunda pista."]),
                ],
            },
            {
                "node_id": "node_02",
                "artifacts": [
                    _artifact("a3", "THEORETICAL_EXPLANATION", f"Explicación {index}: x ≥ -2."),
                    _artifact("a4", "WORKED_EXAMPLE", f"Ejemplo {index}: 4x - 3 = 9."),
                ],
            },
            {
                "node_id": "node_03",
                "artifacts": [_artifact("a5", "THEORETICAL_EXPLANATION", "Otra explicación que no se elige.")],
            },
        ],
        "edges": [],
    }


@pytest.fixture
def sample_dir(tmp_path):
    root = tmp_path / "sample"
    for index in range(1, 13):
        run = root / f"objetivo-{index:02d}" / "run_1"
        run.mkdir(parents=True)
        (run / "bundle_skeleton_first.json").write_text(json.dumps(_bundle(index), ensure_ascii=False), encoding="utf-8")
    return root


def _notation_entries():
    entries = []
    for index, name in enumerate(NOTATION_TYPES * 2, start=1):
        entries.append({"item_id": f"N{index:02d}", "type": name, "subject": "MATHEMATICS", "text": f"Ítem {index}: 3/4"})
    return entries


@pytest.fixture
def notation_path(tmp_path):
    path = tmp_path / "notation_items.json"
    path.write_text(json.dumps({"version": "prueba-1", "items": _notation_entries()}, ensure_ascii=False), encoding="utf-8")
    return path


def test_selection_takes_first_artifact_of_each_type_in_node_order(sample_dir):
    items = select_sample_items(sample_dir)
    assert [item["category"] for item in items] == ["L1"] * 12 + ["L2"] * 12 + ["C"] * 12
    first_l1 = items[0]
    assert first_l1["item_id"] == "L1-01"
    assert first_l1["objective_id"] == "objetivo-01"
    assert first_l1["text"] == "Explicación 1: x ≥ -2."
    assert first_l1["source"]["node_id"] == "node_02"
    assert first_l1["source"]["artifact_id"] == "a3"
    hint = next(item for item in items if item["item_id"] == "C-12")
    assert hint["text"] == "Pista 12: 2/3 de x."
    assert hint["source"]["field"] == "hints[0]"
    assert hint["subject"] == "NATURAL_SCIENCES"


def test_selection_requires_twelve_paths(sample_dir):
    next(sample_dir.glob("objetivo-01/run_1/*.json")).unlink()
    with pytest.raises(CorpusError, match="Se esperaban 12"):
        select_sample_items(sample_dir)


def test_selection_fails_when_a_path_lacks_a_category(sample_dir):
    path = sample_dir / "objetivo-03" / "run_1" / "bundle_skeleton_first.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    for node in bundle["nodes"]:
        node["artifacts"] = [a for a in node["artifacts"] if a["artifact_type"] != "WORKED_EXAMPLE"]
    path.write_text(json.dumps(bundle), encoding="utf-8")
    with pytest.raises(CorpusError, match="objetivo-03: no tiene ningún artefacto WORKED_EXAMPLE"):
        select_sample_items(sample_dir)


def test_selection_fails_without_hints(sample_dir):
    path = sample_dir / "objetivo-05" / "run_1" / "bundle_skeleton_first.json"
    bundle = json.loads(path.read_text(encoding="utf-8"))
    bundle["nodes"][0]["artifacts"][1]["content_payload"]["hints"] = []
    path.write_text(json.dumps(bundle), encoding="utf-8")
    with pytest.raises(CorpusError, match="objetivo-05: el primer PRACTICE_EXERCISE no tiene hints"):
        select_sample_items(sample_dir)


def test_notation_items_are_sorted_and_typed(notation_path):
    version, items = load_notation_items(notation_path)
    assert version == "prueba-1"
    assert [item["item_id"] for item in items] == [f"N{i:02d}" for i in range(1, 25)]
    assert {item["category"] for item in items} == {"N"}


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda e: e.pop(), "tiene 1 ítems y se esperan 2"),
        (lambda e: e[1].update(item_id="N01"), "N01: identificador repetido"),
        (lambda e: e[0].update(item_id="X1"), "debe tener la forma N01–N24"),
        (lambda e: e[0].update(type="Raíz"), "tipo desconocido 'Raíz'"),
        (lambda e: e[0].update(subject="HISTORY"), "'subject' debe ser"),
        (lambda e: e[0].update(text="  "), "N01: 'text' vacío"),
    ],
)
def test_notation_items_validation(tmp_path, mutate, message):
    entries = _notation_entries()
    mutate(entries)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"version": "v", "items": entries}, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(CorpusError, match=message):
        load_notation_items(path)


def test_notation_items_require_version(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"items": _notation_entries()}), encoding="utf-8")
    with pytest.raises(CorpusError, match="'version'"):
        load_notation_items(path)


def test_corpus_has_sixty_verbalized_items_with_hashes(sample_dir, notation_path):
    corpus = build_corpus(sample_dir, notation_path)
    assert corpus["rules_version"] == RULES_VERSION
    assert len(corpus["items"]) == 60
    example = next(item for item in corpus["items"] if item["item_id"] == "L2-01")
    assert example["verbalized"] == "Ejemplo 1: 4x menos 3 igual a 9."
    assert example["text_sha256"] == hashlib.sha256(example["text"].encode("utf-8")).hexdigest()
    assert example["verbalized_sha256"] == hashlib.sha256(example["verbalized"].encode("utf-8")).hexdigest()
    assert example["words"] == 7 and example["verbalized_words"] == 8


def test_written_corpus_and_sheets(sample_dir, notation_path, tmp_path):
    corpus = build_corpus(sample_dir, notation_path)
    out = tmp_path / "corpus"
    manifest = write_corpus(corpus, out, {"notation_items": notation_path})
    assert manifest["counts"] == {"L1": 12, "L2": 12, "C": 12, "N": 24}
    assert manifest["verbalizer"]["rules_version"] == RULES_VERSION
    for rater in RATERS:
        with (out / "hojas" / f"lecturas_N_{rater}.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))
        assert rows[0] == ["item_id", "texto", "lectura_esperada", "nota"]
        assert len(rows) == 25
        # La hoja N no muestra el texto verbalizado: la lectura no debe partir de las reglas.
        assert all("tres cuartos" not in cell and "3 cuartos" not in cell for row in rows for cell in row)
        with (out / "hojas" / f"revision_LC_{rater}.csv").open(encoding="utf-8-sig", newline="") as handle:
            assert len(list(csv.reader(handle))) == 37
    booklet = (out / "hojas" / "revision_LC.md").read_text(encoding="utf-8")
    assert "4x menos 3 igual a 9" in booklet and "N01" not in booklet
    on_disk = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.name != "manifest.json"}
    assert set(manifest["outputs"]) == on_disk
    assert manifest["outputs"]["corpus.json"] == hashlib.sha256((out / "corpus.json").read_bytes()).hexdigest()


def test_build_is_reproducible(sample_dir, notation_path, tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    write_corpus(build_corpus(sample_dir, notation_path), first, {})
    write_corpus(build_corpus(sample_dir, notation_path), second, {})
    assert (first / "corpus.json").read_bytes() == (second / "corpus.json").read_bytes()


def test_file_hashes_do_not_depend_on_line_endings(sample_dir):
    # En Windows, git entrega los archivos de texto con CRLF; el SHA-256 debe coincidir con el de Linux.
    path = sample_dir / "objetivo-01" / "run_1" / "bundle_skeleton_first.json"
    lf = json.dumps(_bundle(1), ensure_ascii=False, indent=2).encode("utf-8")
    path.write_bytes(lf)
    with_lf = select_sample_items(sample_dir)[0]["source"]["file_sha256"]
    path.write_bytes(lf.replace(b"\n", b"\r\n"))
    with_crlf = select_sample_items(sample_dir)[0]["source"]["file_sha256"]
    assert with_lf == with_crlf == hashlib.sha256(lf).hexdigest()


def test_outputs_are_written_with_lf(sample_dir, notation_path, tmp_path):
    out = tmp_path / "corpus"
    write_corpus(build_corpus(sample_dir, notation_path), out, {})
    for path in out.rglob("*"):
        if path.is_file():
            assert b"\r" not in path.read_bytes(), path.name


def test_refuses_existing_output_dir(sample_dir, notation_path, tmp_path):
    out = tmp_path / "existe"
    out.mkdir()
    with pytest.raises(CorpusError, match="Ya existe"):
        write_corpus(build_corpus(sample_dir, notation_path), out, {})
