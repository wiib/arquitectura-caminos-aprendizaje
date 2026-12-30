"""
Pruebas del congelamiento del corpus de síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md §2.4 y §6.1; cierre de AR2).

Verifican la lectura esperada de cada categoría, que la verificación cubra exactamente los ítems cuyo texto
verbalizado cambió, que cada corrección acordada haya cambiado el texto, la comprobación del SHA-256 de
``corpus.json``, la reproducibilidad byte a byte y que no se sobrescribe un directorio existente. Sin modelos.
"""

import csv
import hashlib
import json

import pytest

from scripts.freeze_audio_corpus import (
    FreezeError,
    build_frozen,
    changed_items,
    load_corpus,
    main,
    word_totals,
    write_frozen,
)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _item(item_id, category, text, verbalized):
    item = {
        "item_id": item_id,
        "category": category,
        "subject": "MATHEMATICS",
        "source": {"file": "x.json", "field": "text"},
        "text": text,
        "text_sha256": _sha(text),
        "verbalized": verbalized,
        "verbalized_sha256": _sha(verbalized),
        "words": len(text.split()),
        "verbalized_words": len(verbalized.split()),
    }
    if category == "N":
        item["notation_type"] = "Fracción con barra"
    else:
        item["objective_id"] = "obj-1"
    return item


def _corpus(rules, items):
    return {"protocol": "thesis/AUDIO_SYNTHESIS_PROTOCOL.md", "rules_version": rules, "notation_items_version": "1", "items": items}


def _reviewed():
    return _corpus(
        "2",
        [
            _item("L1-01", "L1", "Se mide en kilogramos (kg).", "Se mide en kilogramos (kilogramos)."),
            _item("C-01", "C", "Suma 2 + 3.", "Suma 2 más 3."),
            _item("N01", "N", "Gastó 3/5.", "Gastó 3 quintos."),
            _item("N02", "N", "Mide 15 L/min.", "Mide 15 litros sobre minuto."),
        ],
    )


def _current():
    return _corpus(
        "3",
        [
            _item("L1-01", "L1", "Se mide en kilogramos (kg).", "Se mide en kilogramos."),
            _item("C-01", "C", "Suma 2 + 3.", "Suma 2 más 3."),
            _item("N01", "N", "Gastó 3/5.", "Gastó 3 quintos."),
            _item("N02", "N", "Mide 15 L/min.", "Mide 15 litros por minuto."),
        ],
    )


def _consensus_n():
    return {
        "N01": {"item_id": "N01", "lectura_acordada": "Gastó 3 quintos.", "estado": "coinciden"},
        "N02": {"item_id": "N02", "lectura_acordada": "Mide 15 litros por minuto.", "estado": "acordado"},
    }


def _consensus_lc():
    return {
        "L1-01": {"item_id": "L1-01", "decision": "corregir", "correccion_acordada": "«kilogramos (kg)» → «kilogramos»."},
        "C-01": {"item_id": "C-01", "decision": "aceptado", "correccion_acordada": ""},
    }


def _verification():
    return {
        "L1-01": {"item_id": "L1-01", "decision": "acordado", "motivo": "Se acepta con un límite conocido."},
        "N02": {"item_id": "N02", "decision": "coinciden", "motivo": "Los dos confirman."},
    }


def test_expected_reading_by_category_and_review_trail():
    frozen = build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), _verification())
    items = {item["item_id"]: item for item in frozen["items"]}

    assert frozen["rules_version"] == "3"
    assert frozen["verified_changes"] == ["L1-01", "N02"]
    assert items["N02"]["expected_reading"] == "Mide 15 litros por minuto."
    assert items["N02"]["expected_reading_source"] == "lectura_acordada"
    assert items["L1-01"]["expected_reading"] == "Se mide en kilogramos."
    assert items["L1-01"]["expected_reading_source"] == "texto_verbalizado_revisado"
    assert items["L1-01"]["expected_reading_sha256"] == _sha("Se mide en kilogramos.")
    assert items["L1-01"]["review"] == {
        "revision": "corregir",
        "correccion_acordada": "«kilogramos (kg)» → «kilogramos».",
        "verificacion": "acordado",
        "motivo_verificacion": "Se acepta con un límite conocido.",
    }
    assert items["N02"]["review"] == {"lecturas": "acordado", "verificacion": "coinciden"}
    assert items["C-01"]["review"] == {"revision": "aceptado"}
    assert items["N01"]["notation_type"] == "Fracción con barra" and "objective_id" not in items["N01"]


def test_changed_items_follow_the_verbalized_hash():
    assert changed_items(_current(), _reviewed()) == ["L1-01", "N02"]


def test_word_totals_group_long_and_short_items():
    totals = word_totals(build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), _verification())["items"])
    assert totals["L1+L2+C"] == {"items": 2, "words": 9, "verbalized_words": 8}
    assert totals["total"]["items"] == 4
    assert totals["N"]["words"] == 5


def test_verification_must_cover_exactly_the_changed_items():
    missing = _verification()
    del missing["N02"]
    with pytest.raises(FreezeError, match="faltan: N02"):
        build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), missing)
    extra = _verification() | {"C-01": {"item_id": "C-01", "decision": "coinciden"}}
    with pytest.raises(FreezeError, match="sobran: C-01"):
        build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), extra)


