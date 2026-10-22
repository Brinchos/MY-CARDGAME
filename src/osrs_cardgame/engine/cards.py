"""Card definitions: the immutable values printed on a card."""

from dataclasses import dataclass

MAX_COST = 10


@dataclass(frozen=True, kw_only=True)
class Card:
    """Base class for all cards.

    A card is a template and never changes during a game. Damage taken by a
    minion on the board is tracked elsewhere, not on the card itself.
    """

    name: str
    cost: int

    def __post_init__(self) -> None:
        """Validate the values right after the dataclass __init__ has run."""
        if not self.name:
            raise ValueError("Card name must not be empty")
        if not 0 <= self.cost <= MAX_COST:
            raise ValueError(f"Cost must be between 0 and {MAX_COST}, got {self.cost}")


@dataclass(frozen=True, kw_only=True)
class MinionCard(Card):
    """A card that puts a minion on the board when played."""

    attack: int
    health: int

    def __post_init__(self) -> None:
        """Validate the base card values first, then the minion-specific ones."""
        super().__post_init__()
        if self.attack < 0:
            raise ValueError(f"Attack must not be negative, got {self.attack}")
        if self.health < 1:
            raise ValueError(f"Health must be at least 1, got {self.health}")
