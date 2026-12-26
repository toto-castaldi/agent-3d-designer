import re

import agent_3d_designer


def test_version_is_semantic() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", agent_3d_designer.__version__)
