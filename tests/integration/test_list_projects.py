import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from agent_3d_designer import specs, verification
from agent_3d_designer.projects import create_project

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
COMPLETE = """\
unit = "mm"
description = "staffa\\na L"
[measures]
larghezza = { value = 80, tolerance = 0.2 }
[printing]
no_constraints = true
[[criteria]]
check = "larghezza esterna lungo X"
measure = "larghezza"
"""


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    (root / "src/agent_3d_designer").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    return root


def run_list(repository: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, "list"], cwd=repository, capture_output=True, text=True)


def add_verified_project(repository: Path) -> Path:
    project = create_project(repository, "staffa")
    confirmed = specs.confirm(COMPLETE, date(2026, 1, 2))
    (project / "specs.toml").write_text(confirmed, encoding="utf-8")
    (project / "model.sc").write_bytes(b"model")
    (project / "verification.toml").write_text(
        f'passed = true\n[fingerprints]\nspecs = "{specs.fingerprint(specs.parse(confirmed))}"\n'
        f'source = "{verification.source_fingerprint(b"model")}"\n',
        encoding="utf-8",
    )
    return project


def test_repository_without_projects_says_so(repository: Path) -> None:
    missing = run_list(repository)
    (repository / "projects").mkdir()
    (repository / "projects/.gitkeep").touch()
    empty = run_list(repository)

    for result in (missing, empty):
        assert result.returncode == 0, result.stderr
        assert "Nessun progetto" in result.stdout


def test_status_follows_the_files(repository: Path) -> None:
    project = add_verified_project(repository)
    verified = run_list(repository)
    assert verified.returncode == 0, verified.stderr
    assert verified.stdout == "staffa — staffa a L\n  modello verificato\n"

    (project / "model.sc").write_bytes(b"changed")
    assert "modello in lavorazione (da riverificare" in run_list(repository).stdout

    (project / "model.sc").write_bytes(b"model")
    path = project / "specs.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("80", "81"), encoding="utf-8")
    assert "(da riconfermare, modello presente)" in run_list(repository).stdout


def test_unreadable_projects_do_not_hide_the_others(repository: Path) -> None:
    add_verified_project(repository)
    projects = repository / "projects"
    (projects / "collegato").symlink_to(projects / "staffa")
    (projects / "senza-specifiche").mkdir()
    (projects / "Nome Errato").mkdir()
    (create_project(repository, "rotto") / "specs.toml").write_text("unit = ")
    (create_project(repository, "binario") / "specs.toml").write_bytes(b"\xff")
    (create_project(repository, "sorgente-cartella") / "model.sc").mkdir()

    result = run_list(repository)

    assert result.returncode == 1
    assert result.stdout == "staffa — staffa a L\n  modello verificato\n"
    for name in (
        "collegato",
        "senza-specifiche",
        "Nome Errato",
        "rotto",
        "binario",
        "sorgente-cartella",
    ):
        assert f"\n- {name}: " in result.stderr
