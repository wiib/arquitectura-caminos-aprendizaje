"""
Pruebas del cliente de síntesis en la nube de la condición N (AUDIO_SYNTHESIS_PROTOCOL.md §2.2, §2.6 y §8; AR3;
thesis/PLAN-audio-cloud-synthesis.md).

Verifican los cuerpos de *Voice Design* e Interactions, que los textos de la persona son los aprobados en el
protocolo, el rechazo de «<» y «>», los reintentos solo por transporte, la lectura del audio y del WAV, las tarifas
y el subcomando ``create-voice`` en simulación y en modo real. El transporte HTTP se sustituye con
``httpx.MockTransport``; nunca se realiza una llamada real.
"""

import base64
import csv
import io
import json
import re
import wave
from datetime import date
from pathlib import Path

import httpx
import pytest

from scripts import run_cloud_tts
from scripts.cloud_tts import (
    DELIVERY_STYLE,
    MAX_OUTPUT_TOKENS,
    MAX_RETRIES,
    MODEL,
    SAMPLE_RATE,
    VOICE_DESCRIPTION,
    AngleBracketError,
    AudioError,
    GeminiTTSClient,
    estimated_input_tokens,
    estimated_output_tokens,
    interaction_audio,
    sha256_bytes,
    speech_request_body,
    tariff_for,
    usage_cost,
    voice_request_body,
    voice_sample,
    wav_info,
    worst_case_cost,
)

PROTOCOL = Path(__file__).resolve().parents[4] / "thesis" / "AUDIO_SYNTHESIS_PROTOCOL.md"
FAKE_KEY = "clave-de-prueba-no-real"


def _wav(seconds: float = 0.5, rate: int = SAMPLE_RATE) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * int(seconds * rate))
    return buffer.getvalue()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _client(handler, sleeps=None) -> GeminiTTSClient:
    return GeminiTTSClient(
        FAKE_KEY,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=(sleeps.append if sleeps is not None else lambda _: None),
    )


def _voice_response(data: bytes | None = None) -> dict:
    return {
        "id": "voice_abc123",
        "type": "prompted",
        "display_name": "Profesora de matemáticas (AU-D2)",
        "model": MODEL,
        "expire_time": "2027-11-01T00:00:00Z",
        "usage": {"total_input_tokens": 30, "total_output_tokens": 200},
        "sample_audio": {"mime_type": "audio/wav", "data": _b64(data if data is not None else _wav())},
    }


# --- textos y cuerpos -------------------------------------------------------


def test_persona_texts_are_the_ones_approved_in_the_protocol():
    protocol = re.sub(r"\s+", " ", PROTOCOL.read_text(encoding="utf-8"))
    assert f"«{VOICE_DESCRIPTION}»" in protocol
    assert f"«{DELIVERY_STYLE}»" in protocol


def test_voice_body_sends_only_the_fields_of_decision_3():
    body = voice_request_body()
    assert body == {
        "store": True,
        "voice": {
            "model": MODEL,
            "type": "prompted",
            "display_name": "Profesora de matemáticas (AU-D2)",
            "prompted": {"input": VOICE_DESCRIPTION},
        },
    }


def test_speech_body_matches_decisions_4_and_5():
    body = speech_request_body("x menor que 3", "voice_abc123")
    assert body["model"] == MODEL
    assert body["store"] is False
    content = body["input"][0]["content"][0]
    assert body["input"][0]["type"] == "user_input"
    assert content == {"type": "text", "text": "x menor que 3",
                       "annotations": [{"type": "speech_metadata", "style": DELIVERY_STYLE}]}
    assert body["response_format"] == {"type": "audio", "mime_type": "audio/wav", "sample_rate": 24000}
    assert body["generation_config"] == {"speech_config": [{"voice": "voice_abc123"}]}


@pytest.mark.parametrize("text", ["x < 3", "x > 3", "Espera <short pause> aquí"])
def test_speech_body_refuses_angle_brackets(text):
    with pytest.raises(AngleBracketError):
        speech_request_body(text, "voice_abc123")


