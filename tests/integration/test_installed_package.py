import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

import agent_3d_designer

pytestmark = pytest.mark.integration


def test_package_is_importable_outside_the_repository(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-c", "import agent_3d_designer as p; print(p.__version__)"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == version("agent-3d-designer") == agent_3d_designer.__version__
