"""The naming rule shared by the commands that take a project name."""

from pathlib import Path

import pytest

from agent_3d_designer.cli import main

pytestmark = pytest.mark.integration


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path.resolve() / "copy"
    # The folder exists, so only the naming rule can refuse it.
    (root / "projects" / "Staffa Mensola").mkdir(parents=True)
    (root / "projects" / "staffa").mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    (root / ".active-project").write_text("staffa\n")
    monkeypatch.chdir(root)
    return root


def snapshot(folder: Path) -> dict[Path, str | None]:
    return {path: path.read_text() if path.is_file() else None for path in folder.rglob("*")}


@pytest.mark.parametrize("command", ["new", "use"])
@pytest.mark.parametrize(
    ("name", "suggestion"),
    [
        ("Staffa Mensola", "staffa-mensola"),
        ("../staffa", "staffa"),
        ("/tmp", "tmp"),
        ("a\\b", "a-b"),
        ("staffa\n", "staffa"),
        ("..", None),
        ("", None),
    ],
)
def test_invalid_name_is_refused_and_changes_nothing(
    repository: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
    name: str,
    suggestion: str | None,
) -> None:
    before = snapshot(repository.parent)

    assert main([command, name]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "nome di progetto non valido" in captured.err
    if suggestion is None:
        assert "Forma corretta" not in captured.err
    else:
        assert captured.err.endswith(f"Forma corretta: {suggestion}\n")
    assert snapshot(repository.parent) == before


def test_valid_name_is_accepted_by_both_commands(repository: Path) -> None:
    assert main(["new", "vite-m3"]) == 0
    assert main(["use", "vite-m3"]) == 0

    assert (repository / ".active-project").read_text() == "vite-m3\n"
