"""Automatic updates with a real filesystem and processes; downloads and test runs are fake."""

import fcntl
import hashlib
import io
import json
import subprocess
import tarfile
import time
from pathlib import Path

import pytest

from agent_3d_designer import solidcraft, updates

pytestmark = pytest.mark.integration

REPOSITORY = Path(__file__).parents[2]
OLD, NEW = "0.73.0", "0.76.0"


class Reply(io.BytesIO):
    def __init__(self, content: bytes, url: str) -> None:
        super().__init__(content)
        self.url = url


class Computer:
    """A home with its programs, and the sites from which they are downloaded."""

    def __init__(self, home: Path) -> None:
        self.home = home
        self.state = home / ".local/state/agent-3d-designer"
        self.pages: dict[str, bytes] = {}
        self.requests: list[str] = []
        self.log: list[str] = []

    def open_url(self, url: str) -> Reply:
        self.requests.append(url)
        if url == f"{updates.SOLIDCRAFT_RELEASES}/latest":
            return Reply(b"", f"{updates.SOLIDCRAFT_RELEASES}/tag/v{NEW}")
        if url not in self.pages:
            raise OSError("rete assente")
        return Reply(self.pages[url], url)

    def publish(self, base: str, sums: str, archive: str, program: str, output: str) -> None:
        content = f"#!/bin/sh\necho {output}\n".encode()
        packed = io.BytesIO()
        with tarfile.open(fileobj=packed, mode="w:gz") as tar:
            info = tarfile.TarInfo(f"{archive.partition('.tar')[0]}/{program}")
            info.size, info.mode = len(content), 0o755
            tar.addfile(info, io.BytesIO(content))
        self.pages[f"{base}/{archive}"] = packed.getvalue()
        line = f"{hashlib.sha256(packed.getvalue()).hexdigest()}  {archive}\n".encode()
        self.pages[f"{base}/{sums}"] = self.pages.get(f"{base}/{sums}", b"") + line

    def program(self, path: str, output: str) -> Path:
        file = self.home / path
        file.parent.mkdir(parents=True)
        file.write_text(f"#!/bin/sh\necho {output}\n")
        file.chmod(0o755)
        return file

    def update(self) -> bool:
        return updates.update_all(REPOSITORY, self.state, self.log.append)

    @property
    def cad(self) -> str:
        link = self.home / ".local/bin/solidcraft-cli"
        return subprocess.run([link], capture_output=True, text=True, check=True).stdout.split()[1]


