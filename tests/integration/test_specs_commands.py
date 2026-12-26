import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    (root / "src/agent_3d_designer").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    return root


def run(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, *args], cwd=repository, capture_output=True, text=True)


def test_specs_from_new_project_to_confirmation_and_change(repository: Path) -> None:
    assert run(repository, "new", "staffa").returncode == 0
    path = repository / "projects/staffa/specs.toml"
    template = path.read_text(encoding="utf-8")

    incomplete = run(repository, "check-specs", "staffa")
    assert incomplete.returncode == 1
    assert "nessuna misura" in incomplete.stderr
    assert run(repository, "confirm-specs", "staffa").returncode == 1
    assert path.read_text(encoding="utf-8") == template

    # The commented examples of the template, filled in, are complete specs.
    filled = (
        template.replace('description = ""', 'description = "staffa"')
        .replace("# Esempio: larghezza", "larghezza")
        .replace("# Esempio: spessore", "spessore")
        .replace("[measures]\n", "")
        .replace("[assumptions]\n", "")
        .replace("larghezza =", "[measures]\nlarghezza =")
        .replace("spessore =", "[assumptions]\nspessore =")
        .replace("no_constraints = false", "no_constraints = true")
        .replace("# [[criteria]]\n# check", "[[criteria]]\ncheck")
        .replace("# measure =", "measure =")
    )
    path.write_text(filled, encoding="utf-8")
    unconfirmed = run(repository, "check-specs", "staffa")
    assert unconfirmed.returncode == 1
    assert "non ancora confermate" in unconfirmed.stderr

    assert run(repository, "confirm-specs", "staffa").returncode == 0
    assert path.read_text(encoding="utf-8").startswith(filled)
    assert {item.name for item in path.parent.iterdir()} == {"specs.toml", "notes.md", "exports"}
    confirmed = run(repository, "check-specs", "staffa")
    assert confirmed.returncode == 0, confirmed.stderr
    assert "confermate" in confirmed.stdout

    path.write_text(path.read_text(encoding="utf-8").replace("80.0", "90.0"), encoding="utf-8")
    changed = run(repository, "check-specs", "staffa")
    assert changed.returncode == 1
    assert "cambiate dopo la conferma" in changed.stderr


def test_missing_specs_file_is_an_expected_error(repository: Path) -> None:
    (repository / "projects/vuoto").mkdir(parents=True)

    result = run(repository, "check-specs", "vuoto")

    assert result.returncode == 1
    assert result.stderr.startswith("Errore: impossibile leggere")
