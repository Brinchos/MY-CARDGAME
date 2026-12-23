"""Minions on the board: a MinionCard plus the state that changes during a game."""

from dataclasses import dataclass

from cardgame.engine.cards import MinionCard
from cardgame.engine.powers import Guard


@dataclass(kw_only=True)
class Minion:
    """A minion that has been played and is now on the board.

    The card holds the printed values, while this object tracks what changes:
    damage taken and whether the minion may attack this turn.
    """

    card: MinionCard
    damage_taken: int = 0
    can_attack: bool = False  # False on the turn it is played (summoning sickness)

    @property
    def name(self) -> str:
        """The name printed on the card."""
        return self.card.name

    @property
    def attack(self) -> int:
        """How much damage this minion deals when it fights."""
        return self.card.attack

    @property
    def health(self) -> int:
        """Remaining hitpoints: the card's health minus the damage taken."""
        return self.card.health - self.damage_taken

    @property
    def has_guard(self) -> bool:
        """True if the card has the Guard special power."""
        for power in self.card.special_powers:
            if isinstance(power, Guard):
                return True
        return False

    @property
    def is_dead(self) -> bool:
        """True when the minion has 0 hitpoints or less and must leave the board."""
        return self.health <= 0

    def take_damage(self, amount: int) -> None:
        """Deal `amount` damage to this minion. Damage stays between turns."""
        if amount < 0:
            raise ValueError(f"Damage must not be negative, got {amount}")
        self.damage_taken += amount