@pytest.fixture
def computer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Computer:
    computer = Computer(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", f"{tmp_path}/.local/bin:{tmp_path}/programs/blender:/usr/bin:/bin")
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setattr(updates, "_open_url", computer.open_url)
    for version in (OLD, NEW):
        base = f"{updates.SOLIDCRAFT_RELEASES}/download/v{version}"
        for program, output in ((updates.CLI, "solidcraft-cli"), (updates.APP, "solidcraft")):
            computer.publish(
                base,
                "SHA256SUMS.txt",
                program.archive.format(version),
                program.executable,
                f"{output} {version}",
            )
    return computer


@pytest.fixture
def installed(computer: Computer) -> Computer:
    cad = computer.program(f".local/opt/solidcraft-{OLD}/cli/solidcraft-cli", f"x {OLD}")
    updates._point(computer.home / ".local/bin/solidcraft-cli", cad)
    return computer


def tests_fail_with(monkeypatch: pytest.MonkeyPatch, *versions: str) -> None:
    def failing(root: Path, programs: Path, version: str, files: list[str], report: object) -> list:  # type: ignore[type-arg]
        return files[:1] if version in versions else []

    monkeypatch.setattr(updates, "_failing_tests", failing)


def test_new_solidcraft_is_adopted_after_the_tests(
    installed: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch)
    app = installed.program(f".local/opt/solidcraft-{OLD}/app/bin/solidcraft", f"x {OLD}")
    updates._point(installed.home / ".local/bin/solidcraft", app)

    assert installed.update()

    assert installed.cad == NEW
    assert NEW in str((installed.home / ".local/bin/solidcraft").resolve())
    assert solidcraft.check_version() == NEW
    assert app.is_file()
    assert (installed.home / f".local/opt/solidcraft-{OLD}/cli/solidcraft-cli").is_file()
    (notice,) = updates.load_state(installed.state).notices
    assert f"dalla {OLD} alla {NEW}" in notice


def test_solidcraft_that_fails_the_tests_is_not_adopted_nor_tried_again(
    installed: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch, NEW)
    installed.update()

    assert installed.cad == OLD
    assert NEW not in solidcraft.adopted_versions()
    (notice,) = updates.load_state(installed.state).notices
    assert "non adottato" in notice

    tests_fail_with(monkeypatch)
    installed.update()
    assert installed.cad == OLD

    updates.forget_rejected(installed.state)
    installed.update()
    assert installed.cad == NEW


def test_tests_that_fail_anyway_do_not_reject_the_new_version(
    installed: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch, OLD, NEW)

    installed.update()

    assert installed.cad == OLD
    assert updates.load_state(installed.state).rejected == {}


def test_missing_solidcraft_is_installed(
    computer: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch, NEW)

    computer.update()

    assert computer.cad == OLD


def test_solidcraft_installed_in_another_way_is_left_alone(
    computer: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = computer.program("other/solidcraft-cli", f"solidcraft-cli {OLD}")
    monkeypatch.setenv("PATH", f"{program.parent}:/usr/bin:/bin")

    computer.update()

    assert not (computer.home / ".local/bin/solidcraft-cli").exists()


@pytest.mark.parametrize("damage", ["different", "offline"])
def test_a_bad_or_missing_download_changes_nothing(
    installed: Computer, monkeypatch: pytest.MonkeyPatch, damage: str
) -> None:
    tests_fail_with(monkeypatch)
    url = next(url for url in installed.pages if f"cli-{NEW}" in url)
    if damage == "different":
        installed.pages[url] += b"x"
    else:
        installed.pages.clear()

    assert installed.update()

    assert installed.cad == OLD
    opt = installed.home / ".local/opt"
    assert [path.name for path in opt.glob(f"solidcraft-{NEW}/*")] == []
    assert updates.load_state(installed.state).notices == []


def test_only_one_update_works_at_a_time(installed: Computer) -> None:
    installed.state.mkdir(parents=True)
    with (installed.state / updates.LOCK_FILE).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)

        assert not installed.update()
        (message,) = updates.start_session(REPOSITORY, installed.state)

    assert "in corso" in message
    assert installed.requests == []


def publish_blender(computer: Computer, version: str) -> None:
    root = updates.BLENDER_RELEASES
    series = f"{root}/Blender{version.rpartition('.')[0]}"
    archive = f"blender-{version}-linux-x64.tar.xz"
    computer.pages[f"{root}/"] = b'<a href="Blender5.4/"><a href="Blender5.3/">'
    computer.pages.setdefault(f"{root}/Blender5.4/", b"")
    computer.pages[f"{series}/"] = f'<a href="{archive}">'.encode()
    computer.publish(series, f"blender-{version}.sha256", archive, "blender", f"Blender {version}")


def test_blender_is_updated_beside_the_old_one(
    installed: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch)
    old = installed.program("programs/blender-5.3.0-linux-x64/blender", "Blender 5.3.0")
    updates._point(installed.home / "programs/blender", old.parent)
    publish_blender(installed, "5.3.1")

    installed.update()

    link = installed.home / "programs/blender/blender"
    assert "5.3.1" in subprocess.run([link], capture_output=True, text=True, check=True).stdout
    assert old.is_file()
    assert any("Blender aggiornato" in item for item in updates.load_state(installed.state).notices)


def test_blender_is_not_installed_if_missing(
    installed: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    tests_fail_with(monkeypatch)
    publish_blender(installed, "5.3.1")

    installed.update()

    assert not (installed.home / "programs").exists()


def test_start_returns_at_once_and_gives_each_notice_once(
    computer: Computer, monkeypatch: pytest.MonkeyPatch
) -> None:
    computer.state.mkdir(parents=True)
    state = {"enabled": True, "rejected": {}, "notices": ["Aggiornato."]}
    (computer.state / updates.STATE_FILE).write_text(json.dumps(state))
    started: list[list[str]] = []
    monkeypatch.setattr(subprocess, "Popen", lambda args, **_: started.append(args))

    before = time.monotonic()
    assert updates.start_session(REPOSITORY, computer.state) == ["Aggiornato."]
    assert updates.start_session(REPOSITORY, computer.state) == []
    assert time.monotonic() - before < 1
    assert [args[1:] for args in started] == [["update-tools"]] * 2

    updates.set_enabled(computer.state, False)
    assert updates.start_session(REPOSITORY, computer.state) == []
    assert len(started) == 2


def test_both_agents_start_the_update() -> None:
    settings = json.loads((REPOSITORY / ".claude/settings.json").read_text())
    hooks = settings["hooks"]["SessionStart"][0]["hooks"]
    extension = (REPOSITORY / ".pi/extensions/update-tools/index.ts").read_text()

    assert any("agent-3d update-tools --startup claude-hook" in item["command"] for item in hooks)
    assert '"update-tools", "--startup", "text"' in extension
