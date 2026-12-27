from dataclasses import replace
from typing import Any

import pytest

from agent_3d_designer import specs, verification
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.solidcraft import Body, Face, Hole
from agent_3d_designer.verification import Check, Outcome, Report

SPECS = specs.parse(
    """\
[measures]
larghezza = { value = 60, tolerance = 0.2 }
[assumptions]
spessore = { value = 4, tolerance = 0.1, reason = "rigidità" }
[[criteria]]
check = "larghezza lungo X"
measure = "larghezza"
"""
)
WIDTH = ("larghezza", "larghezza lungo X")
QUERIES = {WIDTH: {"query": "size", "axis": "x"}}
PASSED = Check("solido", "chiuso", Outcome.PASSED)


class FakeGeometry:
    def __init__(self, width: float = 60, closed: bool = True) -> None:
        self.bodies = [Body("Body1", closed, (0, 0, 0), (width, 30, 4))]
        self.holes: list[Hole] = []
        self.thinnest: dict[str, float] = {}

    def faces(self, body: str) -> list[Face]:
        return []


class BrokenGeometry(FakeGeometry):
    def __getattribute__(self, name: str) -> Any:
        if name == "bodies":
            raise Agent3dError("feature in errore")
        return super().__getattribute__(name)


@pytest.mark.parametrize(
    ("width", "outcome"),
    [
        (60, Outcome.PASSED),
        (60.2, Outcome.PASSED),
        (59.8, Outcome.PASSED),
        (60.21, Outcome.FAILED),
        (59.7, Outcome.FAILED),
        (float("nan"), Outcome.FAILED),
    ],
)
def test_measured_value_is_compared_with_the_tolerance(width: float, outcome: Outcome) -> None:
    row = verification.check_measures(SPECS, QUERIES, FakeGeometry(width))[0]

    assert (row.name, row.expected, row.tolerance) == ("larghezza", 60, 0.2)
    assert row.outcome is outcome
    assert row.measured == pytest.approx(width, nan_ok=True)
    assert row.query == "size axis=x"


def test_every_measure_without_criterion_or_query_is_not_run() -> None:
    rows = verification.check_measures(SPECS, {}, FakeGeometry())

    assert [(row.name, row.outcome, row.measured) for row in rows] == [
        ("larghezza", Outcome.NOT_RUN, None),
        ("spessore", Outcome.NOT_RUN, None),
    ]
    assert "checks.toml" in rows[0].reason
    assert "nessun criterio" in rows[1].reason


ANGLE_SPECS = specs.parse(
    """\
[object]
diametro_palo = { value = 30, tolerance = 0.5 }
[measures]
inclinazione = { value = 90, tolerance = 0.5, unit = "deg" }
[[criteria]]
check = "tra base e fianco"
measure = "inclinazione"
"""
)
ANGLE = ("inclinazione", "tra base e fianco")


class CornerGeometry(FakeGeometry):
    def faces(self, body: str) -> list[Face]:
        return [Face("a", (0, 0, 0), normal=(1, 0, 0)), Face("b", (0, 0, 0), normal=(0, 0, 1))]


def test_angle_is_measured_in_degrees_and_the_object_is_not_in_the_report() -> None:
    queries = {ANGLE: {"query": "angle", "faces": ["a", "b"]}}

    (row,) = verification.check_measures(ANGLE_SPECS, queries, CornerGeometry())

    assert (row.name, row.outcome, row.unit) == ("inclinazione", Outcome.PASSED, "deg")
    assert row.measured == pytest.approx(90)
    report = Report("sha256:a", "sha256:b", (PASSED, replace(row, measured=90.0)))
    content = verification.format_report(report)
    assert content.count('\nunit = "deg"\n') == content.count("\nunit =") == 1
    assert verification.parse_report(content.encode()) == report


def test_query_in_another_unit_is_not_run() -> None:
    lengths = {ANGLE: {"query": "size", "axis": "x"}}
    angles = {WIDTH: {"query": "angle", "faces": ["a", "b"]}}

    # Both would pass if only the numbers were compared.
    for row in (
        verification.check_measures(ANGLE_SPECS, lengths, CornerGeometry(90))[0],
        verification.check_measures(SPECS, angles, CornerGeometry())[0],
    ):
        assert (row.outcome, row.measured) == (Outcome.NOT_RUN, None)
        assert "l'interrogazione misura in" in row.reason


def test_cad_that_cannot_measure_leaves_the_checks_not_run() -> None:
    geometry = BrokenGeometry()

    for row in (
        verification.check_solid(geometry),
        verification.check_measures(SPECS, QUERIES, geometry)[0],
    ):
        assert (row.outcome, row.reason) == (Outcome.NOT_RUN, "feature in errore")


def test_only_closed_bodies_are_solid() -> None:
    empty = FakeGeometry()
    empty.bodies = []

    assert verification.check_solid(FakeGeometry()).outcome is Outcome.PASSED
    assert verification.check_solid(FakeGeometry(closed=False)).outcome is Outcome.FAILED
    assert verification.check_solid(empty).outcome is Outcome.FAILED


@pytest.mark.parametrize("outcome", [Outcome.FAILED, Outcome.NOT_RUN])
def test_a_single_check_not_passed_keeps_the_report_from_passing(outcome: Outcome) -> None:
    assert Report("s", "m", (PASSED, PASSED)).passed
    assert not Report("s", "m", (PASSED, replace(PASSED, outcome=outcome))).passed
    assert not Report("s", "m", ()).passed


def test_report_is_read_back_as_it_was_written() -> None:
    measured = Check(
        "larghezza", 'la "X"\n\x7f\\ è', Outcome.FAILED, "fuori", 60.0, 0.2, 61.5, "size axis=x"
    )
    zero = replace(measured, measured=0.0)
    report = Report("sha256:a", "sha256:b", (PASSED, measured, zero))

    content = verification.format_report(report).encode()

    assert verification.parse_report(content) == report
    assert verification.parse(content) == verification.Verification(False, "sha256:a", "sha256:b")


def test_report_with_unreadable_checks_is_refused() -> None:
    minimal = b'passed = true\n[fingerprints]\nspecs = "a"\nsource = "b"\n'
    for extra in (b"", b'[[checks]]\nname = "x"\n', b'[[checks]]\noutcome = "forse"\n'):
        with pytest.raises(Agent3dError, match="ripeti la verifica"):
            verification.parse_report(minimal + extra)
