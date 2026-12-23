"""Tests for parsing typed commands."""

import pytest

from cardgame.console.commands import (
    Command,
    CommandError,
    Help,
    Quit,
    parse_command,
)
from cardgame.engine.actions import Attack, EndTurn, Play


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("play 0", Play(hand_index=0)),
        ("play 2 1", Play(hand_index=2, target_index=1)),
        ("attack 0", Attack(attacker_index=0)),
        ("attack 1 3", Attack(attacker_index=1, target_index=3)),
        ("help", Help()),
        ("end", EndTurn()),
        ("quit", Quit()),
    ],
)
def test_parse_valid_commands(text: str, expected: Command) -> None:
    assert parse_command(text) == expected


def test_parse_ignores_case_and_extra_spaces() -> None:
    assert parse_command("  PLAY   1  ") == Play(hand_index=1)


@pytest.mark.parametrize(
    "text", ["", "dance", "play", "play x", "play -1", "attack 0 1 2", "end now"]
)
def test_parse_invalid_commands(text: str) -> None:
    with pytest.raises(CommandError):
        parse_command(text)
