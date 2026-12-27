import math
from typing import Any

import pytest

from agent_3d_designer import checks
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.solidcraft import Body, Face, Hole

WIDTH = ("larghezza", "larghezza lungo X")
SIN_20, COS_20 = math.sin(math.radians(20)), math.cos(math.radians(20))
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


class FakeGeometry:
    """A 60 x 30 x 4 plate with two holes, and optionally a second body beside it."""

    def __init__(self, bodies: int = 1) -> None:
        self.bodies = [
            Body("Piastra", True, (0, 0, 0), (60, 30, 4)),
            Body("Perno", True, (70, 0, 0), (80, 10, 12)),
        ][:bodies]
        self.holes = [Hole("Piastra", "Foro1", 4.5), Hole("Piastra", "Foro2", 4.6)]
        self.thinnest = {"Piastra": 4.0, "Perno": 10.0}

    def faces(self, body: str) -> list[Face]:
        return [
            Face("sotto", (5, 5, 0), normal=(0, 0, -1)),
            Face("sopra", (50, 20, 4), normal=Z),
            Face("fianco", (0, 7, 2), normal=X),
            Face("foro1", (10, 10, -1), axis=Z, radius=2.25),
            Face("foro2", (40, 50, 3), axis=Z, radius=2.3),
            Face("traverso", (0, 0, 2), axis=Y, radius=1),
            Face("smusso", (0, 0, 0), normal=(0, -SIN_20, COS_20)),
            Face("curva", (0, 0, 0)),
            Face("doppia", (0, 0, 0), normal=Z),
            Face("doppia", (0, 0, 1), normal=Z),
        ]


@pytest.mark.parametrize(
    ("query", "bodies", "expected"),
    [
        ({"query": "size", "axis": "x"}, 1, [60]),
        ({"query": "size", "axis": "z"}, 2, [12]),
        ({"query": "size", "axis": "x"}, 2, [80]),
        ({"query": "size", "axis": "x", "body": "Perno"}, 2, [10]),
        ({"query": "distance", "faces": ["sotto", "sopra"]}, 1, [4]),
        ({"query": "distance", "faces": ["fianco", "foro1"]}, 1, [10]),
        ({"query": "distance", "faces": ["foro1", "fianco"]}, 1, [10]),
        ({"query": "distance", "faces": ["foro1", "foro2"]}, 1, [50]),
        ({"query": "diameter", "faces": ["foro1", "foro2"]}, 1, [4.5, 4.6]),
        ({"query": "radius", "faces": ["foro1"]}, 1, [2.25]),
        ({"query": "hole_diameter", "features": ["Foro1", "Foro2"], "count": 2}, 1, [4.5, 4.6]),
        ({"query": "min_thickness"}, 2, [4]),
        # The opening between the faces: the two sides of a slope give different angles.
        ({"query": "angle", "faces": ["sotto", "smusso"]}, 1, [20]),
        ({"query": "angle", "faces": ["sopra", "smusso"]}, 1, [160]),
        ({"query": "angle", "faces": ["sotto", "sopra"]}, 1, [0]),
        ({"query": "angle", "faces": ["sotto", "fianco"]}, 1, [90]),
        ({"query": "angle", "faces": ["smusso", "traverso"]}, 1, [20]),
        ({"query": "angle", "faces": ["foro1", "smusso"]}, 1, [70]),
        ({"query": "angle", "faces": ["foro1", "traverso"]}, 1, [90]),
        ({"query": "angle", "faces": ["foro1", "sopra"]}, 1, [90]),
        ({"query": "angle", "faces": ["foro1", "fianco"]}, 1, [0]),
        ({"query": "min_thickness", "body": "Perno"}, 2, [10]),
    ],
)
def test_query_returns_the_values_of_the_cad(
    query: dict[str, Any], bodies: int, expected: list[float]
) -> None:
    assert checks.measure(query, FakeGeometry(bodies)) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("query", "bodies", "problem"),
    [
        ({}, 1, "interrogazione sconosciuta"),
        ({"query": "volume"}, 1, "interrogazione sconosciuta"),
        ({"query": "size"}, 1, "manca axis"),
        ({"query": "size", "axis": "w"}, 1, "axis deve essere"),
        # A value written by the agent is never read as a measurement.
        ({"query": "size", "axis": "x", "measured": 60}, 1, "chiave sconosciuta measured"),
        ({"query": "size", "axis": "x", "body": "Altro"}, 1, "non esiste"),
        ({"query": "size", "axis": "x"}, 0, "nessun corpo"),
        ({"query": "distance", "faces": ["sotto"]}, 1, "due facce"),
        ({"query": "distance", "faces": ["sotto", "altra"]}, 1, "'altra' non esiste"),
        ({"query": "distance", "faces": ["sotto", "doppia"]}, 1, "non è unica"),
        ({"query": "distance", "faces": ["sotto", "sopra"]}, 2, "più corpi"),
        ({"query": "distance", "faces": ["sotto", "fianco"]}, 1, "non sono parallele"),
        ({"query": "distance", "faces": ["sotto", "foro1"]}, 1, "non è parallelo"),
        ({"query": "distance", "faces": ["traverso", "foro1"]}, 1, "non sono paralleli"),
        ({"query": "distance", "faces": ["sotto", "curva"]}, 1, "piane o cilindriche"),
        ({"query": "angle", "faces": ["sotto"]}, 1, "due facce"),
        ({"query": "angle", "faces": ["sotto", "curva"]}, 1, "piane o cilindriche"),
        ({"query": "diameter", "faces": ["sotto"]}, 1, "non è cilindrica"),
        ({"query": "diameter", "faces": []}, 1, "elenco di nomi"),
        ({"query": "diameter", "faces": "foro1"}, 1, "elenco di nomi"),
        ({"query": "hole_diameter", "features": ["Foro1"], "count": 2}, 1, "trovati 1 fori"),
        ({"query": "hole_diameter", "features": ["Foro1", "Foro9"], "count": 1}, 1, "Foro9"),
        ({"query": "hole_diameter", "features": ["Foro1"], "count": 0}, 1, "count"),
    ],
)
def test_query_that_cannot_be_run_is_an_error(
    query: dict[str, Any], bodies: int, problem: str
) -> None:
    with pytest.raises(Agent3dError, match=problem):
        checks.measure(query, FakeGeometry(bodies))


ENTRY = (
    '[[checks]]\nmeasure = "larghezza"\ncheck = "larghezza lungo X"\nquery = "size"\naxis = "x"\n'
)


def test_queries_are_matched_to_the_criteria() -> None:
    assert checks.parse("", [WIDTH]) == {}
    assert checks.parse(ENTRY, [WIDTH]) == {WIDTH: {"query": "size", "axis": "x"}}


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("checks = ", "TOML"),
        ("checks = 3", r"\[\[checks\]\]"),
        ("[altro]", r"\[\[checks\]\]"),
        (ENTRY.replace("lungo X", "lungo Y"), "criterio delle specifiche"),
        (ENTRY * 2, "ripetuto"),
    ],
)
def test_malformed_queries_are_refused(text: str, problem: str) -> None:
    with pytest.raises(Agent3dError, match=problem):
        checks.parse(text, [WIDTH])
