"""Tests for combat between minions and heroes."""

import pytest

from osrs_cardgame.engine.cards import MinionCard
from osrs_cardgame.engine.combat import attack
from osrs_cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from osrs_cardgame.engine.minion import Minion
from osrs_cardgame.engine.player import IllegalPlayError

GOBLIN = MinionCard(name="Goblin", cost=1, attack=1, health=2)
AL_KHARID_WARRIOR = MinionCard(name="Al Kharid Warrior", cost=2, attack=3, health=2)
HILL_GIANT = MinionCard(name="Hill Giant", cost=4, attack=3, health=5)


def make_ready_minion(card: MinionCard) -> Minion:
    """Create a minion that has been on the board since last turn, so it can attack."""
    return Minion(card=card, can_attack=True)


def test_minions_damage_each_other() -> None:
    giant = make_ready_minion(HILL_GIANT)
    goblin = make_ready_minion(GOBLIN)

    attack(giant, goblin)

    assert goblin.health == 2 - 3
    assert giant.health == 5 - 1


def test_both_minions_can_die_in_the_same_fight() -> None:
    warrior = make_ready_minion(AL_KHARID_WARRIOR)
    other_warrior = make_ready_minion(AL_KHARID_WARRIOR)

    attack(warrior, other_warrior)

    assert warrior.is_dead
    assert other_warrior.is_dead


def test_attacking_a_hero_deals_damage() -> None:
    giant = make_ready_minion(HILL_GIANT)
    hero = Hero(name="Wise Old Man")

    attack(giant, hero)

    assert hero.hitpoints == MAX_HERO_HITPOINTS - 3


def test_hero_does_not_hit_back() -> None:
    giant = make_ready_minion(HILL_GIANT)

    attack(giant, Hero(name="Wise Old Man"))

    assert giant.health == 5


def test_minion_can_only_attack_once_per_turn() -> None:
    giant = make_ready_minion(HILL_GIANT)
    hero = Hero(name="Wise Old Man")

    attack(giant, hero)

    with pytest.raises(IllegalPlayError):
        attack(giant, hero)
    assert hero.hitpoints == MAX_HERO_HITPOINTS - 3


def test_newly_played_minion_cannot_attack() -> None:
    goblin = Minion(card=GOBLIN)
    hero = Hero(name="Wise Old Man")

    with pytest.raises(IllegalPlayError):
        attack(goblin, hero)
    assert hero.hitpoints == MAX_HERO_HITPOINTS
