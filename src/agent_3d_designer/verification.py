"""Verification of a 3D project: its checks and the report that says what was examined."""

import hashlib
import json
import os
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path
from typing import Any

from agent_3d_designer import checks, model, solidcraft, specs
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import CHECKS_FILE

VERIFICATION_FILE = "verification.toml"
SOLID_CHECK = "solido"
RENDER_CHECK = "render"

# Far below any tolerance: it only absorbs floating point rounding.
_ROUNDING = 1e-6

_RENDERS_TO_REVIEW = "render da guardare: registra l'esito con agent-3d review-renders"


class Outcome(StrEnum):
    PASSED = "superato"
    FAILED = "non superato"
    NOT_RUN = "non eseguito"


@dataclass(frozen=True)
class Check:
    """A row of the report; the numbers, in `unit`, are only in the checks of a measure."""

    name: str
    description: str
    outcome: Outcome
    reason: str = ""
    expected: float | None = None
    tolerance: float | None = None
    measured: float | None = None
    query: str = ""
    unit: str = specs.MILLIMETRES


@dataclass(frozen=True)
class Verification:
    """The outcome, with the fingerprints of the specs and of the source it refers to."""

    passed: bool
    specs_fingerprint: str
    source_fingerprint: str

    def is_current(self, project_specs: specs.Specs, source: bytes) -> bool:
        """Say whether specs and source are still the examined ones."""
        return self.specs_fingerprint == specs.fingerprint(
            project_specs
        ) and self.source_fingerprint == source_fingerprint(source)


@dataclass(frozen=True)
class Report:
    """Every check of a verification. It passes only if all of them were run and passed."""

    specs_fingerprint: str
    source_fingerprint: str
    checks: tuple[Check, ...]

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(item.outcome is Outcome.PASSED for item in self.checks)

    @property
    def only_renders_missing(self) -> bool:
        """Say whether everything passed but the renders, which are drawn and not yet judged."""
        pending = [item for item in self.checks if item.outcome is not Outcome.PASSED]
        return [(item.name, item.reason) for item in pending] == [
            (RENDER_CHECK, _RENDERS_TO_REVIEW)
        ]


def source_fingerprint(source: bytes) -> str:
    """Identify the exact content of the CAD source."""
    return f"sha256:{hashlib.sha256(source).hexdigest()}"


def parse(content: bytes) -> Verification:
    """Read the outcome and the fingerprints; other keys are allowed and ignored."""
    data = _load(content)
    passed = data.get("passed")
    fingerprints = data.get("fingerprints")
    if not isinstance(passed, bool) or not isinstance(fingerprints, dict):
        raise Agent3dError(f"{VERIFICATION_FILE}: servono passed e la sezione [fingerprints].")
    examined_specs, examined_source = fingerprints.get("specs"), fingerprints.get("source")
    if not isinstance(examined_specs, str) or not isinstance(examined_source, str):
        raise Agent3dError(f"{VERIFICATION_FILE}: [fingerprints] deve contenere specs e source.")
    return Verification(passed, examined_specs, examined_source)


def parse_report(content: bytes) -> Report:
    """Read back a whole report written by `format_report`."""
    result = parse(content)
    try:
        rows = tuple(
            Check(**{**item, "outcome": Outcome(item["outcome"])})
            for item in _load(content)["checks"]
        )
    except (KeyError, TypeError, ValueError) as error:
        raise Agent3dError(
            f"{VERIFICATION_FILE}: controlli non leggibili, ripeti la verifica."
        ) from error
    return Report(result.specs_fingerprint, result.source_fingerprint, rows)


def format_report(report: Report) -> str:
    """Return the text of the report file."""
    lines = [
        "# Scritto da agent-3d verify e review-renders: non modificarlo a mano.",
        '# Misure in mm; angoli, con unit = "deg", in gradi.',
        f"passed = {str(report.passed).lower()}",
        "",
        "[fingerprints]",
        f"specs = {_toml_string(report.specs_fingerprint)}",
        f"source = {_toml_string(report.source_fingerprint)}",
    ]
    for item in report.checks:
        lines += ["", "[[checks]]"]
        for key, value in vars(item).items():
            if isinstance(value, float):
                lines.append(f"{key} = {round(value, 6)}")
            elif value and (key, value) != ("unit", specs.MILLIMETRES):
                lines.append(f"{key} = {_toml_string(value)}")
    return "\n".join(lines) + "\n"


def check_solid(geometry: checks.Geometry) -> Check:
    """Check that the model has bodies and that all of them are closed."""
    description = "tutti i corpi sono solidi chiusi"
    try:
        bodies = geometry.bodies
    except Agent3dError as error:
        return Check(SOLID_CHECK, description, Outcome.NOT_RUN, str(error))
    if not bodies:
        return Check(SOLID_CHECK, description, Outcome.FAILED, "il modello non contiene corpi")
    still_open = [body.name for body in bodies if not body.closed]
    if still_open:
        reason = f"corpi non chiusi: {', '.join(still_open)}"
        return Check(SOLID_CHECK, description, Outcome.FAILED, reason)
    return Check(SOLID_CHECK, description, Outcome.PASSED, f"corpi: {len(bodies)}")


