"""Smoke test: checks that the package can be imported and the entry point runs."""

import pytest

from osrs_cardgame.__main__ import main


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    assert "OSRS Cardgame" in capsys.readouterr().out
