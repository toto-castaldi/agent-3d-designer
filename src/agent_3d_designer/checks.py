"""How each criterion of the specs is measured on the model: the queries of `checks.toml`.

The agent chooses the query; the measured value always comes from the CAD geometry.
"""

import math
import tomllib
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import CHECKS_FILE
from agent_3d_designer.solidcraft import Body, Face, Hole, Vector
from agent_3d_designer.specs import DEGREES, MILLIMETRES

type Query = Mapping[str, Any]
# A criterion is identified by its measure and its text.
type Criterion = tuple[str, str]

_CRITERION_KEYS = ("measure", "check")
_AXES = ("x", "y", "z")
_PARALLEL = 1e-6


class Geometry(Protocol):
    """What the queries read from the CAD."""

    @property
    def bodies(self) -> list[Body]: ...

    @property
    def holes(self) -> list[Hole]: ...

    @property
    def thinnest(self) -> dict[str, float]: ...

    def faces(self, body: str) -> list[Face]: ...


def load_project(project: Path, criteria: Sequence[Criterion]) -> dict[Criterion, Query]:
    """Read the queries of a project folder; without the file there are none."""
    path = project / CHECKS_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {path}: {error.strerror}.") from error
    except UnicodeDecodeError as error:
        raise Agent3dError(f"{path} non è un file di testo UTF-8.") from error
    return parse(text, criteria)


