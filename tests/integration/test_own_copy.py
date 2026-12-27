"""A maker's own copy, as described in docs/guide.md, with the real git and filesystem."""

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
REPOSITORY = Path(__file__).resolve().parents[2]
OWN = "mia-piastra"
EXAMPLE = "esempio-guida"


def git(folder: Path, *args: str) -> str:
    identity = ("-c", "user.name=Test", "-c", "user.email=test@example.invalid")
    result = subprocess.run(
        ["git", *identity, *args], cwd=folder, capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def agent_3d(folder: Path, *args: str) -> str:
    result = subprocess.run([COMMAND, *args], cwd=folder, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


def commit_all(folder: Path) -> None:
    git(folder, "add", "--all")
    git(folder, "commit", "-m", "test")


def update(copy: Path) -> None:
    git(copy, "fetch", "upstream")
    git(copy, "merge", "--no-edit", "upstream/main")


@pytest.fixture
def original(tmp_path: Path) -> Path:
    """This repository as it is now, with one example project instead of its real ones."""
    folder = tmp_path / "original"
    folder.mkdir()
    git(folder, "init", "--initial-branch=main")
    listed = git(REPOSITORY, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for name in filter(None, listed.split("\0")):
        if name.startswith("projects/"):
            continue  # the real projects must not decide the outcome of the tests
        source, target = REPOSITORY / name, folder / name
        if not source.is_file():
            continue  # deleted in the working tree, or a link to a folder
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    agent_3d(folder, "new", EXAMPLE)
    commit_all(folder)
    return folder


@pytest.fixture
def copy(original: Path, tmp_path: Path) -> Path:
    """The maker's copy, with a project of their own already committed."""
    folder = tmp_path / "copy"
    git(tmp_path, "clone", "-o", "upstream", str(original), str(folder))
    agent_3d(folder, "new", OWN)
    agent_3d(folder, "use", OWN)
    project = folder / "projects" / OWN
    for generated in ("model.sc", "checks.toml", "verification.toml"):
        (project / generated).write_text("maker")
    (project / "renders").mkdir()
    (project / "renders/iso.png").write_text("maker")
    for extension in ("stl", "3mf", "step"):
        (project / f"exports/{OWN}.{extension}").write_text("maker")
    commit_all(folder)
    return folder


def release_update(original: Path) -> None:
    """Change tools, documents and the example, and add another example."""
    for name in ("README.md", "CHANGELOG.md", "src/agent_3d_designer/cli.py"):
        with (original / name).open("a") as file:
            file.write("\n# update\n")
    (original / "projects" / EXAMPLE / "notes.md").write_text("update\n")
    agent_3d(original, "new", "esempio-nuovo")
    commit_all(original)


def test_own_project_adds_only_its_sources_to_git(copy: Path) -> None:
    changed = git(copy, "diff", "--name-only", "upstream/main", "HEAD").split()

    names = ("checks.toml", "exports/.gitkeep", "model.sc", "notes.md", "specs.toml")
    assert changed == [f"projects/{OWN}/{name}" for name in (*names, "verification.toml")]


def test_update_merges_without_touching_own_project(original: Path, copy: Path) -> None:
    release_update(original)

    update(copy)

    assert git(copy, "status", "--porcelain") == ""
    assert (copy / "README.md").read_text() == (original / "README.md").read_text()
    assert (copy / "projects" / EXAMPLE / "notes.md").read_text() == "update\n"
    assert (copy / "projects/esempio-nuovo").is_dir()
    assert (copy / "projects" / OWN / "model.sc").read_text() == "maker"


def test_hidden_example_stays_hidden_after_an_update(original: Path, copy: Path) -> None:
    git(copy, "sparse-checkout", "set", "--no-cone", "/*", f"!/projects/{EXAMPLE}/")
    assert not (copy / "projects" / EXAMPLE).exists()
    assert EXAMPLE not in agent_3d(copy, "list")
    release_update(original)

    update(copy)

    assert git(copy, "status", "--porcelain") == ""
    assert not (copy / "projects" / EXAMPLE).exists()
    assert (copy / "projects" / OWN / "model.sc").read_text() == "maker"

    git(copy, "sparse-checkout", "add", "!/projects/esempio-nuovo/")
    assert [path.name for path in (copy / "projects").iterdir()] == [OWN]

    git(copy, "sparse-checkout", "disable")
    assert (copy / "projects" / EXAMPLE / "notes.md").read_text() == "update\n"
