"""
Validaciones del guion de arranque de la revisión con expertos (PLAN-expert-review-deployment, fase 2).

Solo se prueban los rechazos, que ocurren antes de crear directorios o arrancar procesos: ninguna prueba abre
puertos, publica un túnel ni llama a un proveedor. Publicar exige `--public` explícito.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "expert_review_serve.sh"


def run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "EXPERT_REVIEW_SESSIONS_DIR": str(tmp_path / "sesiones")}
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=30)


def test_help_describes_usage(tmp_path):
    result = run(tmp_path, "--help")
    assert result.returncode == 0
    assert "--public" in result.stdout and "--local" in result.stdout


@pytest.mark.parametrize(
    "args, message",
    [
        ((), "indique --session"),
        (("--session", "E1 sala"), "solo admite letras"),
        (("--session", "E1"), "indique --public"),
        (("--session", "E1", "--local", "--public"), "indique --public"),
        (("--session", "E1", "--allowed-mail", "a@uni.edu"), "opción desconocida"),
        (("--sesion", "E1"), "opción desconocida"),
    ],
)
def test_rejects_invalid_arguments(tmp_path, args, message):
    result = run(tmp_path, *args)
    assert result.returncode == 2
    assert message in result.stderr


def test_never_reuses_a_session_directory(tmp_path):
    existing = tmp_path / "sesiones" / "E1"
    existing.mkdir(parents=True)

    result = run(tmp_path, "--session", "E1", "--public")

    assert result.returncode == 2
    assert "ya existe" in result.stderr
    assert list(existing.iterdir()) == []


def test_rejections_create_nothing(tmp_path):
    run(tmp_path, "--session", "E1")
    assert not (tmp_path / "sesiones").exists()


def test_storage_directories_follow_environment(tmp_path):
    names = ("bundles", "drafts", "materials", "plans", "media")
    env = {**os.environ, **{f"{name.upper()}_STORAGE_DIR": str(tmp_path / name) for name in names}}
    code = (
        "from src.cloud_generation_service.config import settings as s;"
        "print(s.bundles_storage_dir, s.drafts_storage_dir, s.materials_storage_dir,"
        " s.plans_storage_dir, s.media_storage_dir)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        cwd=SCRIPT.parents[1],
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == [str(tmp_path / name) for name in names]
    assert all((tmp_path / name).is_dir() for name in names)


# ------------------------------------------------------------------ carga del camino de demostración (CD-12)
SEED_SCRIPT = SCRIPT.with_name("expert_review_seed.sh")
SEED_PARTS = ("drafts", "media", "plans")


def run_seed(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "EXPERT_REVIEW_SESSIONS_DIR": str(tmp_path / "sesiones")}
    return subprocess.run(["bash", str(SEED_SCRIPT), *args], capture_output=True, text=True, env=env, timeout=30)


def make_seed(tmp_path: Path) -> Path:
    seed = tmp_path / "semilla"
    (seed / "drafts" / "d-1").mkdir(parents=True)
    (seed / "drafts" / "d-1.json").write_text('{"draft_id": "d-1"}', encoding="utf-8")
    (seed / "drafts" / "d-1" / "r0001.json").write_text("{}", encoding="utf-8")
    (seed / "media" / "a-1").mkdir(parents=True)
    (seed / "media" / "a-1" / "meta.json").write_text("{}", encoding="utf-8")
    (seed / "media" / "a-1" / "image.png").write_bytes(b"\x89PNG")
    (seed / "plans").mkdir()
    (seed / "plans" / "p-1.json").write_text("{}", encoding="utf-8")
    (seed / "materials" / "m-1").mkdir(parents=True)
    (seed / "materials" / "m-1" / "meta.json").write_text("{}", encoding="utf-8")
    (seed / "materials" / "m-1" / "video.mp4").write_bytes(b"mp4")
    (seed / "manifest.json").write_text("{}", encoding="utf-8")
    return seed


def make_session(tmp_path: Path, name: str = "E1") -> Path:
    session = tmp_path / "sesiones" / name
    for part in ("bundles", "drafts", "materials", "plans", "media", "logs"):
        (session / part).mkdir(parents=True)
    return session


def files_under(root: Path) -> list:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def test_seed_copies_draft_media_and_plans_into_running_session(tmp_path):
    seed = make_seed(tmp_path)
    session = make_session(tmp_path)
    (session / "drafts" / "propio.json").write_text("{}", encoding="utf-8")

    result = run_seed(tmp_path, "--session", "E1", "--seed", str(seed))

    assert result.returncode == 0, result.stderr
    assert files_under(session) == [
        "drafts/d-1.json",
        "drafts/d-1/r0001.json",
        "drafts/propio.json",
        "materials/m-1/meta.json",
        "materials/m-1/video.mp4",
        "media/a-1/image.png",
        "media/a-1/meta.json",
        "plans/p-1.json",
    ]
    assert (session / "media" / "a-1" / "image.png").read_bytes() == b"\x89PNG"


@pytest.mark.parametrize(
    "args, message",
    [
        ((), "indique --session"),
        (("--session", "E1"), "indique --seed"),
        (("--session", "E1 sala", "--seed", "x"), "solo admite letras"),
        (("--session", "E1", "--semilla", "x"), "opción desconocida"),
    ],
)
def test_seed_rejects_invalid_arguments(tmp_path, args, message):
    result = run_seed(tmp_path, *args)
    assert result.returncode == 2
    assert message in result.stderr


def test_seed_requires_an_existing_session(tmp_path):
    seed = make_seed(tmp_path)
    result = run_seed(tmp_path, "--session", "E1", "--seed", str(seed))
    assert result.returncode == 2
    assert "la sesión no existe" in result.stderr
    assert not (tmp_path / "sesiones").exists()


@pytest.mark.parametrize("part", SEED_PARTS)
def test_seed_requires_every_part(tmp_path, part):
    seed = make_seed(tmp_path)
    session = make_session(tmp_path)
    for path in sorted((seed / part).rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    (seed / part).rmdir()

    result = run_seed(tmp_path, "--session", "E1", "--seed", str(seed))

    assert result.returncode == 2
    assert f"le falta {part}/" in result.stderr
    assert files_under(session) == []


def test_seed_without_materials_copies_the_rest(tmp_path):
    seed = make_seed(tmp_path)
    for path in sorted((seed / "materials").rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    (seed / "materials").rmdir()
    session = make_session(tmp_path)

    result = run_seed(tmp_path, "--session", "E1", "--seed", str(seed))

    assert result.returncode == 0, result.stderr
    assert "materials/m-1/meta.json" not in files_under(session)
    assert "drafts/d-1.json" in files_under(session)


def test_seed_never_overwrites_and_copies_nothing_on_conflict(tmp_path):
    seed = make_seed(tmp_path)
    session = make_session(tmp_path)
    (session / "plans" / "p-1.json").write_text('{"de": "la sesión"}', encoding="utf-8")

    result = run_seed(tmp_path, "--session", "E1", "--seed", str(seed))

    assert result.returncode == 2
    assert "ya existe en la sesión: plans/p-1.json" in result.stderr
    assert files_under(session) == ["plans/p-1.json"]
    assert (session / "plans" / "p-1.json").read_text(encoding="utf-8") == '{"de": "la sesión"}'
