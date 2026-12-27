"""Specifications of a 3D project: completeness check and maker's confirmation."""

import hashlib
import json
import math
import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import SPECS_FILE

type Specs = Mapping[str, Any]

CONFIRMATION = "confirmation"
MILLIMETRES = "mm"
DEGREES = "deg"
# The measures of the part, which the model must have; those of the object to fit are not.
PART_TABLES = ("measures", "assumptions")
OBJECT = "object"

_TABLES = ("missing", OBJECT, *PART_TABLES, "printing", CONFIRMATION)
_KEYS = {"unit", "description", "criteria", *_TABLES}
_OBJECT_KEYS = {"value", "tolerance", "tolerance_reason", "unit"}
_MEASURE_KEYS = {*_OBJECT_KEYS, "from"}
_ASSUMPTION_KEYS = {"value", "tolerance", "reason", "unit", "from"}
_PRINTING_KEYS = {"constraints", "no_constraints"}
_CRITERION_KEYS = {"check", "measure"}

# Measures become CAD parameters used in expressions, where "-" is a subtraction.
_MEASURE_NAME = re.compile(r"[a-z][a-z0-9_]*")

_CONFIRMATION_COMMENT = "# Scritta da agent-3d confirm-specs: non modificarla a mano."
_CONFIRMATION_BLOCK = re.compile(
    rf"\n*^(?:{re.escape(_CONFIRMATION_COMMENT)}\n)?"
    r"\[confirmation\][^\n]*(?:\n(?:date|fingerprint)[ \t]*=[^\n]*)*\n?",
    re.MULTILINE,
)


@dataclass(frozen=True)
class Quantity:
    """A value with its unit: millimetres for a length, degrees for an angle."""

    value: float
    unit: str = MILLIMETRES

    def __str__(self) -> str:
        return with_unit(f"{self.value:g}", self.unit)


def with_unit(number: str, unit: str) -> str:
    """Return a number followed by its unit, as shown to the maker."""
    return f"{number}°" if unit == DEGREES else f"{number} {unit}"


def entry_unit(entry: Specs) -> str:
    """Return the unit of a measure, which is written only when it is not the usual one."""
    unit: str = entry.get("unit", MILLIMETRES)
    return unit


def parse(text: str) -> dict[str, Any]:
    """Read the specs, refusing a text whose basic structure is not the documented one."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise Agent3dError(f"{SPECS_FILE} non è un file TOML valido: {error}.") from error
    for name in _TABLES:
        if not isinstance(data.get(name, {}), dict):
            raise Agent3dError(f"{SPECS_FILE}: {name} deve essere una sezione [{name}].")
    criteria = data.get("criteria", [])
    if not isinstance(criteria, list) or not all(isinstance(item, dict) for item in criteria):
        raise Agent3dError(f"{SPECS_FILE}: ogni criterio deve essere una sezione [[criteria]].")
    return data


def find_problems(specs: Specs) -> list[str]:
    """Return everything that keeps the specs from being complete."""
    problems = _unknown_keys("il file", specs, _KEYS)
    if specs.get("unit") != MILLIMETRES:
        problems.append('unit deve essere "mm"')
    if not _is_text(specs.get("description")):
        problems.append("manca la descrizione del pezzo (description)")
    problems += _measure_problems(specs)
    problems += _printing_problems(specs.get("printing", {}))
    problems += _criteria_problems(specs)
    return problems


def fingerprint(specs: Specs) -> str:
    """Identify the content of the specs, whatever their comments, layout and confirmation."""
    content = {key: value for key, value in specs.items() if key != CONFIRMATION}
    canonical = json.dumps(content, sort_keys=True, ensure_ascii=False, default=str)
    return f"sha256:{hashlib.sha256(canonical.encode()).hexdigest()}"


def check(specs: Specs) -> date:
    """Return the date of the confirmation, or fail if the specs are not ready for modelling."""
    _require_complete(specs)
    confirmation = specs.get(CONFIRMATION)
    if not confirmation:
        raise Agent3dError("specifiche complete ma non ancora confermate dal maker.")
    confirmed_on = confirmation.get("date")
    if type(confirmed_on) is not date:
        raise Agent3dError("la conferma delle specifiche non è leggibile: va ripetuta.")
    if confirmation.get("fingerprint") != fingerprint(specs):
        raise Agent3dError(
            f"specifiche cambiate dopo la conferma del {confirmed_on}: "
            "il maker deve confermarle di nuovo."
        )
    return confirmed_on


def confirm(text: str, today: date) -> str:
    """Return the text of the specs with the confirmation of their current content."""
    specs = parse(text)
    _require_complete(specs)
    confirmation = {"date": today, "fingerprint": fingerprint(specs)}
    confirmed = (
        _CONFIRMATION_BLOCK.sub("\n", text).rstrip("\n")
        + f"\n\n{_CONFIRMATION_COMMENT}\n[{CONFIRMATION}]\n"
        + f'date = {today.isoformat()}\nfingerprint = "{confirmation["fingerprint"]}"\n'
    )
    # The text is edited without a TOML writer, to keep comments: prove that nothing else changed.
    try:
        unchanged = tomllib.loads(confirmed) == {**specs, CONFIRMATION: confirmation}
    except tomllib.TOMLDecodeError:
        unchanged = False
    if not unchanged:
        raise Agent3dError(
            f"impossibile scrivere la conferma in {SPECS_FILE}: "
            "elimina a mano la sezione [confirmation] e riprova."
        )
    return confirmed


def load_project(project: Path) -> Specs:
    """Read the specs of a project folder, whether or not they are complete."""
    return parse(_read(project / SPECS_FILE))


def check_project(project: Path) -> date:
    """Check the specs of a project folder."""
    return check(load_project(project))


def confirmed_measures(project: Path) -> dict[str, Quantity]:
    """Return every measure and assumption of the part, or fail if they are not confirmed."""
    specs = load_project(project)
    check(specs)
    return {
        name: Quantity(float(entry["value"]), entry_unit(entry))
        for table in PART_TABLES
        for name, entry in specs.get(table, {}).items()
    }


def confirm_project(project: Path, today: date) -> None:
    """Write the maker's confirmation in the specs of a project folder."""
    path = project / SPECS_FILE
    confirmed = confirm(_read(path), today)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        temporary.write_text(confirmed, encoding="utf-8")
        os.replace(temporary, path)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        raise Agent3dError(f"impossibile scrivere {path}: {error.strerror}.") from error


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {path}: {error.strerror}.") from error
    except UnicodeDecodeError as error:
        raise Agent3dError(f"{path} non è un file di testo UTF-8.") from error


