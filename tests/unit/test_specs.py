from datetime import date

import pytest

from agent_3d_designer import specs
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import SPECS_FILE, project_files

TODAY = date(2026, 1, 2)
COMPLETE = """\
# Commento del maker
unit = "mm"
description = "staffa"

[missing]

[measures]
larghezza = { value = 80, tolerance = 0.2 }
altezza = { value = 40.0, tolerance = 0.3, tolerance_reason = "stampa FDM" }

[assumptions]
spessore = { value = 4.0, tolerance = 0.2, reason = "rigidità" }

[printing]
constraints = []
no_constraints = true

[[criteria]]
check = "larghezza esterna lungo X"
measure = "larghezza"

[[criteria]]
check = "spessore della parete"
measure = "spessore"
"""


def problems(old: str = "", new: str = "") -> list[str]:
    assert old in COMPLETE
    return specs.find_problems(specs.parse(COMPLETE.replace(old, new, 1)))


def test_complete_specs_have_no_problems() -> None:
    assert problems() == []


def test_new_project_reports_every_empty_section() -> None:
    found = specs.find_problems(specs.parse(project_files("staffa")[SPECS_FILE]))

    assert found == [
        "manca la descrizione del pezzo (description)",
        "nessuna misura",
        "vincoli di stampa ancora da chiedere (printing)",
        "nessun criterio di verifica (criteria)",
    ]


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("[missing]", '[missing]\nfori = "viti"', "misura ancora da chiedere: fori (viti)"),
        ('unit = "mm"', 'unit = "cm"', 'unit deve essere "mm"'),
        ('"staffa"', '" "', "manca la descrizione"),
        ("value = 80, ", "", "misura larghezza: manca value"),
        (", tolerance = 0.2 }", " }", "misura larghezza: manca tolerance"),
        ("value = 80", "value = 0", "misura larghezza: value deve essere"),
        ("value = 80", "value = true", "misura larghezza: value deve essere"),
        ("value = 80", "value = nan", "misura larghezza: value deve essere"),
        ("value = 80", 'value = "80"', "misura larghezza: value deve essere"),
        ("{ value = 80, tolerance = 0.2 }", "80", "misura larghezza: servono value e tolerance"),
        ('"stampa FDM"', '""', "misura altezza: tolerance_reason è vuoto"),
        (', reason = "rigidità"', "", "assunzione spessore: manca il motivo"),
        ("altezza =", "alt-ezza =", "nome di misura non valido: 'alt-ezza'"),
        ("altezza =", "spessore =", "spessore compare in più sezioni"),
        ("no_constraints = true", "no_constraints = false", "vincoli di stampa ancora da chiedere"),
        ("constraints = []", 'constraints = ["PLA"]', "ci sono vincoli ma no_constraints è true"),
        ("constraints = []", 'constraints = "PLA"', "constraints deve essere un elenco"),
        ('measure = "larghezza"', 'measure = "lunghezza"', "la misura lunghezza non esiste"),
        ('measure = "larghezza"', "", "criterio 1: manca la misura"),
        ('check = "larghezza esterna lungo X"', "", "criterio 1: manca che cosa si misura"),
        ('measure = "larghezza"', 'measure = "larghezza"\nvalue = 80', "chiave sconosciuta: value"),
    ],
)
def test_each_defect_is_the_only_one_reported(old: str, new: str, expected: str) -> None:
    (problem,) = problems(old, new)

    assert expected in problem


WITH_OBJECT = COMPLETE.replace(
    "[measures]", "[object]\npalo = { value = 30, tolerance = 0.5 }\n\n[measures]"
).replace(
    "[assumptions]",
    '[assumptions]\nforo = { value = 31, tolerance = 0.2, from = "palo", reason = "agio" }\n'
    'inclinazione = { value = 20, tolerance = 0.5, unit = "deg", reason = "stabile" }',
)


def test_object_measures_and_angles_are_accepted() -> None:
    assert specs.find_problems(specs.parse(WITH_OBJECT)) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("palo = { value = 30, ", "palo = { ", "misura dell'oggetto palo: manca value"),
        ("30, tolerance = 0.5", "30", "misura dell'oggetto palo: manca tolerance"),
        ("value = 30", "value = -1", "misura dell'oggetto palo: value deve essere"),
        ("value = 30", 'from = "palo", value = 30', "palo contiene una chiave sconosciuta: from"),
        ("palo =", "altezza = { value = 1, tolerance = 1 }\npalo =", "altezza compare in più"),
        ('from = "palo"', 'from = "asta"', "foro: from rimanda a 'asta'"),
        ('from = "palo"', 'from = "larghezza"', "foro: from rimanda a 'larghezza'"),
        ('from = "palo"', "from = [1]", "foro: from rimanda a [1]"),
        ('measure = "larghezza"', 'measure = "palo"', "palo è dell'oggetto"),
        ('unit = "deg"', 'unit = "rad"', 'inclinazione: unit deve essere "mm" o "deg"'),
        ("value = 20,", "value = 0,", "value deve essere un numero di gradi maggiore di zero"),
        ("value = 20,", "value = 180,", "value deve essere minore di 180 gradi"),
    ],
)
def test_each_defect_of_object_and_angles_is_the_only_one(
    old: str, new: str, expected: str
) -> None:
    assert old in WITH_OBJECT
    (problem,) = specs.find_problems(specs.parse(WITH_OBJECT.replace(old, new, 1)))

    assert expected in problem


