from pathlib import Path

import pytest

from agent_3d_designer.active_project import (
    ACTIVE_PROJECT_FILE,
    get_active_project,
    set_active_project,
)
from agent_3d_designer.errors import Agent3dError
from agent_3d_designer.projects import find_repository

pytestmark = pytest.mark.integration


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / "copy"
    (root / "projects" / "staffa").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "agent-3d-designer"\n')
    return root


def test_active_project_is_remembered_and_can_change(repository: Path) -> None:
    (repository / "projects" / "gancio").mkdir()

    set_active_project(repository, "staffa")
    assert get_active_project(repository) == repository / "projects" / "staffa"

    set_active_project(repository, "gancio")
    assert get_active_project(repository) == repository / "projects" / "gancio"


def test_missing_project_leaves_the_active_one_unchanged(repository: Path) -> None:
    set_active_project(repository, "staffa")

    with pytest.raises(Agent3dError, match="non esiste"):
        set_active_project(repository, "assente")

    assert get_active_project(repository).name == "staffa"


def test_no_active_project_explains_how_to_set_it(repository: Path) -> None:
    with pytest.raises(Agent3dError, match="agent-3d use"):
        get_active_project(repository)


def test_deleted_active_project_is_reported(repository: Path) -> None:
    set_active_project(repository, "staffa")
    (repository / "projects" / "staffa").rmdir()

    with pytest.raises(Agent3dError, match="non esiste"):
        get_active_project(repository)


def test_file_edited_by_hand_cannot_point_outside_projects(repository: Path) -> None:
    (repository / ACTIVE_PROJECT_FILE).write_text("..\n")

    with pytest.raises(Agent3dError, match="non valido"):
        get_active_project(repository)


def test_link_to_another_folder_cannot_be_active(repository: Path, tmp_path: Path) -> None:
    (repository / "projects" / "link").symlink_to(tmp_path)

    with pytest.raises(Agent3dError, match="collegamento"):
        set_active_project(repository, "link")


def test_root_is_found_from_a_subfolder_only_inside_the_repository(repository: Path) -> None:
    assert find_repository(repository / "projects" / "staffa") == repository

    with pytest.raises(Agent3dError, match="non è dentro una copia"):
        find_repository(repository.parent)