# --- envío y reintentos -----------------------------------------------------


def test_request_goes_to_the_endpoint_with_the_key_header_only():
    captured = {}

    def handler(request):
        captured.update(url=str(request.url), headers=dict(request.headers), body=json.loads(request.content))
        return httpx.Response(200, json=_voice_response())

    outcome = _client(handler).create_voice(voice_request_body())
    assert outcome["ok"] and outcome["status_code"] == 200
    assert captured["url"] == "https://generativelanguage.googleapis.com/v1beta/voices"
    assert captured["headers"]["x-goog-api-key"] == FAKE_KEY
    assert captured["body"] == voice_request_body()
    assert FAKE_KEY not in json.dumps(outcome["attempts"])


@pytest.mark.parametrize("status", [500, 503, 429])
def test_transport_status_is_retried_and_every_attempt_is_kept(status):
    responses = [httpx.Response(status, json={"error": {"code": status, "message": "ocupado"}}),
                 httpx.Response(200, json={"status": "completed"})]
    sleeps = []
    outcome = _client(lambda request: responses.pop(0), sleeps).interact({})
    assert outcome["ok"]
    assert [a["http_status"] for a in outcome["attempts"]] == [status, 200]
    assert outcome["attempts"][0]["retried"] is True
    assert outcome["attempts"][0]["error"]["message"] == "ocupado"
    assert sleeps == [2.0]


def test_timeout_is_retried_at_most_twice():
    calls = []

    def handler(request):
        calls.append(1)
        raise httpx.ReadTimeout("tiempo agotado", request=request)

    outcome = _client(handler).interact({})
    assert not outcome["ok"] and outcome["status_code"] is None
    assert len(calls) == MAX_RETRIES + 1
    assert [a["retried"] for a in outcome["attempts"]] == [True, True, False]
    assert outcome["attempts"][-1]["error"]["type"] == "ReadTimeout"


def test_retry_after_header_sets_the_wait():
    responses = [httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json={})]
    sleeps = []
    _client(lambda request: responses.pop(0), sleeps).interact({})
    assert sleeps == [7.0]


@pytest.mark.parametrize("status", [400, 403, 404])
def test_client_errors_are_not_retried(status):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(status, json={"error": {"code": status, "status": "INVALID_ARGUMENT", "message": "mal"}})

    outcome = _client(handler).interact({})
    assert not outcome["ok"] and outcome["status_code"] == status
    assert len(calls) == 1
    assert outcome["attempts"][0]["error"] == {"code": status, "status": "INVALID_ARGUMENT", "message": "mal"}


def test_client_requires_a_key():
    with pytest.raises(ValueError):
        GeminiTTSClient("")


# --- audio ------------------------------------------------------------------


def test_interaction_audio_takes_the_last_audio_of_model_output():
    first, last = _wav(0.1), _wav(0.2)
    interaction = {"steps": [
        {"type": "user_input", "content": [{"type": "audio", "data": _b64(b"no")}]},
        {"type": "model_output", "content": [{"type": "audio", "data": _b64(first), "mime_type": "audio/wav"}]},
        {"type": "model_output", "content": [{"type": "text", "text": "x"},
                                              {"type": "audio", "data": _b64(last), "mime_type": "audio/wav"}]},
    ]}
    assert interaction_audio(interaction) == (last, "audio/wav")


def test_interaction_without_audio_is_an_error():
    with pytest.raises(AudioError):
        interaction_audio({"steps": [{"type": "model_output", "content": [{"type": "text", "text": "x"}]}]})


def test_wav_info_reads_the_header():
    assert wav_info(_wav(0.5)) == {"sample_rate": 24000, "channels": 1, "sample_width_bytes": 2,
                                   "frames": 12000, "duration_s": 0.5}


@pytest.mark.parametrize("data", [b"", b"ID3\x00 not a wav", b"RIFF\x00\x00\x00\x00WAVEbroken"])
def test_wav_info_rejects_invalid_audio(data):
    with pytest.raises(AudioError):
        wav_info(data)


