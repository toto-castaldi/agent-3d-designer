import subprocess
from pathlib import Path
from typing import Any

import pytest

from agent_3d_designer import solidcraft
from agent_3d_designer.errors import Agent3dError


def test_supported_version_is_accepted() -> None:
    assert solidcraft.check_version(lambda: "solidcraft-cli 0.73.0\n") == "0.73.0"


@pytest.mark.parametrize("version", ["0.72.1", "0.73.1", "0.73.0-rc1", "1.0.0"])
def test_different_version_is_reported_with_both_versions(version: str) -> None:
    with pytest.raises(Agent3dError) as error:
        solidcraft.check_version(lambda: f"solidcraft-cli {version}\n", lambda: ["0.76.0"])

    assert version in str(error.value)
    assert "serve la 0.73.0" in str(error.value)


@pytest.mark.parametrize("output", ["", "0.73.0", "another-tool 0.73.0"])
def test_unknown_version_output_is_not_accepted(output: str) -> None:
    with pytest.raises(Agent3dError, match="non riconosciuta"):
        solidcraft.check_version(lambda: output)


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (FileNotFoundError(), "SolidCraft non trovato"),
        (PermissionError(), "non riuscito"),
        (subprocess.TimeoutExpired("solidcraft-cli", 30), "non ha risposto"),
        (subprocess.CalledProcessError(1, "solidcraft-cli"), "non riuscito"),
    ],
)
def test_cad_that_cannot_answer_is_reported(
    monkeypatch: pytest.MonkeyPatch, failure: Exception, message: str
) -> None:
    def fail(*args: Any, **kwargs: Any) -> None:
        raise failure

    monkeypatch.setattr(subprocess, "run", fail)

    with pytest.raises(Agent3dError, match=message):
        solidcraft.check_version()


def test_mcp_server_is_windowless_and_confined_to_the_project() -> None:
    assert solidcraft.mcp_server_command(Path("/repo/projects/staffa")) == [
        "solidcraft-cli",
        "mcp",
        "--headless",
        "--allow-path",
        "/repo/projects/staffa",
        "--require-allow-path",
    ]
