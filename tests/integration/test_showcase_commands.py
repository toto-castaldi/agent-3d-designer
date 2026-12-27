"""Showcase publication with the real git and filesystem; origin is a local bare repository."""

import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
GITHUB = "git@github.com:Some-Maker/copy.git"
ENTRY = "showcase/some-maker/staffa"


def git(folder: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def run(folder: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, *args], cwd=folder, capture_output=True, text=True)


def publish(
    folder: Path, *args: str, description: str = "Una staffa."
) -> subprocess.CompletedProcess[str]:
    text = ("--title", "Staffa", "--description", description)
    return run(folder, "showcase-publish", "staffa", *text, *args)


@pytest.fixture
def photo(tmp_path: Path) -> Path:
    path = tmp_path / "photo.png"
    Image.new("RGB", (40, 30), "red").save(path)
    return path


@pytest.fixture
def origin(tmp_path: Path) -> Path:
    folder = tmp_path / "origin.git"
    git(tmp_path, "init", "--bare", "--initial-branch=main", str(folder))
    return folder


@pytest.fixture
def copy(origin: Path, tmp_path: Path) -> Path:
    folder = tmp_path / "copy"
    folder.mkdir()
    git(folder, "init", "--initial-branch=main")
    git(folder, "config", "user.name", "Test")
    git(folder, "config", "user.email", "test@example.invalid")
    git(folder, "remote", "add", "origin", GITHUB)
    git(folder, "config", f"url.{origin}.insteadOf", GITHUB)
    (folder / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    assert run(folder, "new", "staffa").returncode == 0
    git(folder, "add", "--all")
    git(folder, "commit", "-m", "start")
    git(folder, "push", "-u", "origin", "main")
    return folder


def test_publish_pushes_one_commit_with_only_the_entry(
    copy: Path, origin: Path, photo: Path
) -> None:
    result = publish(copy, "--photo", str(photo))

    assert result.returncode == 0, result.stderr
    assert git(origin, "rev-list", "--count", "main") == "2"
    changed = git(origin, "diff", "--name-only", "main~1", "main").split()
    assert changed == [f"{ENTRY}/entry.toml", f"{ENTRY}/photo.jpg"]
    assert git(copy, "status", "--porcelain") == ""


def test_second_publication_updates_the_same_entry(copy: Path, origin: Path, photo: Path) -> None:
    assert publish(copy, "--photo", str(photo)).returncode == 0

    assert publish(copy, description="Testo nuovo.").returncode == 0

    changed = git(origin, "diff", "--name-only", "main~1", "main").split()
    assert changed == [f"{ENTRY}/entry.toml"]
    again = publish(copy, description="Testo nuovo.")
    assert again.returncode == 0 and "nessun commit" in again.stdout
    assert git(origin, "rev-list", "--count", "main") == "3"


def test_new_entry_needs_a_photo(copy: Path) -> None:
    result = publish(copy)

    assert result.returncode == 1 and "--photo" in result.stderr
    assert git(copy, "status", "--porcelain") == ""


@pytest.mark.parametrize("problem", ["branch", "dirty", "unpushed"])
def test_publish_refuses_a_main_that_is_not_ready(
    copy: Path, origin: Path, photo: Path, problem: str
) -> None:
    if problem == "branch":
        git(copy, "switch", "-c", "other")
    elif problem == "dirty":
        (copy / "note.txt").write_text("maker")
    else:
        git(copy, "commit", "--allow-empty", "-m", "local")
    before = git(copy, "rev-parse", "HEAD")

    result = publish(copy, "--photo", str(photo))

    assert result.returncode == 1 and "main" in result.stderr
    assert git(copy, "rev-parse", "HEAD") == before
    assert git(origin, "rev-list", "--count", "main") == "1"
    assert not (copy / "showcase").exists()


def test_failed_commit_leaves_no_trace(copy: Path, photo: Path) -> None:
    hook = copy / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)

    assert publish(copy, "--photo", str(photo)).returncode == 1

    assert git(copy, "status", "--porcelain") == ""
    assert not (copy / ENTRY / "entry.toml").exists()


def test_site_shows_only_the_entries_of_its_owner(copy: Path, photo: Path, tmp_path: Path) -> None:
    assert publish(copy, "--photo", str(photo)).returncode == 0

    own, other = tmp_path / "own", tmp_path / "other"
    assert run(copy, "showcase-build", str(own)).returncode == 0
    assert run(copy, "showcase-build", str(other), "--owner", "Original").returncode == 0

    assert sorted(path.name for path in own.iterdir()) == ["index.html", "staffa.jpg"]
    assert [path.name for path in other.iterdir()] == ["index.html"]


def test_updates_from_the_original_do_not_conflict(
    copy: Path, origin: Path, photo: Path, tmp_path: Path
) -> None:
    upstream = tmp_path / "upstream"
    git(tmp_path, "clone", str(origin), str(upstream))
    git(upstream, "config", "user.name", "Test")
    git(upstream, "config", "user.email", "test@example.invalid")
    # The original shows a project with the same name.
    entry = upstream / "showcase/original/staffa/entry.toml"
    entry.parent.mkdir(parents=True)
    entry.write_text('title = "Altra"\ndescription = "Altra"\n')
    git(upstream, "add", "--all")
    git(upstream, "commit", "-m", "upstream")
    before = git(upstream, "rev-parse", "HEAD")
    assert publish(copy, "--photo", str(photo)).returncode == 0

    git(copy, "remote", "add", "upstream", str(upstream))
    git(copy, "fetch", "upstream")
    git(copy, "merge", "--no-edit", "upstream/main")

    assert git(copy, "status", "--porcelain") == ""
    assert (copy / ENTRY / "photo.jpg").is_file()
    assert git(upstream, "rev-parse", "HEAD") == before
