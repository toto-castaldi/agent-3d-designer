import pytest

from agent_3d_designer import cli, solidcraft
from agent_3d_designer.errors import Agent3dError


def test_check_cad_reports_the_supported_version(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(solidcraft, "check_version", lambda: "0.73.0")

    assert cli.main(["check-cad"]) == 0
    assert "SolidCraft 0.73.0" in capsys.readouterr().out


def test_expected_errors_go_to_stderr_with_a_failure_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail() -> str:
        raise Agent3dError("SolidCraft non trovato")

    monkeypatch.setattr(solidcraft, "check_version", fail)

    assert cli.main(["check-cad"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Errore: SolidCraft non trovato\n"