def test_voice_sample_is_decoded():
    data = _wav()
    assert voice_sample(_voice_response(data)) == (data, "audio/wav")
    with pytest.raises(AudioError):
        voice_sample({"id": "voice_abc123"})


# --- costo ------------------------------------------------------------------


def test_tariff_changes_on_2027_01_01():
    assert tariff_for(date(2026, 12, 31))["output"] == 9.00
    assert tariff_for(date(2027, 1, 1))["output"] == 18.00


def test_usage_cost_uses_reported_tokens():
    prices = {"input": 0.50, "output": 9.00}
    assert usage_cost({"total_input_tokens": 1_000_000, "total_output_tokens": 1_000_000}, prices) == 9.50
    assert usage_cost({}, prices) == 0


# --- subcomando create-voice ------------------------------------------------


def _fail_handler(request):  # una simulación nunca debe llegar al transporte
    raise AssertionError("La simulación hizo una llamada HTTP.")


def test_create_voice_dry_run_writes_the_body_without_calling(tmp_path):
    http = httpx.Client(transport=httpx.MockTransport(_fail_handler))
    code = run_cloud_tts.main(["create-voice", "--output-dir", str(tmp_path / "voz")], http_client=http)
    assert code == 0
    record = json.loads((tmp_path / "voz" / "dry_run_create_voice.json").read_text(encoding="utf-8"))
    assert record["mode"] == "dry_run"
    assert record["request"]["body"] == voice_request_body()
    assert record["texts"]["voice_description"]["text"] == VOICE_DESCRIPTION
    assert set(record["scripts"]) == {"scripts/run_cloud_tts.py", "scripts/cloud_tts.py"}


def test_voice_body_with_language_code_is_variant_v2_of_the_smoke_run():
    body = voice_request_body(language_code="es-419")
    assert body["voice"]["language_code"] == "es-419"  # en el nivel de voice: la API no lo acepta en prompted
    assert body["voice"]["prompted"] == {"input": VOICE_DESCRIPTION}
    assert set(body["voice"]) - set(voice_request_body()["voice"]) == {"language_code"}
    assert voice_request_body(language_code=None) == voice_request_body()


def test_create_voice_dry_run_with_language_code_records_it(tmp_path):
    http = httpx.Client(transport=httpx.MockTransport(_fail_handler))
    code = run_cloud_tts.main(["create-voice", "--output-dir", str(tmp_path / "v2"), "--language-code", "es-419"], http_client=http)
    assert code == 0
    record = json.loads((tmp_path / "v2" / "dry_run_create_voice.json").read_text(encoding="utf-8"))
    assert record["language_code"] == "es-419"
    assert record["request"]["body"]["voice"]["language_code"] == "es-419"
    assert record["request"]["body"]["voice"]["display_name"].endswith("[es-419]")
    plain = run_cloud_tts.main(["create-voice", "--output-dir", str(tmp_path / "v1")], http_client=http)
    assert plain == 0
    v1 = json.loads((tmp_path / "v1" / "dry_run_create_voice.json").read_text(encoding="utf-8"))
    assert v1["language_code"] is None and v1["request"]["body"] == voice_request_body()


