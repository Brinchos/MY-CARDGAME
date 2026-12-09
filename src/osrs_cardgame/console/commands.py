"""Commands: turning what the player types into an action for the game."""

from dataclasses import dataclass


class CommandError(Exception):
    """Raised when the typed text is not a valid command."""


@dataclass(frozen=True, kw_only=True)
class Play:
    """Play a card from the hand, optionally aimed at an enemy minion."""

    hand_index: int
    target_index: int | None = None


@dataclass(frozen=True, kw_only=True)
class Attack:
    """Attack with a minion; no target index means the enemy hero."""

    attacker_index: int
    target_index: int | None = None


@dataclass(frozen=True)
class EndTurn:
    """End the current player's turn."""


@dataclass(frozen=True)
class Quit:
    """Stop the game."""


@dataclass(frozen=True)
class Help:
    """Show the help-text again"""


type Command = Play | Attack | EndTurn | Help | Quit


def parse_command(text: str) -> Command:
    """Turn a line like 'attack 0 1' into a Command, or raise CommandError."""
    match text.lower().split():
        case ["play", card]:
            return Play(hand_index=_to_index(card))
        case ["play", card, target]:
            return Play(hand_index=_to_index(card), target_index=_to_index(target))
        case ["attack", attacker]:
            return Attack(attacker_index=_to_index(attacker))
        case ["attack", attacker, target]:
            return Attack(
                attacker_index=_to_index(attacker), target_index=_to_index(target)
            )
        case ["end"]:
            return EndTurn()
        case ["help"]:
            return Help()
        case ["quit"]:
            return Quit()
        case _:
            raise CommandError(f"Unknown command: {text.strip()!r}")


def _to_index(word: str) -> int:
    """Turn a word like '2' into the number 2, or raise CommandError."""
    if not word.isdigit():
        raise CommandError(f"Expected a number, got {word!r}")
    return int(word)
