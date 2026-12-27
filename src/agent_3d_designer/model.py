"""Source model of a 3D project: comparison with the specs and renders."""

import math
from collections.abc import Mapping, Sequence
from pathlib import Path

from agent_3d_designer import solidcraft, specs
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import RENDERS_DIR, SOURCE_FILE
from agent_3d_designer.solidcraft import Parameter
from agent_3d_designer.specs import Quantity

RENDER_VIEWS = ("iso", "front", "top", "right")

# Far below any printable detail: it only absorbs the rounding of the expressions.
_ROUNDING = 1e-6


def find_differences(
    measures: Mapping[str, Quantity], parameters: Sequence[Parameter]
) -> list[str]:
    """Return every difference between the measures of the specs and the user parameters."""
    user = {parameter.name: parameter for parameter in parameters if parameter.is_user}
    differences = []
    for name, expected in measures.items():
        parameter = user.get(name)
        if parameter is None:
            differences.append(f"{name}: manca il parametro (nelle specifiche è {expected})")
        elif parameter.error:
            differences.append(f"{name}: il parametro ha un errore ({parameter.error})")
        elif parameter.unit != expected.unit:
            unit = parameter.unit or "nessuna"
            differences.append(
                f"{name}: l'unità del parametro deve essere {expected.unit}, non {unit}"
            )
        elif not math.isclose(parameter.value, expected.value, rel_tol=0, abs_tol=_ROUNDING):
            found, wanted = (
                specs.with_unit(f"{value:.10g}", expected.unit)
                for value in (parameter.value, expected.value)
            )
            differences.append(f"{name}: nel modello è {found}, nelle specifiche {wanted}")
        elif not _drives_geometry(name, user):
            differences.append(f"{name}: il parametro esiste ma la geometria non lo usa")
    for name, parameter in user.items():
        # Derived values and counts are fine; one typed in the model with a unit is unknown.
        if name not in measures and parameter.unit and not parameter.uses:
            differences.append(
                f"{name}: valore {parameter.expression} scritto nel modello "
                "ma assente dalle quote delle specifiche"
            )
    return differences


def check_project(project: Path) -> dict[str, Quantity]:
    """Return the measures of the confirmed specs, or fail if the source does not match them."""
    measures = specs.confirmed_measures(project)
    source = _usable_source(project)
    differences = find_differences(measures, solidcraft.read_parameters(source))
    if differences:
        raise Agent3dError(
            "\n- ".join([f"{SOURCE_FILE} non corrisponde alle specifiche:", *differences])
        )
    return measures


def render_paths(project: Path) -> list[Path]:
    """Return where the images of the source are, whether or not they exist."""
    return [project / RENDERS_DIR / f"{view}.png" for view in RENDER_VIEWS]


def render_project(project: Path) -> list[Path]:
    """Draw the saved source and return the images, replacing those of the previous version."""
    folder = project / RENDERS_DIR
    # The CLI writes anywhere: refuse a link that would lead it out of the project.
    if folder.is_symlink():
        raise Agent3dError(f"{folder} è un collegamento a un'altra cartella.")
    images = render_paths(project)
    try:
        folder.mkdir(exist_ok=True)
        # Removed first: after a failure no old image can be taken for the current model.
        for image in images:
            image.unlink(missing_ok=True)
    except OSError as error:
        raise Agent3dError(f"impossibile preparare {folder}: {error.strerror}.") from error

    source = _usable_source(project)
    for view, image in zip(RENDER_VIEWS, images, strict=True):
        solidcraft.render(source, image, view)
        if not image.is_file():
            raise Agent3dError(f"SolidCraft non ha creato {image}.")
    return images


def find_source(project: Path) -> Path:
    """Return the saved source, or fail if the project has none."""
    source = project / SOURCE_FILE
    if source.is_symlink() or not source.is_file():
        raise Agent3dError(f"manca il sorgente {source}: il modello non è ancora stato salvato.")
    return source


def _usable_source(project: Path) -> Path:
    """Return the source, after checking that the supported CAD rebuilds it into a body."""
    source = find_source(project)
    solidcraft.check_version()
    if solidcraft.count_bodies(source) == 0:
        raise Agent3dError(f"{source} non contiene alcun corpo.")
    return source


def _drives_geometry(name: str, user: Mapping[str, Parameter]) -> bool:
    """Tell whether a feature uses the parameter, directly or through other user parameters."""
    seen: set[str] = set()
    pending = [name]
    while pending:
        current = pending.pop()
        if current not in user:
            return True
        if current not in seen:
            seen.add(current)
            pending += user[current].used_by
    return False
