"""The only access point to SolidCraft."""

import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

from agent_3d_designer.errors import Agent3dError

SUPPORTED_VERSION = "0.73.0"
EXECUTABLE = "solidcraft-cli"
VERSION_TIMEOUT_SECONDS = 30
COMMAND_TIMEOUT_SECONDS = 300

INSTALL_HINT = f"Installa SolidCraft {SUPPORTED_VERSION} come indicato in README.md."


@dataclass(frozen=True)
class Parameter:
    """A parameter of a source model; `value` is in millimetres when it is a length."""

    name: str
    value: float
    unit: str
    expression: str
    error: str | None = None
    # A user parameter has a name chosen by who models; the others are inputs of a feature.
    is_user: bool = True
    uses: tuple[str, ...] = ()
    used_by: tuple[str, ...] = ()


def read_version_output() -> str:
    """Return what the installed SolidCraft CLI prints for `--version`."""
    return _run("--version", timeout=VERSION_TIMEOUT_SECONDS, hint=f" {INSTALL_HINT}")


def check_version(read_output: Callable[[], str] = read_version_output) -> str:
    """Return the installed version, or fail if it is not the supported one."""
    output = read_output().strip()
    match = re.fullmatch(rf"{re.escape(EXECUTABLE)} (\S+)", output)
    if match is None:
        raise Agent3dError(f"Versione di SolidCraft non riconosciuta: {output!r}. {INSTALL_HINT}")
    installed = match.group(1)
    if installed != SUPPORTED_VERSION:
        raise Agent3dError(
            f"SolidCraft {installed} non è supportato: serve la {SUPPORTED_VERSION}. {INSTALL_HINT}"
        )
    return installed


def mcp_server_command(project: Path) -> list[str]:
    """Return the command of a windowless MCP server confined to `project`."""
    return [
        EXECUTABLE,
        "mcp",
        "--headless",
        "--allow-path",
        str(project),
        "--require-allow-path",
    ]


def run_mcp_server(project: Path, working_folder: Path) -> NoReturn:
    """Replace this process with the MCP server, which then owns stdin and stdout."""
    command = mcp_server_command(project)
    try:
        os.chdir(working_folder)
        os.execvp(command[0], command)
    except OSError as error:
        raise Agent3dError(f"Avvio di {EXECUTABLE} non riuscito: {error}.") from error


def read_parameters(source: Path) -> list[Parameter]:
    """Return every parameter of a source model, without changing it."""
    reply = _run_json("exec", "--in", str(source), "parameters.list")
    try:
        return [
            Parameter(
                name=item["name"],
                value=float(item["value"]),
                unit=item["unit"],
                expression=item["expression"],
                error=item["error"],
                is_user=item["source"] == "user",
                uses=tuple(item["uses"]),
                used_by=tuple(item["used_by"]),
            )
            for item in reply["parameters"]
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise Agent3dError(f"Parametri di {source} non leggibili: {error!r}.") from error


def count_bodies(source: Path) -> int:
    """Rebuild a source model and return its bodies; a feature that fails is an error."""
    count = _run_json("run", "--in", str(source)).get("body_count")
    if not isinstance(count, int):
        raise Agent3dError(f"Numero di corpi di {source} non leggibile.")
    return count


def render(source: Path, image: Path, view: str) -> None:
    """Draw a view of a source model. SolidCraft also draws broken models: check them before."""
    _run("snapshot", "--in", str(source), "--out", str(image), "--view", view)


def _run(*args: str, timeout: int = COMMAND_TIMEOUT_SECONDS, hint: str = "") -> str:
    """Run the CLI and return its standard output, or fail with what it reported."""
    name = f"{EXECUTABLE} {args[0]}"
    try:
        result = subprocess.run(
            [EXECUTABLE, *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True,
        )
    except FileNotFoundError as error:
        raise Agent3dError(
            f"SolidCraft non trovato: {EXECUTABLE} non è nel PATH. {INSTALL_HINT}"
        ) from error
    except subprocess.TimeoutExpired as error:
        raise Agent3dError(f"{name} non ha risposto entro {timeout} secondi.") from error
    except subprocess.CalledProcessError as error:
        reason = (error.stderr or "").strip() or str(error)
        raise Agent3dError(f"{name} non riuscito: {reason}.{hint}") from error
    except OSError as error:
        raise Agent3dError(f"{name} non riuscito: {error}.{hint}") from error
    return result.stdout


def _run_json(*args: str) -> dict[str, Any]:
    output = _run(*args)
    try:
        reply = json.loads(output)
    except ValueError as error:
        raise Agent3dError(f"Risposta di {EXECUTABLE} {args[0]} non leggibile.") from error
    if not isinstance(reply, dict):
        raise Agent3dError(f"Risposta di {EXECUTABLE} {args[0]} non leggibile.")
    return reply