def test_create_voice_execute_without_key_stops_before_any_call(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    http = httpx.Client(transport=httpx.MockTransport(_fail_handler))
    code = run_cloud_tts.main(["create-voice", "--output-dir", str(tmp_path / "voz"), "--execute"], http_client=http)
    assert code == 2
    assert not (tmp_path / "voz").exists()


def test_create_voice_execute_records_the_voice_and_its_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    data = _wav(0.25)
    http = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=_voice_response(data))))
    out = tmp_path / "voz"
    assert run_cloud_tts.main(["create-voice", "--output-dir", str(out), "--execute"], http_client=http) == 0

    record = json.loads((out / "voice.json").read_text(encoding="utf-8"))
    assert record["ok"] is True and record["mode"] == "execute"
    assert record["voice"]["id"] == "voice_abc123"
    assert record["usage"] == {"total_input_tokens": 30, "total_output_tokens": 200}
    assert record["sample"]["sha256"] == sha256_bytes(data) == sha256_bytes((out / "audio" / "voice_sample.wav").read_bytes())
    assert record["sample"]["sample_rate"] == 24000 and record["sample"]["duration_s"] == 0.25
    assert {"commit", "dirty"} <= set(record["code"])
    assert record["sample"]["file"] == "audio/voice_sample.wav"
    assert all(FAKE_KEY not in path.read_text(encoding="utf-8", errors="ignore") for path in out.rglob("*") if path.is_file())


def test_create_voice_execute_refuses_an_existing_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    http = httpx.Client(transport=httpx.MockTransport(_fail_handler))
    assert run_cloud_tts.main(["create-voice", "--output-dir", str(tmp_path), "--execute"], http_client=http) == 2


def test_create_voice_execute_records_a_failed_call(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    http = httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(400, json={"error": {"code": 400, "message": "store requerido"}})))
    out = tmp_path / "voz"
    assert run_cloud_tts.main(["create-voice", "--output-dir", str(out), "--execute"], http_client=http) == 1
    record = json.loads((out / "voice.json").read_text(encoding="utf-8"))
    assert record["ok"] is False and "voice" not in record
    assert record["attempts"][0]["error"]["message"] == "store requerido"
    assert not (out / "audio").exists()


def test_create_voice_with_an_invalid_sample_fails(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    http = httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json=_voice_response(b"no es un wav"))))
    out = tmp_path / "voz"
    assert run_cloud_tts.main(["create-voice", "--output-dir", str(out), "--execute"], http_client=http) == 1
    record = json.loads((out / "voice.json").read_text(encoding="utf-8"))
    assert record["voice"]["id"] == "voice_abc123"
    assert "error" in record["sample"]


# --- subcomando synthesize --------------------------------------------------


def _item(item_id, verbalized, category="N"):
    digest = sha256_bytes(verbalized.encode("utf-8"))
    return {"item_id": item_id, "category": category, "text": verbalized, "text_sha256": digest,
            "verbalized": verbalized, "verbalized_sha256": digest, "verbalized_words": len(verbalized.split())}


def _corpus(tmp_path, items=None):
    items = items or [_item("N01", "María gastó 3 quintos de su dinero."), _item("N05", "x mayor que 3.")]
    path = tmp_path / "corpus.json"
    path.write_text(json.dumps({"protocol": "p", "rules_version": "2", "notation_items_version": "1", "items": items},
                               ensure_ascii=False), encoding="utf-8")
    return path


def _voice(tmp_path, **overrides):
    record = {"ok": True, "voice": {"id": "voice_abc123"}, "texts": run_cloud_tts._texts(),
              "sample": {"sha256": "f" * 64}, **overrides}
    path = tmp_path / "voice.json"
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return path


def _interaction(data=None, status="completed", usage=True):
    payload = {"id": "v1_x", "model": MODEL, "status": status,
               "steps": [{"type": "model_output", "content": [
                   {"type": "audio", "mime_type": "audio/wav", "data": _b64(data if data is not None else _wav(0.5))}]}]}
    if usage:
        payload["usage"] = {"total_input_tokens": 20, "total_output_tokens": 1000}
    return payload


def _synth(tmp_path, *extra, handler=_fail_handler, execute=True, out="salida"):
    corpus = tmp_path / "corpus.json"
    if not corpus.exists():
        _corpus(tmp_path)
    args = ["synthesize", "--corpus", str(corpus), "--output-dir", str(tmp_path / out),
            "--input-price", "0.5", "--output-price", "9", *extra] + (["--execute"] if execute else [])
    return run_cloud_tts.main(args, http_client=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda _: None)