def _require_complete(specs: Specs) -> None:
    problems = find_problems(specs)
    if problems:
        raise Agent3dError("\n- ".join(["specifiche incomplete:", *problems]))


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_positive_number(value: object) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 0
    )


def _unknown_keys(where: str, table: Specs, known: set[str]) -> list[str]:
    return [f"{where} contiene una chiave sconosciuta: {key}" for key in table if key not in known]


def _measure_problems(specs: Specs) -> list[str]:
    missing = specs.get("missing", {})
    mating = specs.get(OBJECT, {})
    measures = specs.get("measures", {})
    assumptions = specs.get("assumptions", {})
    problems = [f"misura ancora da chiedere: {name} ({what})" for name, what in missing.items()]
    if not (missing or measures or assumptions):
        problems.append("nessuna misura")

    names = [*missing, *mating, *measures, *assumptions]
    for name in dict.fromkeys(names):
        if not _MEASURE_NAME.fullmatch(name):
            problems.append(
                f"nome di misura non valido: {name!r} "
                "(usa minuscole senza accenti, cifre e _, iniziando con una lettera)"
            )
        if names.count(name) > 1:
            problems.append(
                f"{name} compare in più sezioni tra missing, object, measures e assumptions"
            )

    for table, where, known in (
        (mating, "misura dell'oggetto", _OBJECT_KEYS),
        (measures, "misura", _MEASURE_KEYS),
    ):
        for name, entry in table.items():
            problems += _entry_problems(f"{where} {name}", entry, known)
            if isinstance(entry, dict) and not _is_text(entry.get("tolerance_reason", "-")):
                problems.append(f"{where} {name}: tolerance_reason è vuoto")
    for name, entry in assumptions.items():
        problems += _entry_problems(f"assunzione {name}", entry, _ASSUMPTION_KEYS)
        if isinstance(entry, dict) and not _is_text(entry.get("reason")):
            problems.append(f"assunzione {name}: manca il motivo (reason)")
    for name, entry in [*measures.items(), *assumptions.items()]:
        if not isinstance(entry, dict) or "from" not in entry:
            continue
        origin = entry["from"]
        # One still to be asked is already reported as such.
        if not isinstance(origin, str) or (origin not in mating and origin not in missing):
            problems.append(f"{name}: from rimanda a {origin!r}, che non è una misura dell'oggetto")
    return problems


def _entry_problems(where: str, entry: object, known: set[str]) -> list[str]:
    if not isinstance(entry, dict):
        return [f"{where}: servono value e tolerance"]
    problems = _unknown_keys(where, entry, known)
    unit = entry.get("unit", MILLIMETRES)
    if unit not in (MILLIMETRES, DEGREES):
        return [*problems, f'{where}: unit deve essere "mm" o "deg"']
    kind = "gradi" if unit == DEGREES else "millimetri"
    for key in ("value", "tolerance"):
        if key not in entry:
            problems.append(f"{where}: manca {key}")
        elif not _is_positive_number(entry[key]):
            problems.append(f"{where}: {key} deve essere un numero di {kind} maggiore di zero")
        elif unit == DEGREES and entry[key] >= 180:
            problems.append(f"{where}: {key} deve essere minore di 180 gradi")
    return problems


def _printing_problems(printing: Specs) -> list[str]:
    problems = _unknown_keys("printing", printing, _PRINTING_KEYS)
    constraints = printing.get("constraints", [])
    none_declared = printing.get("no_constraints", False)
    if not isinstance(constraints, list) or not all(_is_text(item) for item in constraints):
        problems.append("printing: constraints deve essere un elenco di testi non vuoti")
    elif not isinstance(none_declared, bool):
        problems.append("printing: no_constraints deve essere true o false")
    elif constraints and none_declared:
        problems.append("printing: ci sono vincoli ma no_constraints è true")
    elif not constraints and not none_declared:
        problems.append("vincoli di stampa ancora da chiedere (printing)")
    return problems


def _criteria_problems(specs: Specs) -> list[str]:
    criteria = specs.get("criteria", [])
    if not criteria:
        return ["nessun criterio di verifica (criteria)"]
    known_measures = {name for table in ("missing", *PART_TABLES) for name in specs.get(table, {})}
    problems = []
    for number, criterion in enumerate(criteria, start=1):
        where = f"criterio {number}"
        problems += _unknown_keys(where, criterion, _CRITERION_KEYS)
        if not _is_text(criterion.get("check")):
            problems.append(f"{where}: manca che cosa si misura sul modello (check)")
        measure = criterion.get("measure")
        if not _is_text(measure):
            problems.append(f"{where}: manca la misura a cui rimanda (measure)")
        elif measure in specs.get(OBJECT, {}):
            problems.append(f"{where}: {measure} è dell'oggetto, non si misura sul modello")
        elif measure not in known_measures:
            problems.append(f"{where}: la misura {measure} non esiste")
    return problems
