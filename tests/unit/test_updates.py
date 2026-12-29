import json

import pytest

from agent_3d_designer import solidcraft, updates
from agent_3d_designer.errors import Agent3dError


@pytest.mark.parametrize(
    ("candidate", "installed", "expected"),
    [
        ("0.76.0", "0.73.0", True),
        ("0.100.0", "0.99.9", True),
        ("0.73.0", "0.73.0", False),
        ("0.72.9", "0.73.0", False),
        ("0.77.0-nightly.1", "0.73.0", False),
    ],
)
def test_only_a_later_stable_version_is_newer(
    candidate: str, installed: str, expected: bool
) -> None:
    assert updates.is_newer(candidate, installed) is expected


def test_latest_solidcraft_comes_from_the_release_page() -> None:
    page = f"{updates.SOLIDCRAFT_RELEASES}/tag/v0.76.0"

    assert updates.release_version(page) == "0.76.0"


@pytest.mark.parametrize("tag", ["v0.77.0-nightly.20261229.253.1", "latest", "v1"])
def test_unexpected_release_page_is_refused(tag: str) -> None:
    with pytest.raises(Agent3dError, match="non riconosciuta"):
        updates.release_version(f"{updates.SOLIDCRAFT_RELEASES}/tag/{tag}")


def test_checksum_is_that_of_the_exact_file() -> None:
    sums = f"{'a' * 64}  tool-1.tar.gz.sig\n{'b' * 64} *tool-1.tar.gz\n"

    assert updates.published_checksum(sums, "tool-1.tar.gz") == "b" * 64


@pytest.mark.parametrize("sums", ["", f"{'a' * 64}  other.tar.gz", "abc  tool-1.tar.gz"])
def test_missing_or_malformed_checksum_is_refused(sums: str) -> None:
    with pytest.raises(Agent3dError, match="non pubblicata"):
        updates.published_checksum(sums, "tool-1.tar.gz")


def test_blender_series_are_in_numeric_order() -> None:
    page = '<a href="Blender5.9/"> <a href="Blender5.10/"> <a href="BlenderBenchmark2.0/">'

    assert updates.blender_series(page) == ["5.10", "5.9"]


def test_newest_blender_ignores_candidates_and_other_systems() -> None:
    page = "".join(
        f'<a href="blender-{name}.tar.xz">'
        for name in ("5.3.9-linux-x64", "5.3.10-linux-x64", "5.3.11-rc-linux-x64", "5.3.12-macos")
    )

    assert updates.newest_blender(page) == "5.3.10"
    assert updates.newest_blender("<a>") is None


def test_hook_reply_reaches_both_the_maker_and_the_agent() -> None:
    reply = json.loads(updates.claude_hook_output(["Primo.", "Secondo."]))

    assert reply["systemMessage"] == "Primo.\nSecondo."
    assert reply["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert "Secondo." in reply["hookSpecificOutput"]["additionalContext"]


def test_adopted_version_is_accepted() -> None:
    version = solidcraft.check_version(lambda: "solidcraft-cli 0.76.0\n", lambda: ["0.76.0"])

    assert version == "0.76.0"
