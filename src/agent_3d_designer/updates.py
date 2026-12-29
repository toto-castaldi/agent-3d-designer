"""Automatic update of SolidCraft and Blender, started with the agent.

A detached worker looks for newer stable versions, installs them beside the ones in use and then
moves a symbolic link. SolidCraft moves only after the integration tests of the project pass with
the new version. The state belongs to the computer, not to the repository, because every clone
uses the same programs.
"""

import fcntl
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from agent_3d_designer import solidcraft
from agent_3d_designer.errors import Agent3dError

SOLIDCRAFT_RELEASES = "https://github.com/tangency-labs/solidcraft/releases"
BLENDER_RELEASES = "https://download.blender.org/release"
NETWORK_TIMEOUT_SECONDS = 30
TEST_TIMEOUT_SECONDS = 1200
PARALLEL_TESTS = 3
STATE_FILE = "updates.json"
LOG_FILE = "updates.log"
LOCK_FILE = "updates.lock"

FAILURES = (
    Agent3dError,
    OSError,
    http.client.HTTPException,
    subprocess.SubprocessError,
    tarfile.TarError,
)

type Version = tuple[int, int, int]


@dataclass
class State:
    """What the updates remember between sessions."""

    enabled: bool = True
    # Version of SolidCraft -> why it was not adopted.
    rejected: dict[str, str] = field(default_factory=dict)
    # Messages that the maker has not seen yet.
    notices: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Program:
    """A program of SolidCraft, with its link in ~/.local/bin."""

    link: str
    archive: str
    folder: str
    executable: str


CLI = Program("solidcraft-cli", "solidcraft-cli-{}-linux-x86_64.tar.gz", "cli", "solidcraft-cli")
APP = Program("solidcraft", "solidcraft-{}-linux-x86_64.tar.gz", "app", "bin/solidcraft")


# Versions and published lists


def parse_version(text: str) -> Version | None:
    """Return a stable X.Y.Z version; anything else, such as a nightly, is None."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", text)
    return (int(match[1]), int(match[2]), int(match[3])) if match else None


def is_newer(candidate: str, installed: str) -> bool:
    new, old = parse_version(candidate), parse_version(installed)
    return new is not None and old is not None and new > old


def release_version(url: str) -> str:
    """Return the version of the page to which GitHub sends who asks for the latest release."""
    match = re.search(r"/releases/tag/v(\d+\.\d+\.\d+)$", url)
    if match is None:
        raise Agent3dError(f"ultima versione di SolidCraft non riconosciuta: {url}")
    return match[1]


def published_checksum(sums: str, name: str) -> str:
    """Return the SHA-256 of `name` in a list written by sha256sum."""
    for line in sums.splitlines():
        digest, _, file = line.strip().partition(" ")
        if file.strip().lstrip("*") == name and re.fullmatch(r"[0-9a-f]{64}", digest):
            return digest
    raise Agent3dError(f"somma di controllo di {name} non pubblicata")


def blender_series(listing: str) -> list[str]:
    """Return the X.Y series in the page of the releases, newest first."""
    found = {(int(a), int(b)) for a, b in re.findall(r'href="Blender(\d+)\.(\d+)/"', listing)}
    return [f"{major}.{minor}" for major, minor in sorted(found, reverse=True)]


def newest_blender(listing: str) -> str | None:
    """Return the newest version with a Linux archive in the page of a series."""
    names = re.findall(r'href="blender-(\d+\.\d+\.\d+)-linux-x64\.tar\.xz"', listing)
    return max(names, key=lambda name: parse_version(name) or (0, 0, 0), default=None)


# State


def load_state(folder: Path) -> State:
    """Read the state; one that is missing or damaged is the initial one."""
    try:
        data = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
        return State(
            enabled=bool(data["enabled"]),
            rejected={str(key): str(value) for key, value in data["rejected"].items()},
            notices=[str(item) for item in data["notices"]],
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return State()


@contextmanager
def _changing_state(folder: Path) -> Iterator[State]:
    """Change the state while no other process does; the file is never half written."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{STATE_FILE}.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(folder)
        yield state
        partial = folder / f"{STATE_FILE}.part"
        partial.write_text(json.dumps(vars(state), ensure_ascii=False, indent=2), encoding="utf-8")
        partial.replace(folder / STATE_FILE)


def set_enabled(folder: Path, enabled: bool) -> None:
    with _changing_state(folder) as state:
        state.enabled = enabled


def forget_rejected(folder: Path) -> None:
    with _changing_state(folder) as state:
        state.rejected.clear()


def is_running(folder: Path) -> bool:
    """Tell whether a worker is at work, in any clone."""
    try:
        with (folder / LOCK_FILE).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except OSError:
        return False
    return False


# Start of a session