def _lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_synthesize_dry_run_writes_bodies_and_estimate_without_calling(tmp_path):
    assert _synth(tmp_path, execute=False) == 0
    record = _json(tmp_path / "salida" / "dry_run_synthesize.json")
    assert record["mode"] == "dry_run"
    assert record["estimate"]["requests"] == 4 and len(record["order"]) == 4
    assert record["example_request"]["body"]["generation_config"] == {"speech_config": [{"voice": "voice_SIMULADA"}]}
    assert record["corpus"]["rules_version"] == "2"
    assert record["request_params"]["store"] is False
    assert "input" not in record["request_params"]  # el texto se registra solo por su SHA-256


def test_synthesize_order_depends_only_on_the_seed(tmp_path):
    _corpus(tmp_path, [_item(f"N{i:02d}", f"texto {i}") for i in range(1, 13)])
    orders = []
    for out, seed in (("a", "7"), ("b", "7"), ("c", "8")):
        _synth(tmp_path, "--seed", seed, execute=False, out=out)
        orders.append(_json(tmp_path / out / "dry_run_synthesize.json")["order"])
    assert orders[0] == orders[1] != orders[2]
    assert sorted(orders[0]) == sorted(f"N{i:02d}_r{r}" for i in range(1, 13) for r in (1, 2))


def test_synthesize_refuses_angle_brackets_before_anything(tmp_path):
    _corpus(tmp_path, [_item("N05", "x > 3")])
    assert _synth(tmp_path, execute=False) == 2
    assert not (tmp_path / "salida").exists()


def test_synthesize_refuses_a_text_that_does_not_match_its_hash(tmp_path):
    item = _item("N01", "texto")
    item["verbalized"] = "texto cambiado"
    _corpus(tmp_path, [item])
    assert _synth(tmp_path, execute=False) == 2


def test_synthesize_item_filter(tmp_path):
    assert _synth(tmp_path, "--items", "N99", execute=False) == 2
    assert _synth(tmp_path, "--items", "N05", execute=False) == 0
    assert sorted(_json(tmp_path / "salida" / "dry_run_synthesize.json")["order"]) == ["N05_r1", "N05_r2"]


def test_synthesize_jobs_keep_the_seed_order_and_count_only_those_requests(tmp_path):
    _corpus(tmp_path, [_item(f"N{i:02d}", f"texto {i}") for i in range(1, 13)])
    _synth(tmp_path, execute=False, out="todo")
    full = _json(tmp_path / "todo" / "dry_run_synthesize.json")
    assert _synth(tmp_path, "--jobs", "N07:2, N03:1,N03:2", execute=False, out="parte") == 0
    part = _json(tmp_path / "parte" / "dry_run_synthesize.json")
    assert part["order"] == [job for job in full["order"] if job in {"N07_r2", "N03_r1", "N03_r2"}]
    assert part["estimate"]["requests"] == 3
    assert part["corpus"]["job_filter"] == ["N07_r2", "N03_r1", "N03_r2"] and part["corpus"]["item_filter"] is None
    assert full["corpus"]["job_filter"] is None


def test_synthesize_jobs_follow_the_order_of_the_full_corpus_shuffle(tmp_path):
    # El orden sale de barajar el corpus completo; barajar solo los ítems pedidos daría otro orden.
    _corpus(tmp_path, [_item(f"N{i:02d}", f"texto {i}") for i in range(1, 41)])
    _synth(tmp_path, execute=False, out="todo")
    full = _json(tmp_path / "todo" / "dry_run_synthesize.json")["order"]
    tail = full[-8:]  # como las síntesis fallidas al final de una corrida
    spec = ",".join(f"{job.split('_r')[0]}:{job.split('_r')[1]}" for job in reversed(tail))
    assert _synth(tmp_path, "--jobs", spec, execute=False, out="parte") == 0
    assert _json(tmp_path / "parte" / "dry_run_synthesize.json")["order"] == tail


