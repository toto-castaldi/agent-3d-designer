from datetime import date

import pytest

from agent_3d_designer import cli, projects, specs, status, verification
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.status import Project, State, Status, Unreadable

SOURCE = b"model"
COMPLETE = """\
unit = "mm"
description = "staffa"
[measures]
larghezza = { value = 80, tolerance = 0.2 }
[printing]
no_constraints = true
[[criteria]]
check = "larghezza esterna lungo X"
measure = "larghezza"
"""
CONFIRMED = specs.confirm(COMPLETE, date(2026, 1, 2))
RECONFIRMED = specs.confirm(CONFIRMED.replace("80", "81"), date(2026, 1, 3))


def verified(passed: str = "true", text: str = CONFIRMED, source: bytes = SOURCE) -> bytes:
    return (
        f"passed = {passed}\n[fingerprints]\n"
        f'specs = "{specs.fingerprint(specs.parse(text))}"\n'
        f'source = "{verification.source_fingerprint(source)}"\n'
    ).encode()


def assess(text: str, source: bytes | None = None, result: bytes | None = None) -> Status:
    return status.assess(specs.parse(text), source, result)


def test_new_project_has_specs_to_complete() -> None:
    text = projects.project_files("staffa")[projects.SPECS_FILE]
    assert assess(text) == Status(State.SPECS_TO_COMPLETE, "punti da sistemare: 4")


def test_complete_specs_still_need_the_confirmation() -> None:
    assert assess(COMPLETE) == Status(State.SPECS_TO_COMPLETE, "da confermare")


def test_confirmed_specs_without_model() -> None:
    assert assess(CONFIRMED) == Status(State.SPECS_CONFIRMED)


def test_model_never_verified_is_in_progress() -> None:
    assert assess(CONFIRMED, SOURCE) == Status(State.MODEL_IN_PROGRESS, "da verificare")


def test_model_with_a_valid_and_passed_verification_is_verified() -> None:
    assert assess(CONFIRMED, SOURCE, verified()) == Status(State.MODEL_VERIFIED)


def test_failed_verification_is_not_verified() -> None:
    assert assess(CONFIRMED, SOURCE, verified("false")) == Status(
        State.MODEL_IN_PROGRESS, "verifica non superata"
    )


@pytest.mark.parametrize(("text", "source"), [(CONFIRMED, b"changed"), (RECONFIRMED, SOURCE)])
def test_source_or_specs_changed_after_the_verification(text: str, source: bytes) -> None:
    assert assess(text, source, verified()) == Status(
        State.MODEL_IN_PROGRESS, "da riverificare, modificato dopo la verifica"
    )


def test_specs_changed_after_the_confirmation_win_over_the_verified_model() -> None:
    changed = CONFIRMED.replace("80", "81")
    assert assess(changed, SOURCE, verified()) == Status(
        State.SPECS_TO_COMPLETE, "da riconfermare, modello presente"
    )


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"\xff",
        b"passed = ",
        b"passed = true",
        b"passed = true\nfingerprints = 3",
        b'passed = true\n[fingerprints]\nspecs = "x"',
        verified('"true"'),
    ],
)
def test_malformed_verification_never_counts_as_verified(content: bytes) -> None:
    with pytest.raises(Agent3dError, match=verification.VERIFICATION_FILE):
        verification.parse(content)

    assert assess(CONFIRMED, SOURCE, content) == Status(
        State.MODEL_IN_PROGRESS, "da verificare, verification.toml non leggibile"
    )


def test_other_verification_keys_are_ignored() -> None:
    extended = verified() + b'[[checks]]\nname = "larghezza"\n'
    assert assess(CONFIRMED, SOURCE, extended) == Status(State.MODEL_VERIFIED)


@pytest.fixture
def listed(monkeypatch: pytest.MonkeyPatch) -> list[Project | Unreadable]:
    found: list[Project | Unreadable] = []
    monkeypatch.setattr(projects, "find_repository", lambda start: start)
    monkeypatch.setattr(status, "list_projects", lambda root: found)
    return found


def test_command_says_when_there_are_no_projects(
    listed: list[Project | Unreadable], capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["list"]) == 0
    assert "Nessun progetto" in capsys.readouterr().out


def test_command_lists_readable_projects_and_reports_the_others(
    listed: list[Project | Unreadable], capsys: pytest.CaptureFixture[str]
) -> None:
    listed += [
        Unreadable("rotto", "specs.toml non valido"),
        Project("staffa", "Staffa a L", Status(State.MODEL_IN_PROGRESS, "da verificare")),
        Project("vite", "", Status(State.SPECS_CONFIRMED)),
    ]

    assert cli.main(["list"]) == 1
    captured = capsys.readouterr()
    assert captured.out == (
        "staffa — Staffa a L\n  modello in lavorazione (da verificare)\n"
        "vite — senza descrizione\n  specifiche confermate\n"
    )
    assert captured.err == "Errore: progetti illeggibili:\n- rotto: specs.toml non valido\n"