def test_origin_still_to_be_asked_is_reported_once() -> None:
    text = WITH_OBJECT.replace("palo = { value = 30, tolerance = 0.5 }", "")
    text = text.replace("[missing]", '[missing]\npalo = "diametro"')

    assert specs.find_problems(specs.parse(text)) == ["misura ancora da chiedere: palo (diametro)"]


def test_object_measures_alone_are_not_a_part() -> None:
    text = 'unit = "mm"\n[object]\npalo = { value = 30, tolerance = 0.5 }\n'

    assert "nessuna misura" in specs.find_problems(specs.parse(text))


def test_change_of_an_object_measure_cancels_the_confirmation() -> None:
    confirmed = specs.confirm(WITH_OBJECT, TODAY)

    with pytest.raises(Agent3dError, match="cambiate dopo la conferma"):
        specs.check(specs.parse(confirmed.replace("value = 30", "value = 31")))


def test_fingerprint_of_specs_in_the_first_format_does_not_change() -> None:
    # Computed before objects and angles existed: confirmations given then must stay valid.
    before = "sha256:4f40ab8057d9408b4641b1a44f103357ebd0cff27019af0d27bced6f46025d54"

    assert specs.fingerprint(specs.parse(COMPLETE)) == before


def test_declared_printing_constraints_are_an_answer() -> None:
    old = "constraints = []\nno_constraints = true"
    assert problems(old, 'constraints = ["senza supporti"]') == []


@pytest.mark.parametrize("text", ["unit = ", "measures = 3", "criteria = 3", "criteria = [3]"])
def test_unreadable_structure_is_an_expected_error(text: str) -> None:
    with pytest.raises(Agent3dError, match=SPECS_FILE):
        specs.parse(text)


def test_complete_specs_without_confirmation_are_reported() -> None:
    with pytest.raises(Agent3dError, match="non ancora confermate"):
        specs.check(specs.parse(COMPLETE))


def test_confirmation_keeps_the_text_and_is_valid() -> None:
    confirmed = specs.confirm(COMPLETE, TODAY)

    assert confirmed.startswith(COMPLETE)
    assert specs.check(specs.parse(confirmed)) == TODAY


def test_change_after_the_confirmation_cancels_it_until_confirmed_again() -> None:
    changed = specs.confirm(COMPLETE, TODAY).replace("value = 80", "value = 81")

    with pytest.raises(Agent3dError, match="cambiate dopo la conferma del 2026-01-02"):
        specs.check(specs.parse(changed))

    again = specs.confirm(changed, date(2026, 1, 3))
    assert again.count("[confirmation]") == 1
    assert specs.check(specs.parse(again)) == date(2026, 1, 3)


def test_comments_and_layout_do_not_cancel_the_confirmation() -> None:
    confirmed = specs.confirm(COMPLETE, TODAY).replace("# Commento del maker", "# Altro\n")

    assert specs.check(specs.parse(confirmed)) == TODAY


def test_sections_added_after_the_confirmation_are_kept() -> None:
    added = '\n# Aggiunto\n[[criteria]]\ncheck = "altezza lungo Z"\nmeasure = "altezza"\n'

    again = specs.confirm(specs.confirm(COMPLETE, TODAY) + added, TODAY)

    assert "# Aggiunto" in again
    assert len(specs.parse(again)["criteria"]) == 3
    assert specs.check(specs.parse(again)) == TODAY


def test_incomplete_specs_cannot_be_confirmed() -> None:
    with pytest.raises(Agent3dError, match="incomplete:\n- misura ancora da chiedere: fori"):
        specs.confirm(COMPLETE.replace("[missing]", '[missing]\nfori = "viti"'), TODAY)


def test_incomplete_specs_are_reported_even_if_confirmed_before() -> None:
    confirmed = specs.confirm(COMPLETE, TODAY).replace("[missing]", '[missing]\nfori = "viti"')

    with pytest.raises(Agent3dError, match="incomplete"):
        specs.check(specs.parse(confirmed))


@pytest.mark.parametrize(
    "text",
    [
        # The same words inside a string are content, not the confirmation.
        COMPLETE.replace('"staffa"', '"""\nstaffa\n[confirmation]\n"""'),
        COMPLETE + "\n[ confirmation ]\ndate = 2026-01-01\n",
    ],
)
def test_text_that_cannot_be_edited_safely_is_refused(text: str) -> None:
    with pytest.raises(Agent3dError, match="impossibile scrivere la conferma"):
        specs.confirm(text, TODAY)


def test_confirmation_written_by_hand_is_not_valid() -> None:
    forged = COMPLETE + '\n[confirmation]\ndate = 2026-01-02\nfingerprint = "ok"\n'
    with pytest.raises(Agent3dError, match="cambiate dopo la conferma"):
        specs.check(specs.parse(forged))

    with pytest.raises(Agent3dError, match="non è leggibile"):
        specs.check(specs.parse(COMPLETE + '\n[confirmation]\ndate = "oggi"\n'))