@pytest.mark.parametrize("extra", [
    ["--jobs", "N05"],  # sin repetición
    ["--jobs", "N05:0"],
    ["--jobs", "N05:x"],
    ["--jobs", "N05:1,N05:1"],  # repetida
    ["--jobs", "N05:3"],  # mayor que --repetitions (2)
    ["--jobs", "N99:1"],  # no está en el corpus
    ["--jobs", " , "],
    ["--jobs", "N05:1", "--items", "N05"],  # excluyentes
])
def test_synthesize_invalid_jobs_stop_before_anything(tmp_path, extra):
    assert _synth(tmp_path, *extra, execute=False) == 2
    assert not (tmp_path / "salida").exists()


def test_synthesize_execute_with_jobs_sends_only_those(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=_interaction())

    assert _synth(tmp_path, "--jobs", "N05:2", "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5", handler=handler) == 0
    assert len(sent) == 1
    assert [record["item_id"] + f"_r{record['repetition']}" for record in _lines(tmp_path / "salida" / "attempts.jsonl")] == ["N05_r2"]
    assert (tmp_path / "salida" / "audio" / "N05_r2.wav").exists()


@pytest.mark.parametrize("extra", [
    [],  # sin --voice
    ["--voice", "VOZ"],  # sin --spend-cap-usd
    ["--voice", "VOZ", "--spend-cap-usd", "0.000001"],  # la estimación supera el tope
])
def test_synthesize_execute_preconditions(tmp_path, monkeypatch, extra):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    voice = str(_voice(tmp_path))
    assert _synth(tmp_path, *[voice if value == "VOZ" else value for value in extra]) == 2
    assert not (tmp_path / "salida").exists()


def test_synthesize_execute_without_key_stops_before_any_call(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5") == 2
    assert not (tmp_path / "salida").exists()


def test_synthesize_refuses_a_voice_made_with_other_texts(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    texts = run_cloud_tts._texts()
    texts["delivery_style"] = {"text": "otro", "sha256": "0"}
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path, texts=texts)), "--spend-cap-usd", "5") == 2


def test_synthesize_refuses_an_existing_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    (tmp_path / "salida").mkdir()
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5") == 2


