"""Status of the 3D projects, always derived from their files and never stored."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from agent_3d_designer import specs, verification
from agent_3d_designer.active_project import project_folder
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import PROJECTS_DIR, SOURCE_FILE


class State(StrEnum):
    """The steps of a project, from the least to the most advanced."""

    SPECS_TO_COMPLETE = "specifiche da completare"
    SPECS_CONFIRMED = "specifiche confermate"
    MODEL_IN_PROGRESS = "modello in lavorazione"
    MODEL_VERIFIED = "modello verificato"


@dataclass(frozen=True)
class Status:
    state: State
    reason: str = ""


@dataclass(frozen=True)
class Project:
    name: str
    description: str
    status: Status


@dataclass(frozen=True)
class Unreadable:
    name: str
    problem: str


def assess(
    project_specs: specs.Specs, source: bytes | None, verification_file: bytes | None
) -> Status:
    """Return the status given by the files: the least advanced step wins."""
    reason = _specs_reason(project_specs)
    if reason:
        if source is not None:
            reason += ", modello presente"
        return Status(State.SPECS_TO_COMPLETE, reason)
    if source is None:
        return Status(State.SPECS_CONFIRMED)
    reason = _verification_reason(project_specs, source, verification_file)
    if reason:
        return Status(State.MODEL_IN_PROGRESS, reason)
    return Status(State.MODEL_VERIFIED)


def list_projects(root: Path) -> list[Project | Unreadable]:
    """Return every project of the repository, by name; an unreadable one does not stop the rest."""
    projects = root / PROJECTS_DIR
    try:
        names = sorted(
            entry.name
            for entry in projects.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        )
    except FileNotFoundError:
        return []
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {projects}: {error.strerror}.") from error
    return [_read_project(root, name) for name in names]


def read_status(project: Path) -> Status:
    """Return the status of a project folder, from its files as they are now."""
    return _assess_folder(project, specs.load_project(project))


def _assess_folder(folder: Path, project_specs: specs.Specs) -> Status:
    return assess(
        project_specs,
        _read_optional(folder / SOURCE_FILE),
        _read_optional(folder / verification.VERIFICATION_FILE),
    )


def _read_project(root: Path, name: str) -> Project | Unreadable:
    try:
        folder = project_folder(root, name)
        project_specs = specs.load_project(folder)
        status = _assess_folder(folder, project_specs)
    except Agent3dError as error:
        return Unreadable(name, str(error))
    return Project(name, _one_line(project_specs.get("description")), status)


def _specs_reason(project_specs: specs.Specs) -> str:
    problems = specs.find_problems(project_specs)
    if problems:
        return f"punti da sistemare: {len(problems)}"
    try:
        specs.check(project_specs)
    except Agent3dError:
        return "da riconfermare" if project_specs.get(specs.CONFIRMATION) else "da confermare"
    return ""


def _verification_reason(
    project_specs: specs.Specs, source: bytes, verification_file: bytes | None
) -> str:
    if verification_file is None:
        return "da verificare"
    try:
        result = verification.parse(verification_file)
    except Agent3dError:
        return f"da verificare, {verification.VERIFICATION_FILE} non leggibile"
    if not result.is_current(project_specs, source):
        return "da riverificare, modificato dopo la verifica"
    return "" if result.passed else "verifica non superata"


def _read_optional(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {path}: {error.strerror}.") from error


def _one_line(description: object) -> str:
    if not isinstance(description, str):
        return ""
    printable = "".join(char if char.isprintable() else " " for char in description)
    return " ".join(printable.split())
