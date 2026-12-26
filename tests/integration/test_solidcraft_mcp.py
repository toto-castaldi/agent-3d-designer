"""The launcher used by the agents, with the real SolidCraft."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

REPOSITORY = Path(__file__).resolve().parents[2]
AGENT_3D = Path(sys.executable).parent / "agent-3d"
WINDOW_VARIABLES = {"DISPLAY", "WAYLAND_DISPLAY"}


def run_agent_3d(
    folder: Path, *args: str, stdin: str = "", path: str | None = None
) -> subprocess.CompletedProcess[str]:
    env = {name: value for name, value in os.environ.items() if name not in WINDOW_VARIABLES}
    if path is not None:
        env["PATH"] = path
    return subprocess.run(
        [str(AGENT_3D), *args],
        cwd=folder,
        env=env,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=120,
    )


def call_commands(folder: Path, *commands: tuple[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Run SolidCraft commands in one MCP session and return their results in order."""
    messages: list[dict[str, Any]] = [
        {
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"},
            },
        },
        {"method": "notifications/initialized"},
    ]
    for number, (command, params) in enumerate(commands, start=1):
        arguments = {"id": command, "params": params}
        messages.append(
            {
                "id": number,
                "method": "tools/call",
                "params": {"name": "call_command", "arguments": arguments},
            }
        )
    stdin = "".join(json.dumps({"jsonrpc": "2.0", **message}) + "\n" for message in messages)

    session = run_agent_3d(folder, "mcp", stdin=stdin)

    assert session.returncode == 0, session.stderr
    replies = {reply.get("id"): reply for reply in map(json.loads, session.stdout.splitlines())}
    return [replies[number]["result"] for number in range(1, len(commands) + 1)]


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    for name in ("staffa", "gancio"):
        (root / "projects" / name).mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    assert run_agent_3d(root, "use", "staffa").returncode == 0
    return root


def test_windowless_session_models_measures_and_saves(repository: Path) -> None:
    source = repository / "projects" / "staffa" / "prova.sc"

    box, measure, save = call_commands(
        repository,
        ("solid.box", {"length": 10, "width": 20, "height": 5}),
        ("inspect.measure", {}),
        ("file.save", {"path": "projects/staffa/prova.sc"}),
    )

    assert not any(result.get("isError") for result in (box, measure, save))
    body = json.loads(measure["content"][0]["text"])["bodies"][0]
    assert body["volume_mm3"] == pytest.approx(1000)
    assert source.stat().st_size > 0


def test_writes_outside_the_active_project_are_refused(repository: Path, tmp_path: Path) -> None:
    (repository / "projects" / "staffa" / "link").symlink_to(tmp_path)
    before = sorted(tmp_path.rglob("*"))
    outside = [
        str(tmp_path / "fuori.sc"),
        "fuori.sc",
        "projects/gancio/fuori.sc",
        "projects/staffa/../fuori.sc",
        "projects/staffa/link/fuori.sc",
    ]

    results = call_commands(
        repository,
        ("solid.box", {"length": 10, "width": 20, "height": 5}),
        *(("file.save", {"path": path}) for path in outside),
        ("file.export", {"path": str(tmp_path / "fuori.stl")}),
    )

    assert not results[0].get("isError")
    for result in results[1:]:
        assert result.get("isError") is True
        assert "outside the folders" in result["content"][0]["text"]
    assert sorted(tmp_path.rglob("*")) == before


def test_session_follows_the_active_project(repository: Path) -> None:
    assert run_agent_3d(repository, "use", "gancio").returncode == 0

    _, old, new = call_commands(
        repository,
        ("solid.box", {"length": 10, "width": 20, "height": 5}),
        ("file.save", {"path": "projects/staffa/prova.sc"}),
        ("file.save", {"path": "projects/gancio/prova.sc"}),
    )

    assert old.get("isError") is True
    assert not new.get("isError")
    assert (repository / "projects" / "gancio" / "prova.sc").is_file()


def test_server_does_not_start_without_an_active_project(repository: Path) -> None:
    (repository / ".active-project").unlink()

    result = run_agent_3d(repository, "mcp")

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Nessun progetto attivo" in result.stderr


def test_installed_version_is_the_supported_one(tmp_path: Path) -> None:
    result = run_agent_3d(tmp_path, "check-cad")

    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("command", ["check-cad", "mcp"])
def test_missing_or_different_solidcraft_is_reported(repository: Path, command: str) -> None:
    programs = repository / "bin"
    programs.mkdir()

    missing = run_agent_3d(repository, command, path=str(programs))
    assert missing.returncode == 1
    assert "SolidCraft non trovato" in missing.stderr

    fake = programs / "solidcraft-cli"
    fake.write_text("#!/bin/sh\necho solidcraft-cli 0.72.1\n")
    fake.chmod(0o755)
    different = run_agent_3d(repository, command, path=str(programs))
    assert different.returncode == 1
    assert "SolidCraft 0.72.1 non è supportato: serve la 0.73.0" in different.stderr


@pytest.mark.parametrize("config", [".mcp.json", ".pi/mcp.json"])
def test_agents_reach_solidcraft_only_through_the_launcher(config: str) -> None:
    server = json.loads((REPOSITORY / config).read_text())["mcpServers"]["solidcraft"]

    assert [server["command"], *server["args"]] == ["uv", "run", "--quiet", "agent-3d", "mcp"]