def start_session(root: Path, folder: Path) -> list[str]:
    """Return the messages for the maker and start the worker, without waiting for it."""
    if not load_state(folder).enabled:
        return []
    with _changing_state(folder) as state:
        messages, state.notices = state.notices, []
    if is_running(folder):
        messages.append("Aggiornamento di SolidCraft o Blender in corso in background.")
        return messages
    with (folder / LOG_FILE).open("w") as log:
        subprocess.Popen(
            [str(Path(sys.executable).parent / "agent-3d"), "update-tools"],
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    return messages


def claude_hook_output(messages: list[str]) -> str:
    """Return the reply of a SessionStart hook: the maker and the agent both see the messages."""
    text = "\n".join(messages)
    context = f"Aggiornamento automatico degli strumenti, da riferire al maker:\n{text}"
    reply = {
        "systemMessage": text,
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context},
    }
    return json.dumps(reply, ensure_ascii=False)


# Worker


def update_all(root: Path, folder: Path, report: Callable[[str], None]) -> bool:
    """Update both programs; False if another worker is already doing it."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / LOCK_FILE).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        for name, update in (("SolidCraft", _update_solidcraft), ("Blender", _update_blender)):
            try:
                notice = update(root, folder, report)
            except FAILURES as error:
                # Also without network: the versions in use still work, so nobody is disturbed.
                report(f"{name}: aggiornamento non riuscito: {error}")
                continue
            if notice:
                report(notice)
                with _changing_state(folder) as state:
                    state.notices.append(notice)
    return True


def _update_solidcraft(root: Path, folder: Path, report: Callable[[str], None]) -> str | None:
    programs = Path.home() / ".local/bin"
    link = programs / CLI.link
    found = shutil.which(CLI.link)
    if found is not None and not (Path(found) == link and link.is_symlink()):
        report(f"SolidCraft: {found} non è gestito da questo automatismo.")
        return None
    notice = None
    if found is None:
        declared = solidcraft.SUPPORTED_VERSION
        report(f"SolidCraft manca: installo la {declared}.")
        _point(link, _install_solidcraft(CLI, declared, folder))
        notice = f"SolidCraft {declared} installato. Riconnetti il server MCP solidcraft."
    installed = _solidcraft_version(link)
    latest = release_version(_final_url(f"{SOLIDCRAFT_RELEASES}/latest"))
    if not is_newer(latest, installed):
        report(f"SolidCraft {installed}: aggiornato.")
        return notice
    if latest in load_state(folder).rejected:
        report(f"SolidCraft {latest}: già provato e non adottato.")
        return notice

    report(f"SolidCraft {latest}: scarico e provo.")
    candidate = _install_solidcraft(CLI, latest, folder)
    if _solidcraft_version(candidate) != latest:
        raise Agent3dError(f"il programma scaricato non è la {latest}")
    if latest != solidcraft.SUPPORTED_VERSION:
        failed = _failing_tests(root, candidate.parent, latest, _test_files(root), report)
        # What fails with the version in use too says nothing about the new one.
        if failed and _failing_tests(root, link.resolve().parent, installed, failed, report):
            raise Agent3dError(f"prova della {latest} non conclusa: i test falliscono comunque")
        if failed:
            reason = "test non superati: " + ", ".join(failed)
            with _changing_state(folder) as state:
                state.rejected[latest] = reason
            return f"SolidCraft {latest} non adottato, resta la {installed}: {reason}."
    app = programs / APP.link
    # The window must open the files written by the new version, so the two move together.
    new_app = _install_solidcraft(APP, latest, folder) if app.is_symlink() else None
    solidcraft.adopt_version(folder, latest)
    _point(link, candidate)
    if new_app is not None:
        _point(app, new_app)
    return (
        f"SolidCraft aggiornato dalla {installed} alla {latest}, dopo i test di integrazione. "
        "Se era già aperto, riconnetti il server MCP solidcraft."
    )


def _update_blender(root: Path, folder: Path, report: Callable[[str], None]) -> str | None:
    found = shutil.which("blender")
    if found is None:
        report("Blender non è installato: è facoltativo.")
        return None
    home = Path(found).resolve().parent
    match = re.fullmatch(r"blender-(\d+\.\d+\.\d+)-linux-x64", home.name)
    if match is None or not os.access(home.parent, os.W_OK):
        report(f"Blender: {found} non è gestito da questo automatismo.")
        return None
    link = home.parent / "blender"
    # The PATH may still name an old folder after an update.
    installed = max(
        (path.name.split("-")[1] for path in home.parent.glob("blender-*.*.*-linux-x64")),
        key=lambda name: parse_version(name) or (0, 0, 0),
    )
    latest = _latest_blender()
    if not is_newer(latest, installed):
        report(f"Blender {installed}: aggiornato.")
        if link.is_symlink() or not link.exists():
            _point(link, home.parent / f"blender-{installed}-linux-x64")
        return None
    report(f"Blender {latest}: scarico.")
    name = f"blender-{latest}-linux-x64"
    base = f"{BLENDER_RELEASES}/Blender{latest.rpartition('.')[0]}"
    sums = _read_url(f"{base}/blender-{latest}.sha256")
    archive = f"{name}.tar.xz"
    target = home.parent / name
    _install(f"{base}/{archive}", published_checksum(sums, archive), target, folder)
    _output(target / "blender", "--version")
    notice = f"Blender aggiornato dalla {installed} alla {latest} in {target}."
    if link.exists() and not link.is_symlink():
        return f"{notice} Metti questa cartella nel PATH."
    _point(link, target)
    if Path(found).parent != link:
        notice += f" Per usarlo metti {link} nel PATH al posto di {Path(found).parent}."
    return notice


def _latest_blender() -> str:
    for series in blender_series(_read_url(f"{BLENDER_RELEASES}/")):
        # A series still in development has a page without final archives.
        version = newest_blender(_read_url(f"{BLENDER_RELEASES}/Blender{series}/"))
        if version is not None:
            return version
    raise Agent3dError("ultima versione di Blender non riconosciuta")


def _test_files(root: Path) -> list[str]:
    files = sorted(path.name for path in (root / "tests/integration").glob("test_*.py"))
    if not files:
        raise Agent3dError("test di integrazione non trovati")
    return files


def _failing_tests(
    root: Path, programs: Path, version: str, files: list[str], report: Callable[[str], None]
) -> list[str]:
    """Run the test files with the SolidCraft in `programs`, in a clean copy of the repository."""
    with tempfile.TemporaryDirectory(prefix="agent-3d-update-") as temporary:
        copy, state = Path(temporary, "repository"), Path(temporary, "state")
        _output("git", "clone", "--quiet", str(root), str(copy))
        solidcraft.adopt_version(state / solidcraft.STATE_NAME, version)
        environment = {
            **{key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"},
            "PATH": f"{programs}{os.pathsep}{os.environ.get('PATH', '')}",
            "XDG_STATE_HOME": str(state),
        }
        _output("uv", "sync", "--quiet", cwd=copy, env=environment)

        def passes(file: str) -> bool:
            pytest = ["pytest", "-q", "-m", "integration", "-p", "no:cacheprovider"]
            result = subprocess.run(
                ["nice", "uv", "run", "--no-sync", *pytest, f"tests/integration/{file}"],
                cwd=copy,
                env=environment,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=TEST_TIMEOUT_SECONDS,
            )
            report(f"SolidCraft {version}, {file}: {result.stdout.strip()[-2000:]}")
            return result.returncode == 0

        with ThreadPoolExecutor(PARALLEL_TESTS) as pool:
            return [file for file, ok in zip(files, pool.map(passes, files), strict=True) if not ok]


# Installation


def _install_solidcraft(program: Program, version: str, folder: Path) -> Path:
    """Install a program beside the other versions, if it is not there, and return its path."""
    target = Path.home() / f".local/opt/solidcraft-{version}" / program.folder
    if not (target / program.executable).is_file():
        archive = program.archive.format(version)
        base = f"{SOLIDCRAFT_RELEASES}/download/v{version}"
        digest = published_checksum(_read_url(f"{base}/SHA256SUMS.txt"), archive)
        _install(f"{base}/{archive}", digest, target, folder)
    return target / program.executable


def _solidcraft_version(program: Path) -> str:
    return _output(program, "--version").strip().rpartition(" ")[2]


def _install(url: str, digest: str, target: Path, folder: Path) -> None:
    """Download an archive, check it and put the only folder that it contains in `target`."""
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    # On the same disk as the target, so that the last step is a rename: all or nothing.
    with tempfile.TemporaryDirectory(prefix=".update-", dir=target.parent) as temporary:
        archive, content = Path(temporary, "archive"), Path(temporary, "content")
        actual = hashlib.sha256()
        with _open_url(url) as reply, archive.open("wb") as file:
            while block := reply.read(1 << 20):
                actual.update(block)
                file.write(block)
        if actual.hexdigest() != digest:
            raise Agent3dError(f"somma di controllo diversa da quella pubblicata: {url}")
        with tarfile.open(archive) as packed:
            packed.extractall(content, filter="data")
        folders = list(content.iterdir())
        if len(folders) != 1 or not folders[0].is_dir():
            raise Agent3dError(f"contenuto inatteso: {url}")
        folders[0].rename(target)


def _point(link: Path, target: Path) -> None:
    """Make `link` point to `target` in one step: who starts the program always finds one."""
    link.parent.mkdir(parents=True, exist_ok=True)
    partial = link.with_name(f".{link.name}.part")
    partial.unlink(missing_ok=True)
    partial.symlink_to(target)
    partial.replace(link)


def _open_url(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "agent-3d-update"})
    reply = urllib.request.urlopen(request, timeout=NETWORK_TIMEOUT_SECONDS)
    if not reply.url.startswith("https://"):
        reply.close()
        raise Agent3dError(f"indirizzo non sicuro: {reply.url}")
    return reply


def _read_url(url: str) -> str:
    with _open_url(url) as reply:
        return str(reply.read().decode("utf-8"))


def _final_url(url: str) -> str:
    with _open_url(url) as reply:
        return str(reply.url)


def _output(
    *command: str | Path, cwd: Path | None = None, env: dict[str, str] | None = None
) -> str:
    result = subprocess.run(
        [str(part) for part in command],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=TEST_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise Agent3dError(f"{command[0]} non riuscito: {result.stderr.strip()[-500:]}")
    return result.stdout


def log_line(message: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}", flush=True)
