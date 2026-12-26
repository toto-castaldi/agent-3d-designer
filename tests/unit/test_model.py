import pytest

from agent_3d_designer.model import find_differences
from agent_3d_designer.solidcraft import Parameter

MEASURES = {"larghezza": 80.0, "spessore": 4.0}


def parameter(
    name: str, value: float, *, unit: str = "mm", used_by: tuple[str, ...] = ("d1",)
) -> Parameter:
    return Parameter(name, value, unit, f"{value:g} mm", used_by=used_by)


SPESSORE = parameter("spessore", 4.0)


def test_parameters_equal_to_the_measures_have_no_differences() -> None:
    parameters = [
        parameter("larghezza", 80.0000000001),
        SPESSORE,
        # Neither a feature input, nor a derived length, nor a count is a new measure.
        Parameter("d1", 12, "mm", "12", is_user=False),
        Parameter("meta", 40, "mm", "larghezza/2", uses=("larghezza",)),
        Parameter("numero_fori", 4, "", "4"),
    ]

    assert find_differences(MEASURES, parameters) == []


@pytest.mark.parametrize(
    ("parameters", "expected"),
    [
        ([], "larghezza: manca il parametro"),
        ([Parameter("larghezza", 80, "mm", "80", is_user=False)], "larghezza: manca il parametro"),
        ([parameter("larghezza", 80.01)], "nel modello è 80.01 mm, nelle specifiche 80 mm"),
        ([parameter("larghezza", 80, unit="in")], "deve essere mm, non in"),
        ([parameter("larghezza", 80, unit="")], "deve essere mm, non nessuna"),
        ([Parameter("larghezza", 80, "mm", "x", error="ciclo")], "ha un errore (ciclo)"),
        ([parameter("larghezza", 80, used_by=())], "la geometria non lo usa"),
        (
            [parameter("larghezza", 80), parameter("raggio", 3)],
            "raggio: valore 3 mm scritto nel modello ma assente dalle specifiche",
        ),
    ],
)
def test_each_difference_is_the_only_one_reported(
    parameters: list[Parameter], expected: str
) -> None:
    (difference,) = find_differences(MEASURES, [*parameters, SPESSORE])

    assert expected in difference


@pytest.mark.parametrize(("used_by", "count"), [(("Feature:Foro1",), 0), ((), 1), (("meta",), 1)])
def test_use_through_a_derived_parameter_counts_only_if_it_reaches_a_feature(
    used_by: tuple[str, ...], count: int
) -> None:
    parameters = [
        parameter("larghezza", 80, used_by=("meta",)),
        Parameter("meta", 40, "mm", "larghezza/2", uses=("larghezza",), used_by=used_by),
        SPESSORE,
    ]

    assert len(find_differences(MEASURES, parameters)) == count
