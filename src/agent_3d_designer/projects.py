"""Creation of 3D projects: naming rule, standard structure and files on disk."""

import re
import shutil
import unicodedata
from pathlib import Path

PROJECTS_DIR = "projects"
SPECS_FILE = "specs.toml"
NOTES_FILE = "notes.md"
EXPORTS_DIR = "exports"

_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# The examples stay in comments: a new project must not contain any measure.
_SPECS_TEMPLATE = """\
# Specifiche del progetto 3D. Tutte le misure sono in millimetri.

unit = "mm"
description = ""

# Misure fornite dal maker, una riga per misura; tolerance è lo scarto ammesso (±).
# Esempio: larghezza = { value = 80.0, tolerance = 0.2 }
[measures]

# Misure proposte dall'agente e accettate dal maker, con il motivo.
# Esempio: spessore = { value = 4.0, tolerance = 0.2, reason = "rigidità della staffa" }
[assumptions]
"""


class ProjectError(Exception):
    """A project operation that cannot be done; the message is meant for the user."""


def suggest_name(name: str) -> str | None:
    """Return the closest valid name, or None if nothing usable is left."""
    decomposed = unicodedata.normalize("NFKD", name)
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", unaccented.lower()).strip("-") or None


def validate_name(name: str) -> None:
    """Raise ProjectError, with the correct form if there is one, unless the name is valid."""
    if _NAME_PATTERN.fullmatch(name):
        return
    message = (
        f"nome di progetto non valido: {name!r}. "
        "Usa solo lettere minuscole senza accenti, cifre e trattini singoli tra le parole."
    )
    suggestion = suggest_name(name)
    if suggestion:
        message += f" Forma corretta: {suggestion}"
    raise ProjectError(message)


def project_files(name: str) -> dict[str, str]:
    """Return the files of a new project, as relative path and content."""
    return {
        SPECS_FILE: _SPECS_TEMPLATE,
        NOTES_FILE: f"# Note — {name}\n",
        # Keeps the folder in git, where the exports themselves are ignored.
        f"{EXPORTS_DIR}/.gitkeep": "",
    }


def find_repository(start: Path) -> Path:
    """Return the repository that contains the start folder."""
    for folder in (start, *start.parents):
        if (folder / "pyproject.toml").is_file() and (folder / "src/agent_3d_designer").is_dir():
            return folder
    raise ProjectError(f"{start} non è dentro una copia del repository agent-3d-designer.")


def create_project(repository: Path, name: str) -> Path:
    """Create projects/<name>/ and return it; on failure leave no partial project."""
    validate_name(name)
    project = repository / PROJECTS_DIR / name
    try:
        project.parent.mkdir(exist_ok=True)
        # Exclusive: it fails if anything with this name already exists.
        project.mkdir()
    except FileExistsError as error:
        if project.parent.is_dir():
            raise ProjectError(f"il progetto {name!r} esiste già in {project}.") from error
        raise ProjectError(f"{project.parent} esiste ma non è una cartella.") from error
    except OSError as error:
        raise ProjectError(f"impossibile creare {project}: {error.strerror}.") from error

    try:
        for relative_path, content in project_files(name).items():
            path = project / relative_path
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    except BaseException as error:
        shutil.rmtree(project, ignore_errors=True)
        if isinstance(error, OSError):
            raise ProjectError(f"impossibile creare {project}: {error.strerror}.") from error
        raise
    return project
