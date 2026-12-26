import pytest

from agent_3d_designer.active_project import check_folder_name
from agent_3d_designer.errors import Agent3dError


def test_plain_folder_name_is_accepted() -> None:
    assert check_folder_name("staffa-mensola") == "staffa-mensola"


@pytest.mark.parametrize("name", ["", ".", "..", "../src", "/tmp", "a/b", "a\\b", "a\nb"])
def test_anything_but_a_folder_name_is_refused(name: str) -> None:
    with pytest.raises(Agent3dError, match="Nome di progetto non valido"):
        check_folder_name(name)
