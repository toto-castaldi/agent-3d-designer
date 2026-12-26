"""Export of a verified model, with the real SolidCraft, filesystem and git."""

import json
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from agent_3d_designer import exports, solidcraft, specs, verification
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.verification import Check, Outcome, Report

pytestmark = pytest.mark.integration

COMMAND = Path(sys.executable).with_name("agent-3d")
REPOSITORY = Path(__file__).parents[2]
NAME = "staffa-mensola"
SPECS = """\
unit = "mm"
description = "piastra con perno forato"
[printing]
no_constraints = true
[measures]
larghezza = { value = 60, tolerance = 0.1 }
[[criteria]]
check = "larghezza"
measure = "larghezza"
"""
CHECKS = '[[checks]]\nmeasure = "larghezza"\ncheck = "larghezza"\nquery = "size"\naxis = "x"\n'
PLATE = ("solid.box", {"length": "larghezza", "width": 30, "height": 4})
PIN = {"radius": 10, "height": 20, "base": [30, 15, 0]}
FILES = [f"{NAME}.3mf", f"{NAME}.step", f"{NAME}.stl"]

type Size = tuple[float, float, float]


def run(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([COMMAND, *args], cwd=repository, capture_output=True, text=True)


def save_model(project: Path, *steps: tuple[str, dict[str, Any]]) -> None:
    parameter = ("parameters.add", {"name": "larghezza", "expression": "60 mm"})
    script = project.parent.parent / "script.json"
    script.write_text(json.dumps([{"id": i, "params": p} for i, p in (parameter, *steps)]))
    subprocess.run(
        ["solidcraft-cli", "run", str(script), "--save", str(project / "model.sc")],
        check=True,
        capture_output=True,
        timeout=120,
    )


def mark_verified(project: Path) -> None:
    """Write the report of a passed verification, whose own tests are elsewhere."""
    report = Report(
        specs.fingerprint(specs.load_project(project)),
        verification.source_fingerprint((project / "model.sc").read_bytes()),
        (Check("solido", "chiuso", Outcome.PASSED),),
    )
    (project / "verification.toml").write_text(verification.format_report(report))


def exported(project: Path) -> list[str]:
    """Every entry of the folder, so that a leftover temporary one is seen too."""
    return sorted(path.name for path in (project / "exports").iterdir() if path.name != ".gitkeep")


def read_stl(path: Path) -> tuple[Size, float]:
    data = path.read_bytes()
    (count,) = struct.unpack_from("<I", data, 80)
    triangles = []
    for index in range(count):
        values = struct.unpack_from("<9f", data, 84 + 50 * index + 12)
        triangles.append((values[0:3], values[3:6], values[6:9]))
    return measure(triangles)


def read_3mf(path: Path) -> tuple[Size, float]:
    space = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
    assert root.get("unit") == "millimeter"
    points = [
        tuple(float(vertex.attrib[axis]) for axis in "xyz")
        for vertex in root.iter(f"{space}vertex")
    ]
    return measure(
        [
            tuple(points[int(triangle.attrib[key])] for key in ("v1", "v2", "v3"))
            for triangle in root.iter(f"{space}triangle")
        ]
    )


def measure(triangles: Any) -> tuple[Size, float]:
    """Size and volume of a mesh, computed here and not by SolidCraft."""
    x, y, z = (
        max(p[axis] for t in triangles for p in t) - min(p[axis] for t in triangles for p in t)
        for axis in range(3)
    )
    volume = sum(
        a[0] * (b[1] * c[2] - b[2] * c[1])
        - a[1] * (b[0] * c[2] - b[2] * c[0])
        + a[2] * (b[0] * c[1] - b[1] * c[0])
        for a, b, c in triangles
    )
    return (x, y, z), volume / 6


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    shutil.copy(REPOSITORY / ".gitignore", root)
    assert run(root, "new", NAME).returncode == 0
    folder = root / "projects" / NAME
    (folder / "specs.toml").write_text(specs.confirm(SPECS, date(2026, 1, 2)), encoding="utf-8")
    (folder / "checks.toml").write_text(CHECKS, encoding="utf-8")
    save_model(
        folder,
        PLATE,
        ("solid.cylinder", {**PIN, "operation": "join"}),
        ("solid.cylinder", {**PIN, "radius": 3, "operation": "cut"}),
    )
    return folder


def test_verified_model_is_exported_with_its_dimensions_in_millimetres(project: Path) -> None:
    root = project.parent.parent
    assert run(root, "verify", NAME).returncode == 0
    refused = run(root, "export", NAME)
    assert refused.returncode == 1
    assert "verifica non superata" in refused.stderr
    assert exported(project) == []
    assert run(root, "review-renders", NAME, "--passed", "--reason", "ok").returncode == 0

    result = run(root, "export", NAME)

    assert result.returncode == 0, result.stderr
    assert exported(project) == FILES
    assert f"exports/{NAME}.stl (Body1: 60 x 30 x 20 mm" in result.stdout
    [body] = solidcraft.Geometry(project / "model.sc").bodies
    for size, volume in (
        read_stl(project / f"exports/{NAME}.stl"),
        read_3mf(project / f"exports/{NAME}.3mf"),
    ):
        assert size == pytest.approx((60, 30, 20), abs=0.01)
        assert volume == pytest.approx(body.volume, rel=0.001)
    step = project / f"exports/{NAME}.step"
    assert re.search(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.", step.read_text())
    [read_back] = solidcraft.Geometry(step).bodies
    assert read_back.maximum == pytest.approx((60, 30, 20), abs=0.01)
    assert read_back.volume == pytest.approx(body.volume, rel=0.001)


def test_export_is_refused_with_the_reason_and_says_that_old_files_are_old(project: Path) -> None:
    root = project.parent.parent
    missing = run(root, "export", NAME)
    assert missing.returncode == 1
    assert "da verificare" in missing.stderr
    assert "export precedente" not in missing.stderr

    mark_verified(project)
    assert run(root, "export", NAME).returncode == 0
    save_model(project, PLATE)
    stale = run(root, "export", NAME)
    assert stale.returncode == 1
    assert "modificato dopo la verifica" in stale.stderr
    assert "export precedente" in stale.stderr

    (project / "model.sc").unlink()
    assert "manca il modello" in run(root, "export", NAME).stderr


def test_every_body_has_its_files_and_those_of_the_previous_model_are_removed(
    project: Path,
) -> None:
    root = project.parent.parent
    mark_verified(project)
    assert run(root, "export", NAME).returncode == 0
    (project / "exports/altro.stl").write_text("del maker")
    apart = {**PIN, "base": [100, 15, 0], "operation": "new"}
    save_model(project, PLATE, ("solid.cylinder", apart))
    mark_verified(project)

    result = run(root, "export", NAME)

    assert result.returncode == 0, result.stderr
    stems = [f"{NAME}-body1", f"{NAME}-body2"]
    names = [f"{stem}.{extension}" for stem in stems for extension in exports.FORMATS]
    assert exported(project) == sorted([*names, "altro.stl"])
    assert read_stl(project / f"exports/{stems[0]}.stl")[0] == pytest.approx((60, 30, 4), abs=0.01)
    size, volume = read_3mf(project / f"exports/{stems[1]}.3mf")
    assert size == pytest.approx((20, 20, 20), abs=0.01)
    assert volume == pytest.approx(3.14159265 * 100 * 20, rel=0.001)


def test_files_that_do_not_match_the_model_are_not_published(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mark_verified(project)
    exports.export_project(project)
    export_body = solidcraft.export_body

    def coarse(source: Path, body: str, file: Path, chord: float | None) -> None:
        export_body(source, body, file, chord and 2.0)

    monkeypatch.setattr(solidcraft, "export_body", coarse)

    with pytest.raises(Agent3dError, match="non corrispondono al modello") as error:
        exports.export_project(project)

    assert f"{NAME}.stl: volume" in str(error.value)
    assert f"{NAME}.step" not in str(error.value)
    assert exported(project) == []


def test_model_saved_during_the_export_is_not_published(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mark_verified(project)
    export_body = solidcraft.export_body

    def change(source: Path, body: str, file: Path, chord: float | None) -> None:
        export_body(source, body, file, chord)
        if file.suffix == ".step":
            save_model(project, PLATE)

    monkeypatch.setattr(solidcraft, "export_body", change)

    with pytest.raises(Agent3dError, match="modificato dopo la verifica"):
        exports.export_project(project)
    assert exported(project) == []


def test_export_never_follows_a_link_out_of_the_project(project: Path, tmp_path: Path) -> None:
    mark_verified(project)
    outside = tmp_path / "outside"
    outside.mkdir()
    shutil.rmtree(project / "exports")
    (project / "exports").symlink_to(outside)

    result = run(project.parent.parent, "export", NAME)

    assert result.returncode == 1
    assert "collegamento" in result.stderr
    assert list(outside.iterdir()) == []


def test_exports_are_ignored_by_git_and_regenerated_from_a_clean_clone(
    project: Path, tmp_path: Path
) -> None:
    root = project.parent.parent
    git = ["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid"]
    mark_verified(project)
    assert run(root, "export", NAME).returncode == 0
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "test"]):
        subprocess.run([*git, *args], cwd=root, check=True, capture_output=True)
    tracked = subprocess.run(
        [*git, "ls-files", "projects"], cwd=root, check=True, capture_output=True, text=True
    ).stdout
    assert f"projects/{NAME}/exports/.gitkeep" in tracked
    assert not re.search(r"\.(stl|3mf|step)$", tracked, re.MULTILINE)
    clone = tmp_path.resolve() / "clone"
    subprocess.run([*git, "clone", "-q", str(root), str(clone)], check=True, capture_output=True)
    copy = clone / "projects" / NAME
    assert exported(copy) == []

    result = run(clone, "export", NAME)

    assert result.returncode == 0, result.stderr
    assert exported(copy) == FILES
    for name in FILES:
        [original] = solidcraft.Geometry(project / "exports" / name).bodies
        [regenerated] = solidcraft.Geometry(copy / "exports" / name).bodies
        assert regenerated.maximum == pytest.approx(original.maximum, abs=0.01)
        assert regenerated.volume == pytest.approx(original.volume, rel=0.001)
