"""Verification of a saved model, with the real SolidCraft and filesystem."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from agent_3d_designer import checks
from agent_3d_designer.solidcraft import Geometry

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
MEASURES = {
    "larghezza": 60,
    "profondita": 30,
    "altezza": 40,
    "spessore": 4,
    "diametro_fori": 4.5,
    "distanza_foro": 10,
    "interasse": 30,
    "raggio": 3,
}
SPECS = (
    'unit = "mm"\ndescription = "staffa a L"\n[printing]\nno_constraints = true\n[measures]\n'
    + "".join(f"{name} = {{ value = {v}, tolerance = 0.1 }}\n" for name, v in MEASURES.items())
    + "".join(f'[[criteria]]\ncheck = "{name}"\nmeasure = "{name}"\n' for name in MEASURES)
)
QUERIES = {
    "larghezza": 'query = "size"\naxis = "x"',
    "profondita": 'query = "size"\naxis = "y"',
    "altezza": 'query = "size"\naxis = "z"',
    "spessore": 'query = "distance"\nfaces = ["F1:-z", "F1:+z"]',
    "diametro_fori": 'query = "hole_diameter"\nfeatures = ["Foro1", "Foro2"]\ncount = 2',
    "distanza_foro": 'query = "distance"\nfaces = ["F1:+x", "F4:side"]',
    "interasse": 'query = "distance"\nfaces = ["F3:side", "F4:side"]',
    "raggio": 'query = "radius"\nfaces = ["F5:blend(F1:+x|F1:-y)"]',
}
CHECKS = "".join(
    f'[[checks]]\nmeasure = "{name}"\ncheck = "{name}"\n{query}\n'
    for name, query in QUERIES.items()
)


def run(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, *args], cwd=repository, capture_output=True, text=True)


def cad(*args: str) -> None:
    subprocess.run(["solidcraft-cli", *args], check=True, capture_output=True, timeout=120)


def save_model(project: Path, *steps: tuple[str, dict[str, Any]]) -> None:
    script = project.parent.parent / "script.json"
    script.write_text(json.dumps([{"id": name, "params": params} for name, params in steps]))
    cad("run", str(script), "--save", str(project / "model.sc"))


def change(project: Path, name: str, value: str) -> None:
    source = str(project / "model.sc")
    params = json.dumps({"name": name, "expression": value})
    cad("exec", "--in", source, "--save", source, "parameters.change", params)


def report(project: Path) -> dict[str, Any]:
    return tomllib.loads((project / "verification.toml").read_text(encoding="utf-8"))


def rows(project: Path) -> dict[str, dict[str, Any]]:
    return {row["name"]: row for row in report(project)["checks"]}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    assert run(root, "new", "staffa").returncode == 0
    folder = root / "projects/staffa"
    (folder / "specs.toml").write_text(SPECS, encoding="utf-8")
    (folder / "checks.toml").write_text(CHECKS, encoding="utf-8")
    assert run(root, "confirm-specs", "staffa").returncode == 0
    hole = {"radius": "diametro_fori/2", "height": 10, "operation": "cut"}
    save_model(
        folder,
        *(("parameters.add", {"name": n, "expression": f"{v} mm"}) for n, v in MEASURES.items()),
        ("solid.box", {"length": "larghezza", "width": "profondita", "height": "spessore"}),
        (
            "solid.box",
            {
                "length": "spessore",
                "width": "profondita",
                "height": "altezza",
                "operation": "join",
            },
        ),
        (
            "solid.cylinder",
            {
                **hole,
                "base": ["larghezza - distanza_foro - interasse", "profondita/2", -1],
                "name": "Foro1",
            },
        ),
        (
            "solid.cylinder",
            {**hole, "base": ["larghezza - distanza_foro", "profondita/2", -1], "name": "Foro2"},
        ),
        ("solid.fillet", {"edges": [[60, 0, 2]], "radius": "raggio"}),
    )
    return folder


def test_correct_model_passes_and_any_change_invalidates_it(project: Path) -> None:
    root = project.parent.parent

    measured = run(root, "verify", "staffa")

    assert measured.returncode == 0, measured.stdout + measured.stderr
    assert "non ancora superata" in measured.stdout
    assert report(project)["passed"] is False
    found = rows(project)
    assert {name: found[name]["measured"] for name in MEASURES} == pytest.approx(MEASURES)
    assert {found[name]["outcome"] for name in [*MEASURES, "solido"]} == {"superato"}
    assert found["larghezza"]["expected"] == 60
    assert found["larghezza"]["tolerance"] == 0.1
    assert found["render"]["outcome"] == "non eseguito"
    assert "verifica non superata" in run(root, "list").stdout

    reviewed = run(root, "review-renders", "staffa", "--passed", "--reason", "staffa a L")
    assert reviewed.returncode == 0, reviewed.stderr
    assert report(project)["passed"] is True
    assert "modello verificato" in run(root, "list").stdout

    original = (project / "model.sc").read_bytes()
    change(project, "altezza", "41 mm")
    assert "da riverificare" in run(root, "list").stdout
    stale = run(root, "review-renders", "staffa", "--passed", "--reason", "staffa a L")
    assert stale.returncode == 1
    assert "cambiati dopo le misure" in stale.stderr

    (project / "model.sc").write_bytes(original)
    assert "modello verificato" in run(root, "list").stdout
    changed = SPECS.replace("value = 40", "value = 41")
    (project / "specs.toml").write_text(changed, encoding="utf-8")
    assert run(root, "confirm-specs", "staffa").returncode == 0
    assert "da riverificare" in run(root, "list").stdout


def test_thickness_and_diameter_of_a_face_are_read_from_the_cad(project: Path) -> None:
    geometry = Geometry(project / "model.sc")

    assert checks.measure({"query": "min_thickness"}, geometry) == pytest.approx([4])
    diameter = {"query": "diameter", "faces": ["F3:side", "F4:side"]}
    assert checks.measure(diameter, geometry) == pytest.approx([4.5, 4.5])


def test_measure_out_of_tolerance_fails_even_with_good_renders(project: Path) -> None:
    root = project.parent.parent
    change(project, "larghezza", "60.5 mm")
    change(project, "diametro_fori", "5 mm")

    result = run(root, "verify", "staffa")

    assert result.returncode == 1
    assert "larghezza: non superato — atteso 60 ± 0.1 mm, misurato 60.5 mm" in result.stdout
    found = rows(project)
    assert found["diametro_fori"]["measured"] == pytest.approx(5)
    failed = {name for name, row in found.items() if row["outcome"] == "non superato"}
    assert failed == {"larghezza", "diametro_fori"}
    reviewed = run(root, "review-renders", "staffa", "--passed", "--reason", "staffa a L")
    assert reviewed.returncode == 1
    assert report(project)["passed"] is False


def test_renders_judged_wrong_keep_the_verification_from_passing(project: Path) -> None:
    root = project.parent.parent
    assert run(root, "verify", "staffa").returncode == 0

    result = run(root, "review-renders", "staffa", "--failed", "--reason", "foro sul lato opposto")

    assert result.returncode == 1
    assert rows(project)["render"]["reason"] == "foro sul lato opposto"
    assert "verifica non superata" in run(root, "list").stdout


def test_open_surface_is_not_a_solid(project: Path) -> None:
    root = project.parent.parent
    save_model(
        project,
        ("solid.box", {"length": 60, "width": 30, "height": 4}),
        ("surface.unstitch", {"body": "Body1", "faces": [[30, 15, 4]]}),
    )

    result = run(root, "verify", "staffa")

    assert result.returncode == 1
    assert rows(project)["solido"]["outcome"] == "non superato"
    assert "corpi non chiusi" in rows(project)["solido"]["reason"]


def test_checks_that_cannot_be_run_are_reported_and_block(project: Path) -> None:
    root = project.parent.parent
    # SolidCraft still sees a hole that breaks through the side, but it splits the side face.
    change(project, "distanza_foro", "1 mm")
    changed = CHECKS.replace('query = "size"\naxis = "z"', 'query = "volume"')
    changed = changed.replace("count = 2", "count = 3")
    (project / "checks.toml").write_text(changed, encoding="utf-8")

    result = run(root, "verify", "staffa")

    assert result.returncode == 1
    found = rows(project)
    assert found["diametro_fori"]["outcome"] == "non eseguito"
    assert "trovati 2 fori invece di 3" in found["diametro_fori"]["reason"]
    assert found["distanza_foro"]["outcome"] == "non eseguito"
    assert found["altezza"]["outcome"] == "non eseguito"
    assert "measured" not in found["altezza"]
    assert "altezza: non eseguito — atteso 40 ± 0.1 mm, misurato nessuno" in result.stdout


def test_broken_model_replaces_the_previous_report(project: Path) -> None:
    root = project.parent.parent
    source = project / "model.sc"
    assert run(root, "verify", "staffa").returncode == 0
    assert run(root, "review-renders", "staffa", "--passed", "--reason", "ok").returncode == 0
    broken = ("--param", "spessore=0", "--allow-errors", "--save", str(source))
    cad("run", "--in", str(source), *broken)

    result = run(root, "verify", "staffa")

    assert result.returncode == 1
    assert report(project)["passed"] is False
    assert {row["outcome"] for row in rows(project).values()} == {"non eseguito"}
    refused = run(root, "review-renders", "staffa", "--passed", "--reason", "ok")
    assert refused.returncode == 1
    assert "mancano i render" in refused.stderr


def test_verification_needs_confirmed_specs_a_model_and_valid_queries(project: Path) -> None:
    root = project.parent.parent
    early = run(root, "review-renders", "staffa", "--passed", "--reason", "ok")
    assert "nessuna verifica" in early.stderr

    (project / "checks.toml").write_text(CHECKS.replace('check = "raggio"', 'check = "r"'))
    assert "criterio delle specifiche" in run(root, "verify", "staffa").stderr

    (project / "model.sc").unlink()
    assert "manca il sorgente" in run(root, "verify", "staffa").stderr

    (project / "specs.toml").write_text(SPECS, encoding="utf-8")
    assert "non ancora confermate" in run(root, "verify", "staffa").stderr
    assert not (project / "verification.toml").exists()


WEDGE_SPECS = """\
unit = "mm"
description = "cuneo che regge un palo"
[object]
palo = { value = 30, tolerance = 0.5 }
[measures]
base = { value = 40, tolerance = 0.1, from = "palo" }
inclinazione = { value = 70, tolerance = 0.5, unit = "deg" }
[printing]
no_constraints = true
[[criteria]]
check = "ingombro lungo X"
measure = "base"
[[criteria]]
check = "angolo tra base e faccia inclinata"
measure = "inclinazione"
"""


def test_angle_is_measured_and_object_measures_are_ignored(project: Path) -> None:
    root = project.parent.parent
    (project / "specs.toml").write_text(WEDGE_SPECS, encoding="utf-8")
    assert run(root, "confirm-specs", "staffa").returncode == 0
    save_model(
        project,
        ("parameters.add", {"name": "base", "expression": "40 mm"}),
        ("parameters.add", {"name": "inclinazione", "expression": "70 deg"}),
        ("sketch.create", {"plane": "XZ"}),
        (
            "sketch.line",
            {
                "points": [[0, 0], ["base", 0], ["base - 10 mm/tan(inclinazione)", 10], [0, 10]],
                "closed": True,
            },
        ),
        ("solid.extrude", {"distance": 20}),
    )
    # The same slope is seen at 70 degrees from the base and at 110 from the opposite face.
    geometry = Geometry(project / "model.sc")
    for side, angle in (("l1", 70), ("l3", 110)):
        query = {"query": "angle", "faces": [f"F2:side:{side}", "F2:side:l2"]}
        assert checks.measure(query, geometry) == pytest.approx([angle])
    (project / "checks.toml").write_text(
        '[[checks]]\nmeasure = "base"\ncheck = "ingombro lungo X"\nquery = "size"\naxis = "x"\n'
        '[[checks]]\nmeasure = "inclinazione"\ncheck = "angolo tra base e faccia inclinata"\n'
        'query = "angle"\nfaces = ["F2:side:l1", "F2:side:l2"]\n'
    )

    matching = run(root, "check-model", "staffa")
    assert matching.returncode == 0, matching.stderr
    assert "inclinazione = 70°" in matching.stdout
    measured = run(root, "verify", "staffa")
    assert measured.returncode == 0, measured.stdout + measured.stderr
    assert rows(project)["inclinazione"]["measured"] == pytest.approx(70)
    assert rows(project)["inclinazione"]["unit"] == "deg"
    assert "palo" not in rows(project)

    change(project, "inclinazione", "71 deg")
    different = run(root, "check-model", "staffa")
    assert "nel modello è 71°, nelle specifiche 70°" in different.stderr
    wrong = run(root, "verify", "staffa")
    assert wrong.returncode == 1
    assert "inclinazione: non superato — atteso 70 ± 0.5°, misurato 71°" in wrong.stdout
    assert rows(project)["base"]["outcome"] == "superato"
