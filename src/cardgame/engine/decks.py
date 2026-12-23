"""Decks: the card pool and the fixed starter deck both players use in v1."""

import random

from cardgame.engine.cards import Card, MinionCard, SpellCard
from cardgame.engine.effects import DealDamage, Heal
from cardgame.engine.powers import Guard

GOBLIN = MinionCard(name="Goblin", cost=1, attack=1, health=2)
AL_KHARID_WARRIOR = MinionCard(name="Al Kharid Warrior", cost=2, attack=3, health=2)
# TODO: give Barbarian its On death power once that exists
BARBARIAN = MinionCard(name="Barbarian", cost=3, attack=3, health=2)
HILL_GIANT = MinionCard(
    name="Hill Giant", cost=4, attack=3, health=5, special_powers=(Guard(),)
)
WIND_STRIKE = SpellCard(name="Wind Strike", cost=1, effect=DealDamage(amount=2))
SHARK = SpellCard(name="Shark", cost=2, effect=Heal(amount=5))

# Card -> number of copies. Works as a dict key because frozen dataclasses are hashable.
STARTER_DECK: dict[Card, int] = {
    GOBLIN: 4,
    AL_KHARID_WARRIOR: 4,
    BARBARIAN: 3,
    HILL_GIANT: 3,
    WIND_STRIKE: 3,
    SHARK: 3,
}


def build_starter_deck(rng: random.Random) -> list[Card]:
    """Return a new, shuffled list with every card in STARTER_DECK.

    The random generator is passed in, so tests can use a fixed seed and
    get the same order every time.
    """
    deck: list[Card] = []
    for card, copies in STARTER_DECK.items():
        deck.extend([card] * copies)
    rng.shuffle(deck)
    return deck
