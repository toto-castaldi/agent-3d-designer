import tomllib

import pytest

from agent_3d_designer.cli import main
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import project_files, suggest_name, validate_name


@pytest.mark.parametrize("name", ["staffa", "staffa-mensola", "vite-m3", "3d-test", "7"])
def test_kebab_case_names_are_valid(name: str) -> None:
    validate_name(name)


@pytest.mark.parametrize(
    ("name", "suggestion"),
    [
        ("Staffa Mensola", "staffa-mensola"),
        ("staffa_mensola", "staffa-mensola"),
        ("unità", "unita"),
        ("staffa--mensola", "staffa-mensola"),
        ("-staffa-", "staffa"),
        ("staffa\n", "staffa"),
        ("../staffa", "staffa"),
        ("a/b", "a-b"),
    ],
)
def test_invalid_names_are_rejected_with_a_valid_suggestion(name: str, suggestion: str) -> None:
    with pytest.raises(Agent3dError, match=f"Forma corretta: {suggestion}$"):
        validate_name(name)

    validate_name(suggestion)


@pytest.mark.parametrize("name", ["", "..", "---", "日本"])
def test_names_without_usable_characters_have_no_suggestion(name: str) -> None:
    assert suggest_name(name) is None
    with pytest.raises(Agent3dError) as error:
        validate_name(name)
    assert "Forma corretta" not in str(error.value)


def test_new_specs_declare_millimetres_and_contain_no_measures() -> None:
    assert tomllib.loads(project_files("staffa")["specs.toml"]) == {
        "unit": "mm",
        "description": "",
        "missing": {},
        "object": {},
        "measures": {},
        "assumptions": {},
        "printing": {"constraints": [], "no_constraints": False},
    }


def test_examples_in_the_specs_are_valid_toml() -> None:
    text = project_files("staffa")["specs.toml"].replace("# Esempio: ", "")
    # Each example comes before its table header, so it is parsed on its own.
    examples = [line for line in text.splitlines() if "value =" in line]

    assert len(examples) == 5
    for example in examples:
        ((_, measure),) = tomllib.loads(example).items()
        assert {"value", "tolerance"} <= measure.keys()


def test_command_reports_an_invalid_name_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["new", "Staffa Mensola"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("Errore: ")
    assert "staffa-mensola" in captured.err
