"""Smoke test: checks that the package can be imported and the entry point runs."""

import io

import pytest

from cardgame.__main__ import main


def test_main_runs(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Pretend the player answers "no AI" and then types "quit" straight away
    monkeypatch.setattr("sys.stdin", io.StringIO("n\nquit\n"))

    main()

    output = capsys.readouterr().out
    assert "New Cardgame" in output
    assert "Bye!" in output
