"""Actions: the moves a player (human or AI) can make on their turn."""

from dataclasses import dataclass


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


type Action = Play | Attack | EndTurn
