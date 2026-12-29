"""The only access point to SolidCraft."""

import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any, NoReturn

from agent_3d_designer.errors import Agent3dError

SUPPORTED_VERSION = "0.73.0"
EXECUTABLE = "solidcraft-cli"
# Folder of the state of this computer, shared by all the clones.
STATE_NAME = "agent-3d-designer"
ADOPTED_FILE = "solidcraft-adopted"
VERSION_TIMEOUT_SECONDS = 30
COMMAND_TIMEOUT_SECONDS = 300
# The finest mesh that the CLI accepts to write.
MIN_CHORD_MM = 0.001

type Vector = tuple[float, float, float]

INSTALL_HINT = f"Installa SolidCraft {SUPPORTED_VERSION} come indicato in README.md."


@dataclass(frozen=True)
class Parameter:
    """A parameter of a source model; lengths are in millimetres and angles in degrees."""

    name: str
    value: float
    unit: str
    expression: str
    error: str | None = None
    # A user parameter has a name chosen by who models; the others are inputs of a feature.
    is_user: bool = True
    uses: tuple[str, ...] = ()
    used_by: tuple[str, ...] = ()


@dataclass(frozen=True)
class Body:
    """A body of a rebuilt model; an open one is a surface, not a solid."""

    name: str
    closed: bool
    minimum: Vector
    maximum: Vector
    # In mm³ and mm²; SolidCraft gives no volume for an open body.
    volume: float | None = None
    area: float | None = None


@dataclass(frozen=True)
class Face:
    """A face, by the name that it keeps when the parameters change.

    A plane has a normal, which points out of the material; a cylinder has a radius and the
    direction of its axis, and `point` is on the axis.
    """

    name: str
    point: Vector
    normal: Vector | None = None
    axis: Vector | None = None
    radius: float | None = None


@dataclass(frozen=True)
class Hole:
    """A hole, with the timeline feature that made it."""

    body: str
    feature: str
    diameter: float


class Geometry:
    """The measurements of a saved source model or of an export, all taken by SolidCraft."""

    def __init__(self, source: Path) -> None:
        self._source = source
        self._faces: dict[str, list[Face]] = {}

    @cached_property
    def bodies(self) -> list[Body]:
        """Rebuild the model and return its bodies; a feature that fails is an error."""
        reply = _run_json("eval", "--in", str(self._source))
        try:
            return [
                Body(
                    item["name"],
                    item["closed"] is True,
                    _vector(item["bbox"]["min"]),
                    _vector(item["bbox"]["max"]),
                    _optional_float(item.get("volume_mm3")),
                    _optional_float(item.get("area_mm2")),
                )
                for item in reply["bodies"]
            ]
        except (KeyError, TypeError, ValueError) as error:
            raise Agent3dError(f"Corpi di {self._source} non leggibili: {error!r}.") from error

    def faces(self, body: str) -> list[Face]:
        """Return the faces of a body."""
        if body not in self._faces:
            reply = self._exec("model.faces", {"body": body})
            try:
                self._faces[body] = [_face(item) for item in reply["faces"]]
            except (KeyError, TypeError, ValueError) as error:
                raise Agent3dError(f"Facce di {body} non leggibili: {error!r}.") from error
        return self._faces[body]

    @cached_property
    def holes(self) -> list[Hole]:
        """Return the holes of every body."""
        reply = self._exec("inspect.holes", {})
        try:
            if reply["unchecked"]:
                raise Agent3dError("SolidCraft non ha potuto cercare i fori in tutto il modello.")
            return [
                Hole(
                    item["body"],
                    (item.get("source_feature") or {}).get("name", ""),
                    float(item["diameter"]),
                )
                for item in reply["holes"]
            ]
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise Agent3dError(f"Fori di {self._source} non leggibili: {error!r}.") from error

    @cached_property
    def thinnest(self) -> dict[str, float]:
        """Return the smallest wall thickness found in each body."""
        reply = self._exec("inspect.thickness", {})
        try:
            if reply["complete"] is not True:
                raise Agent3dError("SolidCraft non ha potuto misurare lo spessore ovunque.")
            return {item["body"]: float(item["thinnest"]["thickness"]) for item in reply["bodies"]}
        except (KeyError, TypeError, ValueError) as error:
            raise Agent3dError(f"Spessori di {self._source} non leggibili: {error!r}.") from error

    def _exec(self, command: str, params: dict[str, Any]) -> dict[str, Any]:
        return _run_json("exec", "--in", str(self._source), command, json.dumps(params))


def read_version_output() -> str:
    """Return what the installed SolidCraft CLI prints for `--version`."""
    return _run("--version", timeout=VERSION_TIMEOUT_SECONDS, hint=f" {INSTALL_HINT}")


def state_folder() -> Path:
    """Return the folder of the state of this computer, which may not exist yet."""
    base = os.environ.get("XDG_STATE_HOME", "")
    return (Path(base) if base else Path.home() / ".local/state") / STATE_NAME


def adopted_versions() -> list[str]:
    """Return the versions that passed the integration tests on this computer."""
    try:
        return (state_folder() / ADOPTED_FILE).read_text(encoding="utf-8").split()
    except (OSError, UnicodeDecodeError):
        return []


def adopt_version(folder: Path, version: str) -> None:
    """Accept `version` on this computer, besides the supported one."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ADOPTED_FILE).open("a", encoding="utf-8") as file:
        file.write(f"{version}\n")


def check_version(
    read_output: Callable[[], str] = read_version_output,
    read_adopted: Callable[[], list[str]] = adopted_versions,
) -> str:
    """Return the installed version, or fail if it is neither the supported one nor adopted."""
    output = read_output().strip()
    match = re.fullmatch(rf"{re.escape(EXECUTABLE)} (\S+)", output)
    if match is None:
        raise Agent3dError(f"Versione di SolidCraft non riconosciuta: {output!r}. {INSTALL_HINT}")
    installed = match.group(1)
    if installed != SUPPORTED_VERSION and installed not in read_adopted():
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
    """Draw a view of a source model or of a STEP file.

    SolidCraft also draws broken models: check them before.
    """
    _run("snapshot", "--in", str(source), "--out", str(image), "--view", view)


def export_body(source: Path, body: str, file: Path, chord: float | None) -> None:
    """Write a body in the format of the extension.

    `chord`, in millimetres, is for meshes: without it SolidCraft uses its own, which is light
    enough for a browser and not meant for printing.
    """
    params: dict[str, Any] = {"path": str(file), "bodies": [body]}
    if chord is not None:
        # Shaping the triangles too would take much longer, for the same accuracy.
        params |= {"chord": chord, "curved_faces": "chord"}
    _run_json("exec", "--in", str(source), "file.export", json.dumps(params))


def _optional_float(value: Any) -> float | None:
    return None if value is None else float(value)


def _vector(value: Any) -> Vector:
    x, y, z = value
    return float(x), float(y), float(z)


def _face(item: dict[str, Any]) -> Face:
    cylinder = item.get("cylinder")
    if cylinder:
        return Face(
            item["name"],
            _vector(cylinder["origin"]),
            axis=_vector(cylinder["axis"]),
            radius=float(cylinder["radius"]),
        )
    normal = item.get("plane_normal")
    return Face(item["name"], _vector(item["point"]), normal=_vector(normal) if normal else None)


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