def check_measures(
    project_specs: specs.Specs,
    queries: Mapping[checks.Criterion, checks.Query],
    geometry: checks.Geometry,
) -> list[Check]:
    """Compare every measure of the part with the model; one that cannot be is not run.

    The measures of the object to fit are not of the part, so the report does not mention them.
    """
    result = []
    criteria = _criteria(project_specs)
    for table in specs.PART_TABLES:
        for name, entry in project_specs.get(table, {}).items():
            texts = [check for measure, check in criteria if measure == name]
            expected, tolerance = float(entry["value"]), float(entry["tolerance"])
            pending = Check(
                name,
                "",
                Outcome.NOT_RUN,
                expected=expected,
                tolerance=tolerance,
                unit=specs.entry_unit(entry),
            )
            if not texts:
                reason = "nessun criterio di verifica nelle specifiche"
                result.append(replace(pending, reason=reason))
            for text in texts:
                query = queries.get((name, text))
                result.append(
                    _check_measure(
                        replace(pending, description=text), expected, tolerance, query, geometry
                    )
                )
    return result


def verify_project(project: Path) -> Report:
    """Measure the saved source, redraw its renders and write the report of the project."""
    project_specs = specs.load_project(project)
    specs.check(project_specs)
    source = model.find_source(project)
    queries = checks.load_project(project, _criteria(project_specs))
    solidcraft.check_version()
    examined = _read(source)
    path = project / VERIFICATION_FILE
    try:
        # Removed first: after a failure the previous outcome cannot pass for the new one.
        path.unlink(missing_ok=True)
    except OSError as error:
        raise Agent3dError(f"impossibile sostituire {path}: {error.strerror}.") from error

    geometry = solidcraft.Geometry(source)
    report = Report(
        specs.fingerprint(project_specs),
        source_fingerprint(examined),
        (
            check_solid(geometry),
            *check_measures(project_specs, queries, geometry),
            _check_renders(lambda: model.render_project(project)),
        ),
    )
    _require_current(report, project)
    _write(path, report)
    return report


def review_renders(project: Path, passed: bool, reason: str) -> Report:
    """Record in the report how the renders of the verified source look."""
    if not reason.strip():
        raise Agent3dError("indica il motivo dell'esito: che cosa si vede nei render.")
    path = project / VERIFICATION_FILE
    if not path.is_file():
        raise Agent3dError("nessuna verifica da completare: esegui prima agent-3d verify.")
    report = parse_report(_read(path))
    _require_current(report, project)
    if not all(image.is_file() for image in model.render_paths(project)):
        raise Agent3dError("mancano i render della verifica: esegui di nuovo agent-3d verify.")
    outcome = Outcome.PASSED if passed else Outcome.FAILED
    reviewed = replace(
        report,
        checks=tuple(
            replace(item, outcome=outcome, reason=reason.strip())
            if item.name == RENDER_CHECK and item.expected is None
            else item
            for item in report.checks
        ),
    )
    _write(path, reviewed)
    return reviewed


def _criteria(project_specs: specs.Specs) -> list[checks.Criterion]:
    return [(item["measure"], item["check"]) for item in project_specs["criteria"]]


def _check_measure(
    base: Check,
    expected: float,
    tolerance: float,
    query: checks.Query | None,
    geometry: checks.Geometry,
) -> Check:
    if query is None:
        return replace(base, reason=f"nessuna interrogazione in {CHECKS_FILE}")
    base = replace(base, query=checks.describe(query))
    try:
        values = checks.measure(query, geometry)
    except Agent3dError as error:
        return replace(base, reason=str(error))
    if checks.unit(query) != base.unit:
        reason = f"l'interrogazione misura in {checks.unit(query)}, la specifica è in {base.unit}"
        return replace(base, reason=reason)
    worst = max(values, key=lambda value: abs(value - expected))
    within = abs(worst - expected) <= tolerance + _ROUNDING
    return replace(
        base,
        outcome=Outcome.PASSED if within else Outcome.FAILED,
        reason="" if within else "fuori tolleranza",
        measured=worst,
    )


def _check_renders(draw: Callable[[], Sequence[Path]]) -> Check:
    description = "il pezzo nei render è quello descritto nelle specifiche"
    try:
        draw()
    except Agent3dError as error:
        return Check(RENDER_CHECK, description, Outcome.NOT_RUN, str(error))
    return Check(RENDER_CHECK, description, Outcome.NOT_RUN, _RENDERS_TO_REVIEW)


def _require_current(report: Report, project: Path) -> None:
    examined = Verification(False, report.specs_fingerprint, report.source_fingerprint)
    if not examined.is_current(specs.load_project(project), _read(model.find_source(project))):
        raise Agent3dError(
            "specifiche o modello cambiati dopo le misure: esegui di nuovo agent-3d verify."
        )


def _load(content: bytes) -> dict[str, Any]:
    try:
        return tomllib.loads(content.decode("utf-8"))
    except ValueError as error:
        raise Agent3dError(f"{VERIFICATION_FILE} non è un file TOML valido: {error}.") from error


def _toml_string(value: str) -> str:
    # A JSON string is a TOML one, except for DEL, which TOML wants escaped.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise Agent3dError(f"impossibile leggere {path}: {error.strerror}.") from error


def _write(path: Path, report: Report) -> None:
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        temporary.write_text(format_report(report), encoding="utf-8")
        os.replace(temporary, path)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        raise Agent3dError(f"impossibile scrivere {path}: {error.strerror}.") from error
