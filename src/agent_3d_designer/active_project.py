"""The active 3D project: the only folder the CAD driven by an agent may write to."""

from pathlib import Path

from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import PROJECTS_DIR, validate_name

ACTIVE_PROJECT_FILE = ".active-project"


def project_folder(root: Path, name: str) -> Path:
    """Return the real folder of a project, refusing links that leave `projects/`."""
    validate_name(name)
    projects = (root / PROJECTS_DIR).resolve()
    folder = projects / name
    if not folder.is_dir():
        raise Agent3dError(f"Il progetto {name!r} non esiste in {PROJECTS_DIR}/.")
    if folder.resolve() != folder:
        raise Agent3dError(
            f"{PROJECTS_DIR}/{name} è un collegamento a un'altra cartella: non può essere attivo."
        )
    return folder


def set_active_project(root: Path, name: str) -> Path:
    """Write the active project to the local file, after checking that it is usable."""
    folder = project_folder(root, name)
    (root / ACTIVE_PROJECT_FILE).write_text(f"{name}\n", encoding="utf-8")
    return folder


def get_active_project(root: Path) -> Path:
    """Return the folder of the active project."""
    try:
        name = (root / ACTIVE_PROJECT_FILE).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        name = ""
    if not name:
        raise Agent3dError(
            "Nessun progetto attivo. Impostalo con: uv run agent-3d use <nome>, "
            "poi riconnetti il server MCP."
        )
    return project_folder(root, name)