def test_unknown_decisions_are_rejected():
    verification = _verification()
    verification["N02"]["decision"] = "no"
    with pytest.raises(FreezeError, match="decisión 'no' en la verificación"):
        build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), verification)
    consensus_n = _consensus_n()
    consensus_n["N01"]["estado"] = "propuesta"
    with pytest.raises(FreezeError, match="estado 'propuesta'"):
        build_frozen(_current(), _reviewed(), consensus_n, _consensus_lc(), _verification())
    consensus_n = _consensus_n()
    consensus_n["N01"]["lectura_acordada"] = ""
    with pytest.raises(FreezeError, match="N01: consenso_N no tiene lectura acordada"):
        build_frozen(_current(), _reviewed(), consensus_n, _consensus_lc(), _verification())


def test_a_correction_that_did_not_change_the_text_blocks_the_freeze():
    consensus_lc = _consensus_lc()
    consensus_lc["C-01"]["decision"] = "corregir"
    with pytest.raises(FreezeError, match="Corrección acordada sin cambio en el texto verbalizado: C-01"):
        build_frozen(_current(), _reviewed(), _consensus_n(), consensus_lc, _verification())


def test_consensus_must_cover_every_item():
    consensus_lc = _consensus_lc()
    del consensus_lc["C-01"]
    with pytest.raises(FreezeError, match="consenso_LC no cubre"):
        build_frozen(_current(), _reviewed(), _consensus_n(), consensus_lc, _verification())


def test_original_text_must_not_change():
    current = _current()
    current["items"][1] = _item("C-01", "C", "Suma 2 + 4.", "Suma 2 más 4.")
    with pytest.raises(FreezeError, match="El texto original cambió entre los dos corpus: C-01"):
        build_frozen(current, _reviewed(), _consensus_n(), _consensus_lc(), _verification())


def _write_corpus_dir(path, corpus, tamper=False):
    path.mkdir(parents=True)
    text = json.dumps(corpus, ensure_ascii=False, indent=2) + "\n"
    (path / "corpus.json").write_bytes(text.encode("utf-8"))
    digest = _sha("tampered" if tamper else text)
    (path / "manifest.json").write_text(json.dumps({"outputs": {"corpus.json": digest}}), encoding="utf-8")


def _write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _inputs(tmp_path):
    _write_corpus_dir(tmp_path / "corpus", _current())
    _write_corpus_dir(tmp_path / "reviewed", _reviewed())
    _write_csv(tmp_path / "n.csv", ["item_id", "lectura_acordada", "estado"], _consensus_n().values())
    _write_csv(tmp_path / "lc.csv", ["item_id", "decision", "correccion_acordada"], _consensus_lc().values())
    _write_csv(tmp_path / "v.csv", ["item_id", "decision", "motivo"], _verification().values())
    return [
        "--corpus-dir", str(tmp_path / "corpus"),
        "--reviewed-corpus-dir", str(tmp_path / "reviewed"),
        "--consensus-n", str(tmp_path / "n.csv"),
        "--consensus-lc", str(tmp_path / "lc.csv"),
        "--verification", str(tmp_path / "v.csv"),
    ]


def test_load_corpus_checks_the_manifest_hash(tmp_path):
    _write_corpus_dir(tmp_path / "ok", _current())
    assert load_corpus(tmp_path / "ok")["rules_version"] == "3"
    _write_corpus_dir(tmp_path / "bad", _current(), tamper=True)
    with pytest.raises(FreezeError, match="no coincide con el de manifest.json"):
        load_corpus(tmp_path / "bad")


def test_cli_writes_reproducible_outputs_and_refuses_an_existing_dir(tmp_path):
    args = _inputs(tmp_path)
    assert main(args + ["--output-dir", str(tmp_path / "out1")]) == 0
    assert main(args + ["--output-dir", str(tmp_path / "out2")]) == 0
    first = (tmp_path / "out1" / "corpus_congelado.json").read_bytes()
    assert first == (tmp_path / "out2" / "corpus_congelado.json").read_bytes()
    assert b"\r\n" not in first

    manifest = json.loads((tmp_path / "out1" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["rules_version"] == "3"
    assert manifest["counts"] == {"L1": 1, "C": 1, "N": 2}
    assert set(manifest["inputs"]) == {"corpus", "reviewed_corpus", "consensus_n", "consensus_lc", "verification"}
    assert manifest["outputs"]["corpus_congelado.json"] == hashlib.sha256(first).hexdigest()
    assert set(manifest["outputs"]) == {"corpus_congelado.json", "README.md"}
    readme = (tmp_path / "out1" / "README.md").read_text(encoding="utf-8")
    assert "versión `3`" in readme and "`corpus`" in readme

    assert main(args + ["--output-dir", str(tmp_path / "out1")]) == 1


def test_write_frozen_refuses_an_existing_dir(tmp_path):
    frozen = build_frozen(_current(), _reviewed(), _consensus_n(), _consensus_lc(), _verification())
    (tmp_path / "out").mkdir()
    with pytest.raises(FreezeError, match="Ya existe"):
        write_frozen(frozen, tmp_path / "out", {"corpus": tmp_path / "c" / "corpus.json", "reviewed_corpus": tmp_path / "r" / "corpus.json"})
