import pytest

from agent_3d_designer import exports
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.solidcraft import Body
from agent_3d_designer.status import State, Status

BODY = Body("Body1", True, (0, 0, 0), (60, 30, 4), volume=7200, area=4320)


def test_a_single_body_takes_the_name_of_the_project() -> None:
    assert exports.file_stems("staffa-mensola", ["Body1"]) == {"Body1": "staffa-mensola"}


def test_each_of_more_bodies_adds_its_name_in_a_form_safe_for_files() -> None:
    assert exports.file_stems("staffa", ["Body1", "Metà ../destra"]) == {
        "Body1": "staffa-body1",
        "Metà ../destra": "staffa-meta-destra",
    }


@pytest.mark.parametrize("bodies", [["Base", "base"], ["Base", "Base"], ["Base", "///"]])
def test_bodies_that_would_share_a_file_are_refused(bodies: list[str]) -> None:
    with pytest.raises(Agent3dError, match="rinominalo"):
        exports.file_stems("staffa", bodies)


@pytest.mark.parametrize(
    ("volume", "area", "chord"),
    [(7200, 4320, 0.001 * 7200 / 4320), (1e6, 6e4, 0.005), (1, 100, 0.001)],
)
def test_mesh_is_fine_enough_for_the_tolerances(volume: float, area: float, chord: float) -> None:
    body = Body("Body1", True, (0, 0, 0), (1, 1, 1), volume, area)

    assert exports.mesh_chord(body) == pytest.approx(chord)


def test_open_body_has_no_mesh() -> None:
    with pytest.raises(Agent3dError, match="solido"):
        exports.mesh_chord(Body("Body1", False, (0, 0, 0), (1, 1, 1), None, 6))


def test_bodies_of_a_file_are_measured_together() -> None:
    other = Body("Body2", True, (-10, 5, 0), (20, 40, 2), volume=100, area=1)

    assert exports.measure([BODY, other]) == ((70, 40, 4), 7300)


def test_file_without_closed_bodies_is_not_measurable() -> None:
    with pytest.raises(Agent3dError, match="non contiene corpi"):
        exports.measure([])
    with pytest.raises(Agent3dError, match="non chiuso"):
        exports.measure([BODY, Body("Body2", False, (0, 0, 0), (1, 1, 1))])


def test_differences_within_the_tolerances_are_accepted() -> None:
    assert exports.find_differences(BODY, (60.009, 29.991, 4), 7207) == []
    assert exports.find_differences(BODY, (60, 30, 4), 7193) == []


@pytest.mark.parametrize(
    ("size", "volume", "text"),
    [
        ((60.011, 30, 4), 7200, "ingombro X"),
        ((60, 29.98, 4), 7200, "ingombro Y"),
        ((60, 30, float("nan")), 7200, "ingombro Z"),
        ((60, 30, 4), 7208, "volume"),
        ((60, 30, 4), 7192, "volume"),
        ((60, 30, 4), float("nan"), "volume"),
    ],
)
def test_each_difference_out_of_tolerance_is_explained(
    size: tuple[float, float, float], volume: float, text: str
) -> None:
    [difference] = exports.find_differences(BODY, size, volume)

    assert difference.startswith(text)
    assert "tolleranza" in difference


def test_file_in_another_unit_is_refused() -> None:
    inches = (60 / 25.4, 30 / 25.4, 4 / 25.4)

    assert len(exports.find_differences(BODY, inches, 7200 / 25.4**3)) == 4


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        (Status(State.SPECS_TO_COMPLETE, "da confermare"), "da confermare"),
        (Status(State.SPECS_CONFIRMED), "manca il modello"),
        (Status(State.MODEL_IN_PROGRESS, "da verificare"), "da verificare"),
        (Status(State.MODEL_IN_PROGRESS, "verifica non superata"), "verifica non superata"),
    ],
)
def test_only_a_verified_model_is_exported(status: Status, reason: str) -> None:
    with pytest.raises(Agent3dError, match="export rifiutato") as error:
        exports.require_verified(status)

    assert reason in str(error.value)
    exports.require_verified(Status(State.MODEL_VERIFIED))