def parse(text: str, criteria: Sequence[Criterion]) -> dict[Criterion, Query]:
    """Return the query of each criterion, refusing those that refer to no criterion."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise Agent3dError(f"{CHECKS_FILE} non è un file TOML valido: {error}.") from error
    entries = data.pop("checks", [])
    if data or not isinstance(entries, list) or not all(isinstance(item, dict) for item in entries):
        raise Agent3dError(f"{CHECKS_FILE} può contenere solo sezioni [[checks]].")
    queries: dict[Criterion, Query] = {}
    for number, entry in enumerate(entries, start=1):
        criterion = (entry.get("measure"), entry.get("check"))
        if criterion not in criteria:
            raise Agent3dError(
                f"{CHECKS_FILE}, controllo {number}: measure e check devono essere uguali "
                "a quelli di un criterio delle specifiche."
            )
        if criterion in queries:
            raise Agent3dError(f"{CHECKS_FILE}, controllo {number}: criterio ripetuto.")
        queries[criterion] = {
            key: value for key, value in entry.items() if key not in _CRITERION_KEYS
        }
    return queries


def measure(query: Query, geometry: Geometry) -> list[float]:
    """Return every value that the query finds, in its unit, or fail if it cannot be run."""
    kind = query.get("query")
    if not isinstance(kind, str) or kind not in _QUERIES:
        raise Agent3dError(f"interrogazione sconosciuta: {kind!r}; ammesse: {', '.join(_QUERIES)}")
    function, required = _QUERIES[kind]
    for key in required:
        if key not in query:
            raise Agent3dError(f"{kind}: manca {key}")
    for key in query:
        if key not in {"query", "body", *required}:
            raise Agent3dError(f"{kind}: chiave sconosciuta {key}")
    return function(query, geometry)


def unit(query: Query) -> str:
    """Return the unit of the values that the query finds."""
    return DEGREES if query.get("query") == "angle" else MILLIMETRES


def describe(query: Query) -> str:
    """Return the query on one line, for the report."""
    options = (f"{key}={value}" for key, value in query.items() if key != "query")
    return " ".join([str(query.get("query")), *options])


def _size(query: Query, geometry: Geometry) -> list[float]:
    if query["axis"] not in _AXES:
        raise Agent3dError("size: axis deve essere x, y o z")
    axis = _AXES.index(query["axis"])
    bodies = _bodies(query, geometry)
    return [max(body.maximum[axis] for body in bodies) - min(body.minimum[axis] for body in bodies)]


def _distance(query: Query, geometry: Geometry) -> list[float]:
    faces = _faces(query, geometry)
    if len(faces) != 2:
        raise Agent3dError("distance: servono esattamente due facce")
    first, second = faces
    between = _subtract(second.point, first.point)
    if first.normal and second.normal:
        _require(_is_parallel(first.normal, second.normal), "le due facce piane non sono parallele")
        return [abs(_dot(between, first.normal))]
    normal = first.normal or second.normal
    axis = first.axis or second.axis
    if normal and axis:
        _require(
            abs(_dot(normal, axis)) < _PARALLEL, "l'asse del cilindro non è parallelo alla faccia"
        )
        return [abs(_dot(between, normal))]
    if first.axis and second.axis:
        _require(_is_parallel(first.axis, second.axis), "gli assi non sono paralleli")
        return [math.hypot(*_cross(between, first.axis))]
    raise Agent3dError("distance: le facce devono essere piane o cilindriche")


def _angle(query: Query, geometry: Geometry) -> list[float]:
    faces = _faces(query, geometry)
    if len(faces) != 2:
        raise Agent3dError("angle: servono esattamente due facce")
    first, second = faces
    if first.normal and second.normal:
        # Normals point out of the material: turning one gives the opening between the faces,
        # which is the angle of the edge where they meet and tells 70 degrees from 110.
        return [180 - _degrees_between(first.normal, second.normal)]
    # An axis has no side, so an angle with it is at most a right one.
    normal = first.normal or second.normal
    axis = first.axis or second.axis
    if normal and axis:
        return [abs(90 - _degrees_between(normal, axis))]
    if first.axis and second.axis:
        angle = _degrees_between(first.axis, second.axis)
        return [min(angle, 180 - angle)]
    raise Agent3dError("angle: le facce devono essere piane o cilindriche")


def _radius(query: Query, geometry: Geometry) -> list[float]:
    radii = []
    for face in _faces(query, geometry):
        if face.radius is None:
            raise Agent3dError(f"la faccia {face.name} non è cilindrica")
        radii.append(face.radius)
    return radii


def _diameter(query: Query, geometry: Geometry) -> list[float]:
    return [2 * radius for radius in _radius(query, geometry)]


def _hole_diameter(query: Query, geometry: Geometry) -> list[float]:
    features, count = _names(query, "features"), query["count"]
    if type(count) is not int or count < 1:
        raise Agent3dError("hole_diameter: count deve essere il numero di fori attesi")
    bodies = {body.name for body in _bodies(query, geometry)}
    found = [hole for hole in geometry.holes if hole.body in bodies and hole.feature in features]
    # A hole that is missing, or that belongs to another feature, must not go unnoticed.
    if len(found) != count:
        raise Agent3dError(f"trovati {len(found)} fori invece di {count}")
    for feature in features:
        if not any(hole.feature == feature for hole in found):
            raise Agent3dError(f"nessun foro della feature {feature}")
    return [hole.diameter for hole in found]


def _min_thickness(query: Query, geometry: Geometry) -> list[float]:
    values = []
    for body in _bodies(query, geometry):
        if body.name not in geometry.thinnest:
            raise Agent3dError(f"spessore del corpo {body.name} non misurato")
        values.append(geometry.thinnest[body.name])
    return [min(values)]


_QUERIES: dict[str, tuple[Callable[[Query, Geometry], list[float]], tuple[str, ...]]] = {
    "size": (_size, ("axis",)),
    "distance": (_distance, ("faces",)),
    "angle": (_angle, ("faces",)),
    "diameter": (_diameter, ("faces",)),
    "radius": (_radius, ("faces",)),
    "hole_diameter": (_hole_diameter, ("features", "count")),
    "min_thickness": (_min_thickness, ()),
}


def _bodies(query: Query, geometry: Geometry) -> list[Body]:
    """Return the body named by the query, or all of them."""
    name = query.get("body")
    found = [body for body in geometry.bodies if name is None or body.name == name]
    if not found:
        raise Agent3dError("nessun corpo" if name is None else f"il corpo {name!r} non esiste")
    return found


def _faces(query: Query, geometry: Geometry) -> list[Face]:
    names = _names(query, "faces")
    bodies = _bodies(query, geometry)
    if len(bodies) > 1:
        raise Agent3dError("il modello ha più corpi: indica body")
    faces = geometry.faces(bodies[0].name)
    selected = []
    for name in names:
        matches = [face for face in faces if face.name == name]
        if len(matches) != 1:
            problem = "non esiste" if not matches else "non è unica"
            raise Agent3dError(f"la faccia {name!r} {problem}")
        selected += matches
    return selected


def _names(query: Query, key: str) -> list[str]:
    names = query[key]
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) and name for name in names)
        or len(set(names)) != len(names)
    ):
        raise Agent3dError(f"{key} deve essere un elenco di nomi senza ripetizioni")
    return names


def _require(condition: bool, problem: str) -> None:
    if not condition:
        raise Agent3dError(f"distance: {problem}")


def _subtract(a: Vector, b: Vector) -> Vector:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vector, b: Vector) -> Vector:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _degrees_between(a: Vector, b: Vector) -> float:
    # Unlike the arc cosine, it stays accurate for directions that are almost parallel.
    return math.degrees(math.atan2(math.hypot(*_cross(a, b)), _dot(a, b)))


def _is_parallel(a: Vector, b: Vector) -> bool:
    return math.hypot(*_cross(a, b)) < _PARALLEL
