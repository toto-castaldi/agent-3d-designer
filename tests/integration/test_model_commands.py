"""Commands on the source model, with the real SolidCraft and filesystem."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
VIEWS = {"iso.png", "front.png", "top.png", "right.png"}
SPECS = """\
unit = "mm"
description = "piastra"
[measures]
larghezza = { value = 60, tolerance = 0.2 }
[assumptions]
spessore = { value = 4, tolerance = 0.2, reason = "rigidità" }
[printing]
no_constraints = true
[[criteria]]
check = "larghezza lungo X"
measure = "larghezza"
"""


def run(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, *args], cwd=repository, capture_output=True, text=True)


def cad(*args: str) -> None:
    subprocess.run(["solidcraft-cli", *args], check=True, capture_output=True, timeout=120)


def save_model(project: Path, *steps: tuple[str, dict[str, Any]]) -> None:
    script = project.parent.parent / "script.json"
    script.write_text(json.dumps([{"id": name, "params": params} for name, params in steps]))
    cad("run", str(script), "--save", str(project / "model.sc"))


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    assert run(root, "new", "piastra").returncode == 0
    folder = root / "projects/piastra"
    (folder / "specs.toml").write_text(SPECS, encoding="utf-8")
    save_model(
        folder,
        ("parameters.add", {"name": "larghezza", "expression": "60 mm"}),
        ("parameters.add", {"name": "spessore", "expression": "4 mm"}),
        ("solid.box", {"length": "larghezza", "width": "larghezza/2", "height": "spessore"}),
    )
    return folder


def test_correction_of_a_measure_reaches_specs_model_and_renders(project: Path) -> None:
    root = project.parent.parent
    source = project / "model.sc"

    unconfirmed = run(root, "check-model", "piastra")
    assert unconfirmed.returncode == 1
    assert "non ancora confermate" in unconfirmed.stderr

    assert run(root, "confirm-specs", "piastra").returncode == 0
    matching = run(root, "check-model", "piastra")
    assert matching.returncode == 0, matching.stderr
    assert "larghezza = 60 mm" in matching.stdout

    rendered = run(root, "render", "piastra")
    assert rendered.returncode == 0, rendered.stderr
    assert "modello in lavorazione (da verificare)" in run(root, "list").stdout
    images = {path.name: path.read_bytes() for path in (project / "renders").iterdir()}
    assert set(images) == VIEWS
    for name, content in images.items():
        assert content.startswith(b"\x89PNG")
        assert str(project / "renders" / name) in rendered.stdout

    (project / "specs.toml").write_text(SPECS.replace("60", "90"), encoding="utf-8")
    assert "(da confermare, modello presente)" in run(root, "list").stdout
    assert run(root, "confirm-specs", "piastra").returncode == 0
    assert "modello in lavorazione (da verificare)" in run(root, "list").stdout
    different = run(root, "check-model", "piastra")
    assert different.returncode == 1
    assert "nel modello è 60 mm, nelle specifiche 90 mm" in different.stderr

    change = json.dumps({"name": "larghezza", "expression": "90 mm"})
    cad("exec", "--in", str(source), "--save", str(source), "parameters.change", change)
    corrected = run(root, "check-model", "piastra")
    assert corrected.returncode == 0, corrected.stderr
    assert run(root, "render", "piastra").returncode == 0
    assert (project / "renders/iso.png").read_bytes() != images["iso.png"]


def test_unused_parameter_and_measure_typed_in_the_model_are_reported(project: Path) -> None:
    root = project.parent.parent
    assert run(root, "confirm-specs", "piastra").returncode == 0
    save_model(
        project,
        ("parameters.add", {"name": "larghezza", "expression": "60 mm"}),
        ("parameters.add", {"name": "spessore", "expression": "4 mm"}),
        ("parameters.add", {"name": "posizione", "expression": "7 mm"}),
        ("solid.box", {"length": 60, "width": 30, "height": "spessore"}),
        # A position does not create a feature input, unlike the size of the box.
        ("solid.cylinder", {"base": ["posizione", 5, 4], "radius": "spessore", "height": 5}),
    )

    result = run(root, "check-model", "piastra")

    assert result.returncode == 1
    assert "larghezza: il parametro esiste ma la geometria non lo usa" in result.stderr
    assert "posizione: valore 7 mm" in result.stderr
    assert "spessore" not in result.stderr


@pytest.mark.parametrize("defect", ["missing", "unreadable", "empty", "failed feature"])
def test_unusable_model_leaves_no_render(project: Path, defect: str) -> None:
    root = project.parent.parent
    source = project / "model.sc"
    (project / "renders").mkdir()
    (project / "renders/iso.png").write_text("old")
    if defect == "missing":
        source.unlink()
    elif defect == "unreadable":
        source.write_text("not a model")
    elif defect == "empty":
        save_model(project, ("parameters.add", {"name": "larghezza", "expression": "60 mm"}))
    else:
        broken = ("--param", "spessore=0", "--allow-errors", "--save", str(source))
        cad("run", "--in", str(source), *broken)

    result = run(root, "render", "piastra")

    assert result.returncode == 1
    assert result.stderr.startswith("Errore: ")
    assert list((project / "renders").iterdir()) == []


def test_renders_are_never_written_through_a_link(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "iso.png").write_text("not a render")
    (project / "renders").symlink_to(outside)

    result = run(project.parent.parent, "render", "piastra")

    assert result.returncode == 1
    assert "collegamento" in result.stderr
    assert (outside / "iso.png").read_text() == "not a render"


def test_renders_are_ignored_by_git() -> None:
    repository = Path(__file__).resolve().parents[2]
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", "projects/piastra/renders/iso.png"], cwd=repository
    )
    assert ignored.returncode == 0
