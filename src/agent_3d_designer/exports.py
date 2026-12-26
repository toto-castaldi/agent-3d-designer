"""Export of a verified model, published only after measuring the written files."""

import os
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from agent_3d_designer import model, solidcraft, status
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import EXPORTS_DIR, suggest_name
from agent_3d_designer.solidcraft import Body

FORMATS = ("stl", "3mf", "step")
SIZE_TOLERANCE_MM = 0.01
VOLUME_TOLERANCE = 0.001

# A mesh is never farther from the model than its chord: half of the tolerance on the size.
_MAX_CHORD_MM = SIZE_TOLERANCE_MM / 2


@dataclass(frozen=True)
class Export:
    """A published file, with the size and the volume read back from it."""

    path: Path
    body: str
    size: solidcraft.Vector
    volume: float


def file_stems(project_name: str, bodies: Sequence[str]) -> dict[str, str]:
    """Return the file name, without extension, of each body."""
    if len(bodies) == 1:
        return {bodies[0]: project_name}
    stems: dict[str, str] = {}
    for body in bodies:
        suffix = suggest_name(body)
        stem = f"{project_name}-{suffix}"
        if suffix is None or body in stems or stem in stems.values():
            raise Agent3dError(
                f"il nome del corpo {body!r} non dà un nome di file unico: "
                "rinominalo nel modello e ripeti la verifica."
            )
        stems[body] = stem
    return stems


def mesh_chord(body: Body) -> float:
    """Return how far, in millimetres, the triangles of a body may be from its surface."""
    if not body.closed or not body.volume or not body.area:
        raise Agent3dError(f"il corpo {body.name} non è un solido misurabile.")
    # The volume lost is less than chord x area, so this keeps it within the tolerance.
    chord = VOLUME_TOLERANCE * body.volume / body.area
    return max(solidcraft.MIN_CHORD_MM, min(_MAX_CHORD_MM, chord))


def measure(bodies: Sequence[Body]) -> tuple[solidcraft.Vector, float]:
    """Return the overall size and the volume of the bodies read from a file."""
    if not bodies:
        raise Agent3dError("non contiene corpi")
    volume = 0.0
    for body in bodies:
        if not body.closed or body.volume is None:
            raise Agent3dError("contiene un corpo non chiuso")
        volume += body.volume
    x, y, z = (
        max(body.maximum[axis] for body in bodies) - min(body.minimum[axis] for body in bodies)
        for axis in range(3)
    )
    return (x, y, z), volume


def find_differences(expected: Body, size: solidcraft.Vector, volume: float) -> list[str]:
    """Return what a file has out of tolerance, compared with the body of the model."""
    differences = []
    expected_size, expected_volume = measure([expected])
    for axis, wanted, found in zip("XYZ", expected_size, size, strict=True):
        # Negated, so that a value that is not a number is a difference too.
        if not abs(found - wanted) <= SIZE_TOLERANCE_MM:
            differences.append(
                f"ingombro {axis} {found:.6g} mm invece di {wanted:.6g} mm "
                f"(tolleranza {SIZE_TOLERANCE_MM:g} mm)"
            )
    if not abs(volume - expected_volume) <= VOLUME_TOLERANCE * expected_volume:
        differences.append(
            f"volume {volume:.6g} mm³ invece di {expected_volume:.6g} mm³ "
            f"(tolleranza {VOLUME_TOLERANCE:.1%})"
        )
    return differences


def require_verified(current: status.Status) -> None:
    """Fail with the reason unless the verification of the project is valid and passed."""
    if current.state is status.State.MODEL_VERIFIED:
        return
    reason = current.reason or "manca il modello"
    raise Agent3dError(
        "export rifiutato, serve una verifica valida e superata. "
        f"Stato del progetto: {current.state} ({reason})."
    )


def export_project(project: Path) -> list[Export]:
    """Replace the exports of a verified project, or leave none if a file does not match."""
    folder = project / EXPORTS_DIR
    # The CLI writes anywhere: refuse a link that would lead it out of the project.
    if folder.is_symlink():
        raise Agent3dError(f"{folder} è un collegamento a un'altra cartella.")
    try:
        require_verified(status.read_status(project))
    except Agent3dError as error:
        if _existing(project):
            raise Agent3dError(
                f"{error} I file già presenti in {folder} sono di un export precedente."
            ) from error
        raise
    source = model.find_source(project)
    solidcraft.check_version()
    try:
        folder.mkdir(exist_ok=True)
        # Removed first: after a failure no old file can be taken for the current model.
        for path in _existing(project):
            path.unlink()
        with tempfile.TemporaryDirectory(prefix=".export-", dir=folder) as temporary:
            written = _write(source, project.name, Path(temporary))
            # The source may have been saved again while the CAD was reading it.
            require_verified(status.read_status(project))
            return [_publish(item, folder) for item in written]
    except OSError as error:
        raise Agent3dError(f"impossibile scrivere in {folder}: {error.strerror}.") from error


def _write(source: Path, project_name: str, folder: Path) -> list[Export]:
    """Write every body in every format and measure the files; any difference is an error."""
    bodies = solidcraft.Geometry(source).bodies
    if not bodies:
        raise Agent3dError(f"{source} non contiene alcun corpo.")
    stems = file_stems(project_name, [body.name for body in bodies])
    written, problems = [], []
    for body in bodies:
        chord = mesh_chord(body)
        for extension in FORMATS:
            path = folder / f"{stems[body.name]}.{extension}"
            solidcraft.export_body(source, body.name, path, None if extension == "step" else chord)
            if not path.is_file():
                raise Agent3dError(f"SolidCraft non ha creato {path.name}.")
            try:
                size, volume = measure(solidcraft.Geometry(path).bodies)
                differences = find_differences(body, size, volume)
            except Agent3dError as error:
                problems.append(f"{path.name}: {error}")
                continue
            problems += [f"{path.name}: {difference}" for difference in differences]
            written.append(Export(path, body.name, size, volume))
    if problems:
        raise Agent3dError(
            "\n- ".join(["export rifiutato, i file non corrispondono al modello:", *problems])
        )
    return written


def _publish(item: Export, folder: Path) -> Export:
    path = folder / item.path.name
    os.replace(item.path, path)
    return Export(path, item.body, item.size, item.volume)


def _existing(project: Path) -> list[Path]:
    """Return the files of a previous export, whatever bodies the model had then."""
    return sorted(
        path
        for extension in FORMATS
        for pattern in (f"{project.name}.{extension}", f"{project.name}-*.{extension}")
        for path in (project / EXPORTS_DIR).glob(pattern)
    )
