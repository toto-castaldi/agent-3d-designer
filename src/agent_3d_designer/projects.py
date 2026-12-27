"""3D projects: repository folder, naming rule, standard structure and creation on disk."""

import re
import shutil
import tomllib
import unicodedata
from pathlib import Path

from agent_3d_designer.errors import Agent3dError

DISTRIBUTION_NAME = "agent-3d-designer"
PROJECTS_DIR = "projects"
SPECS_FILE = "specs.toml"
NOTES_FILE = "notes.md"
EXPORTS_DIR = "exports"
SOURCE_FILE = "model.sc"
RENDERS_DIR = "renders"
CHECKS_FILE = "checks.toml"

_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# The examples stay in comments: a new project must not contain any measure.
_SPECS_TEMPLATE = """\
# Specifiche del progetto 3D. Lunghezze in millimetri, angoli in gradi.

unit = "mm"
description = ""

# Misure necessarie ancora da chiedere al maker: che cosa serve sapere, mai un valore.
# Esempio: diametro_fori = "diametro delle viti da usare"
[missing]

# Misure dell'oggetto da accoppiare al pezzo, fornite dal maker: non si misurano sul modello.
# Esempio: diametro_palo = { value = 30.0, tolerance = 0.5 }
[object]

# Misure del pezzo fornite dal maker, una riga per misura; tolerance è lo scarto ammesso (±).
# tolerance_reason si aggiunge solo se la tolleranza è proposta dall'agente e accettata dal maker.
# Un angolo ha unit = "deg"; from è la misura dell'oggetto da cui la quota deriva, se c'è.
# Esempio: larghezza = { value = 80.0, tolerance = 0.2 }
# Esempio: inclinazione = { value = 20.0, tolerance = 0.5, unit = "deg" }
[measures]

# Misure del pezzo proposte dall'agente e accettate dal maker, con il motivo.
# Esempio: spessore = { value = 4.0, tolerance = 0.2, reason = "rigidità della staffa" }
# Esempio: foro = { value = 31.0, tolerance = 0.2, from = "diametro_palo", reason = "1 di agio" }
[assumptions]

# Vincoli di stampa. Se il maker dice di non averne: no_constraints = true
# Esempio: constraints = ["senza supporti", "piano di stampa 220 x 220 mm"]
[printing]
constraints = []
no_constraints = false

# Criteri di verifica: che cosa si misura sul modello e la misura o assunzione a cui rimanda,
# da cui vengono valore atteso e tolleranza. Una sezione [[criteria]] per criterio. Esempio:
# [[criteria]]
# check = "larghezza esterna lungo X"
# measure = "larghezza"
"""


def suggest_name(name: str) -> str | None:
    """Return the closest valid name, or None if nothing usable is left."""
    decomposed = unicodedata.normalize("NFKD", name)
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", unaccented.lower()).strip("-") or None


def validate_name(name: str) -> None:
    """Raise Agent3dError, with the correct form if there is one, unless the name is valid."""
    if _NAME_PATTERN.fullmatch(name):
        return
    message = (
        f"nome di progetto non valido: {name!r}. "
        "Usa solo lettere minuscole senza accenti, cifre e trattini singoli tra le parole."
    )
    suggestion = suggest_name(name)
    if suggestion:
        message += f" Forma corretta: {suggestion}"
    raise Agent3dError(message)


def project_files(name: str) -> dict[str, str]:
    """Return the files of a new project, as relative path and content."""
    return {
        SPECS_FILE: _SPECS_TEMPLATE,
        NOTES_FILE: f"# Note — {name}\n",
        # Keeps the folder in git, where the exports themselves are ignored.
        f"{EXPORTS_DIR}/.gitkeep": "",
    }


def find_repository(start: Path) -> Path:
    """Return the closest folder, from `start` upwards, that holds this repository."""
    for folder in (start, *start.parents):
        try:
            data = tomllib.loads((folder / "pyproject.toml").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        project = data.get("project")
        if isinstance(project, dict) and project.get("name") == DISTRIBUTION_NAME:
            return folder
    raise Agent3dError(f"{start} non è dentro una copia del repository {DISTRIBUTION_NAME}.")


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
            raise Agent3dError(f"il progetto {name!r} esiste già in {project}.") from error
        raise Agent3dError(f"{project.parent} esiste ma non è una cartella.") from error
    except OSError as error:
        raise Agent3dError(f"impossibile creare {project}: {error.strerror}.") from error

    try:
        for relative_path, content in project_files(name).items():
            path = project / relative_path
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    except BaseException as error:
        shutil.rmtree(project, ignore_errors=True)
        if isinstance(error, OSError):
            raise Agent3dError(f"impossibile creare {project}: {error.strerror}.") from error
        raise
    return project
