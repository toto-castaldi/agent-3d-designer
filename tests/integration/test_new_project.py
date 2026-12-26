import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import create_project

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path / "repository"
    (root / "src/agent_3d_designer").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    return root


def snapshot(folder: Path) -> dict[str, bytes | None]:
    return {
        str(path.relative_to(folder)): path.read_bytes() if path.is_file() else None
        for path in folder.rglob("*")
    }


def run_new(name: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, "new", name], cwd=cwd, capture_output=True, text=True)


def test_command_creates_the_documented_structure(repository: Path) -> None:
    # From a subfolder: the project still goes in the repository's projects/.
    result = run_new("staffa-mensola", cwd=repository / "src")

    assert result.returncode == 0, result.stderr
    project = repository / "projects/staffa-mensola"
    assert str(project) in result.stdout
    assert snapshot(project).keys() == {"specs.toml", "notes.md", "exports", "exports/.gitkeep"}
    assert tomllib.loads((project / "specs.toml").read_text(encoding="utf-8"))["unit"] == "mm"


def test_invalid_name_changes_nothing(repository: Path) -> None:
    before = snapshot(repository)

    result = run_new("Staffa Mensola", cwd=repository)

    assert result.returncode == 1
    assert "staffa-mensola" in result.stderr
    assert snapshot(repository) == before


def test_existing_project_is_left_untouched(repository: Path) -> None:
    project = create_project(repository, "staffa")
    (project / "specs.toml").write_text('unit = "mm"\n# compilato\n', encoding="utf-8")
    before = snapshot(repository)

    result = run_new("staffa", cwd=repository)

    assert result.returncode == 1
    assert "esiste già" in result.stderr
    assert snapshot(repository) == before


def test_command_outside_the_repository_is_refused(tmp_path: Path) -> None:
    result = run_new("staffa", cwd=tmp_path)

    assert result.returncode == 1
    assert "non è dentro una copia del repository" in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_failed_write_leaves_no_partial_project(
    repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: object, **kwargs: object) -> int:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_text", fail)

    with pytest.raises(Agent3dError, match="No space left"):
        create_project(repository, "staffa")

    assert list((repository / "projects").iterdir()) == []
