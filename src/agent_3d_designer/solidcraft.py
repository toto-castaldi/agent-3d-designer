"""The only access point to SolidCraft."""

import os
import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

from agent_3d_designer.errors import Agent3dError

SUPPORTED_VERSION = "0.73.0"
EXECUTABLE = "solidcraft-cli"
VERSION_TIMEOUT_SECONDS = 30

INSTALL_HINT = f"Installa SolidCraft {SUPPORTED_VERSION} come indicato in README.md."


def read_version_output() -> str:
    """Return what the installed SolidCraft CLI prints for `--version`."""
    try:
        result = subprocess.run(
            [EXECUTABLE, "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=VERSION_TIMEOUT_SECONDS,
            check=True,
        )
    except FileNotFoundError as error:
        raise Agent3dError(
            f"SolidCraft non trovato: {EXECUTABLE} non è nel PATH. {INSTALL_HINT}"
        ) from error
    except subprocess.TimeoutExpired as error:
        raise Agent3dError(
            f"{EXECUTABLE} --version non ha risposto entro {VERSION_TIMEOUT_SECONDS} secondi."
        ) from error
    except (OSError, subprocess.CalledProcessError) as error:
        raise Agent3dError(
            f"{EXECUTABLE} --version non riuscito: {error}. {INSTALL_HINT}"
        ) from error
    return result.stdout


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
