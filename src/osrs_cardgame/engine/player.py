"""Players: everything one player owns during a game."""

from dataclasses import dataclass, field

from osrs_cardgame.engine.cards import Card
from osrs_cardgame.engine.heroes import Hero
from osrs_cardgame.engine.minion import Minion

MAX_HAND_SIZE = 7
MAX_BOARD_SIZE = 5
MAX_PRAYER = 10
FATIGUE_DAMAGE = 2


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
