"""Players: everything one player owns during a game."""

from dataclasses import dataclass, field

from osrs_cardgame.engine.cards import Card, MinionCard, SpellCard
from osrs_cardgame.engine.effects import Damageable, DealDamage, Heal
from osrs_cardgame.engine.heroes import Hero
from osrs_cardgame.engine.minion import Minion

MAX_HAND_SIZE = 7
MAX_BOARD_SIZE = 5
MAX_PRAYER = 10
FATIGUE_DAMAGE = 2


class IllegalPlayError(Exception):
    """Raised when a player tries to do something the rules don't allow."""


@dataclass(kw_only=True)
class Player:
    """One player's hero, cards, minions and prayer points.

    The deck is a list where the last element is the top card, so drawing
    is a cheap `pop()` from the end.
    """

    hero: Hero
    deck: list[Card]
    hand: list[Card] = field(default_factory=list)
    board: list[Minion] = field(default_factory=list)
    max_prayer: int = 0
    prayer: int = 0

    def draw_card(self) -> None:
        """Draw the top card of the deck into the hand.

        With an empty deck the hero takes fatigue damage instead. With a full
        hand the drawn card is discarded.
        """
        if not self.deck:
            self.hero.take_damage(FATIGUE_DAMAGE)
            return
        card = self.deck.pop()
        if len(self.hand) < MAX_HAND_SIZE:
            self.hand.append(card)

    def start_turn(self) -> None:
        """At the start of a new the player should draw a card,
        have their max prayer increased by 1 (up to MAX_PRAYER),
        refill prayer points and all minions can attack again
        """

        self.draw_card()

        if self.max_prayer < MAX_PRAYER:
            self.max_prayer += 1

        self.prayer = self.max_prayer

        for minion in self.board:
            minion.can_attack = True

    def play_card(self, index: int, target: Damageable | None = None) -> None:
        """Play the card at `index` in the hand and pay its cost in prayer.

        A minion card is put on the board. A spell card applies its effect:
        DealDamage hits `target`, Heal always heals this player's own hero.
        Raises IllegalPlayError, and changes nothing, if the play is not allowed.
        """
        if not 0 <= index < len(self.hand):
            raise IllegalPlayError(f"No card at position {index} in hand")
        card = self.hand[index]
        if card.cost > self.prayer:
            raise IllegalPlayError(
                f"{card.name} costs {card.cost} prayer, but you only have {self.prayer}"
            )

        match card:
            case MinionCard():
                if len(self.board) >= MAX_BOARD_SIZE:
                    raise IllegalPlayError(f"Board is full ({MAX_BOARD_SIZE} minions)")
                self.board.append(Minion(card=card))
            case SpellCard(effect=DealDamage() as effect):
                if target is None:
                    raise IllegalPlayError(f"{card.name} needs a target")
                effect.apply(target)
            case SpellCard(effect=Heal() as effect):
                effect.apply(self.hero)
            case _:
                raise TypeError(f"Unknown card type: {card!r}")

        # Only pay once we know the play was legal
        self.prayer -= card.cost
        self.hand.pop(index)

    def remove_dead_minions(self) -> None:
        """Remove every dead minion from the board"""
        alive: list[Minion] = []

        for minion in self.board:
            if not minion.is_dead:
                alive.append(minion)
        self.board = alive
