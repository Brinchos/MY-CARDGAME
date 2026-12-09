"""Smoke test: checks that the package can be imported and the entry point runs."""

import io

import pytest

from osrs_cardgame.__main__ import main


def test_main_runs(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Pretend the player types "quit" straight away
    monkeypatch.setattr("sys.stdin", io.StringIO("quit\n"))

    main()

    output = capsys.readouterr().out
    assert "New Cardgame" in output
    assert "Bye!" in output
