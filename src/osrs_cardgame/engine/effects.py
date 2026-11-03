"""Effects: what a card does when it is played, e.g. dealing damage."""

from dataclasses import dataclass
from typing import Protocol


class Damageable(Protocol):
    """Anything that can take damage, e.g. a Minion or a Hero."""

    def take_damage(self, amount: int) -> None:
        """Deal `amount` damage to this target."""
        ...


@dataclass(frozen=True, kw_only=True)
class DealDamage:
    """Effect that deals a fixed amount of damage to one target."""

    amount: int

    def __post_init__(self) -> None:
        """Validate the values right after the dataclass __init__ has run."""
        if self.amount < 1:
            raise ValueError(f"Damage amount must be at least 1, got {self.amount}")

    def apply(self, target: Damageable) -> None:
        """Deal this effect's damage to `target`."""
        target.take_damage(self.amount)


class Healable(Protocol):
    """Anything that can heal, e.g. a Hero."""

    def heal(self, amount: int) -> None:
        """Heal `amount` of hitpoints to this target."""
        ...


@dataclass(frozen=True, kw_only=True)
class Heal:
    """Effect that heals a fixed amount of hitpoints to one target."""

    amount: int

    def __post_init__(self) -> None:
        """Validate the values right after the dataclass __init__ has run."""
        if self.amount < 1:
            raise ValueError(f"Heal amount must be at least 1, got {self.amount}")

    def apply(self, target: Healable) -> None:
        """Heal this effect's hitpoints to `target`."""
        target.heal(self.amount)


# All effects a card can have. Add new effect classes here.
type Effect = DealDamage | Heal
