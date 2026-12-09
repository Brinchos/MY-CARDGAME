"""Heroes: the player characters whose hitpoints decide who wins."""

from dataclasses import dataclass

MAX_HERO_HITPOINTS = 20


@dataclass(kw_only=True)
class Hero:
    """A player's hero. The game is lost when its hitpoints reach 0.

    Only the damage taken is stored; hitpoints are calculated from it,
    just like health on a Minion.
    """

    name: str
    damage_taken: int = 0

    def __post_init__(self) -> None:
        """Validate the values right after the dataclass __init__ has run."""
        if not self.name:
            raise ValueError("Hero name must not be empty")

    @property
    def hitpoints(self) -> int:
        """Remaining hitpoints: max hitpoints minus the damage taken."""
        return MAX_HERO_HITPOINTS - self.damage_taken

    @property
    def is_dead(self) -> bool:
        """True when the hero has 0 hitpoints or less, which ends the game."""
        return self.hitpoints <= 0

    def take_damage(self, amount: int) -> None:
        """Deal `amount` damage to this hero."""
        if amount < 0:
            raise ValueError(f"Damage must not be negative, got {amount}")
        self.damage_taken += amount

    def heal(self, amount: int) -> None:
        """Restore `amount` hitpoints, but never above MAX_HERO_HITPOINTS."""
        if amount < 0:
            raise ValueError(f"Heal must not be negative, got {amount}")
        # Damage can't go below 0, so hitpoints can't go above the max
        self.damage_taken = max(0, self.damage_taken - amount)