def test_synthesize_execute_writes_the_records_of_section_8(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=_interaction())

    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5", handler=handler) == 0
    out = tmp_path / "salida"
    assert len(sent) == 4
    assert all(body["generation_config"]["speech_config"] == [{"voice": "voice_abc123"}] for body in sent)
    assert {body["input"][0]["content"][0]["text"] for body in sent} == {"María gastó 3 quintos de su dinero.", "x mayor que 3."}

    records = _lines(out / "attempts.jsonl")
    assert [record["order"] for record in records] == [1, 2, 3, 4]
    first = records[0]
    assert first["result"] == "completed" and first["retries"] == 0
    assert first["model_served"] == MODEL and first["interaction_id"] == "v1_x"
    assert first["usage"] == {"total_input_tokens": 20, "total_output_tokens": 1000}
    assert first["cost_basis"] == "usage" and first["cost_usd"] == round((20 * 0.5 + 1000 * 9) / 1e6, 6)
    assert first["audio"]["duration_s"] == 0.5 and first["audio"]["format_as_requested"] is True
    assert {"text_sha256", "verbalized_sha256", "request_wall_ms", "attempts", "started_at", "finished_at"} <= set(first)

    with (out / "MANIFEST.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["file", "sha256", "bytes"] and len(rows) == 5
    for file, digest, size in rows[1:]:
        data = (out / file).read_bytes()
        assert sha256_bytes(data) == digest and len(data) == int(size)

    manifest = _json(out / "manifest.json")
    assert manifest["counts"] == {"completed": 4, "failed": 0, "not_sent": 0}
    assert manifest["spend_usd"] == round(4 * (20 * 0.5 + 1000 * 9) / 1e6, 6)
    assert manifest["voice"]["id"] == "voice_abc123" and manifest["voice"]["sample_sha256"] == "f" * 64
    assert manifest["texts"]["delivery_style"]["text"] == DELIVERY_STYLE
    assert manifest["audio_seconds"] == 2.0
    assert all(FAKE_KEY not in path.read_text(encoding="utf-8", errors="ignore") for path in out.rglob("*") if path.is_file())


def test_synthesize_failures_are_recorded_and_only_transport_is_retried(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    _corpus(tmp_path, [_item("T01", "uno"), _item("T02", "dos"), _item("T03", "tres"), _item("T04", "cuatro")])
    calls = {}

    def handler(request):
        text = json.loads(request.content)["input"][0]["content"][0]["text"]
        calls[text] = calls.get(text, 0) + 1
        if text == "uno" and calls[text] == 1:
            return httpx.Response(503, json={"error": {"code": 503, "message": "ocupado"}})
        if text == "dos":
            return httpx.Response(200, json=_interaction(status="failed"))
        if text == "tres":
            return httpx.Response(400, json={"error": {"code": 400, "message": "mal"}})
        if text == "cuatro":
            return httpx.Response(200, json=_interaction(data=b"no es wav"))
        return httpx.Response(200, json=_interaction())

    code = _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5", "--repetitions", "1", handler=handler)
    assert code == 1
    by_id = {record["item_id"]: record for record in _lines(tmp_path / "salida" / "attempts.jsonl")}
    assert by_id["T01"]["result"] == "completed" and by_id["T01"]["retries"] == 1
    assert by_id["T01"]["attempts"][0]["http_status"] == 503
    assert by_id["T02"]["failure"] == "status:failed" and calls["dos"] == 1
    assert by_id["T03"]["failure"] == "http" and calls["tres"] == 1 and by_id["T03"]["cost_basis"] == "not_billed"
    assert by_id["T04"]["failure"] == "audio"
    assert not (tmp_path / "salida" / "audio" / "T04_r1.wav").exists()
    assert _json(tmp_path / "salida" / "manifest.json")["counts"] == {"completed": 1, "failed": 3, "not_sent": 0}


def test_synthesize_stops_before_a_request_that_could_exceed_the_cap(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, json={**_interaction(), "usage": {"total_input_tokens": 10, "total_output_tokens": 10_000}})

    # Peor caso por petición ≈ 16 384 × 9 / 1e6 ≈ USD 0,147: con tope 0,2 se envía la primera (gasto 0,09) y no la segunda.
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "0.2", handler=handler) == 1
    assert len(calls) == 1
    manifest = _json(tmp_path / "salida" / "manifest.json")
    assert manifest["stopped_by_spend_cap"] is True
    assert manifest["counts"] == {"completed": 1, "failed": 0, "not_sent": 3} and len(manifest["not_sent"]) == 3
    assert manifest["spend_usd"] <= 0.2


def test_synthesize_without_usage_charges_the_worst_case(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5", "--items", "N05", "--repetitions", "1",
                  handler=lambda request: httpx.Response(200, json=_interaction(usage=False))) == 0
    record = _lines(tmp_path / "salida" / "attempts.jsonl")[0]
    assert record["cost_basis"] == "worst_case" and record["cost_usd"] > 0.14


def test_synthesize_flags_audio_in_another_format(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    assert _synth(tmp_path, "--voice", str(_voice(tmp_path)), "--spend-cap-usd", "5", "--items", "N05", "--repetitions", "1",
                  handler=lambda request: httpx.Response(200, json=_interaction(data=_wav(0.5, rate=16000)))) == 0
    audio = _lines(tmp_path / "salida" / "attempts.jsonl")[0]["audio"]
    assert audio["sample_rate"] == 16000 and audio["format_as_requested"] is False


def test_estimates_follow_section_7_1():
    assert estimated_input_tokens("abcdefg") == 3
    assert estimated_output_tokens(150, 150) == 1500  # un minuto de audio = 1 500 tokens (§7.1)
    assert worst_case_cost("abc", {"input": 0.5, "output": 9.0}) == pytest.approx((1 * 0.5 + MAX_OUTPUT_TOKENS * 9.0) / 1e6)
