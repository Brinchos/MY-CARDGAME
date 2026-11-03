"""Tests for card effects."""

import pytest

from osrs_cardgame.engine.cards import MinionCard
from osrs_cardgame.engine.effects import DealDamage, Heal
from osrs_cardgame.engine.heroes import Hero
from osrs_cardgame.engine.minion import Minion


def make_goblin() -> Minion:
    """Create a freshly played Goblin (1 attack, 2 health) to use in tests."""
    return Minion(card=MinionCard(name="Goblin", cost=1, attack=1, health=2))


def make_hero() -> Hero:
    """Create a hero"""
    return Hero(name="Wise Old Man")


def test_deal_damage_hits_a_minion() -> None:
    goblin = make_goblin()

    DealDamage(amount=2).apply(goblin)

    assert goblin.is_dead


def test_deal_damage_hits_a_hero() -> None:
    hero = Hero(name="Zezima")

    DealDamage(amount=2).apply(hero)

    assert hero.hitpoints == 18


def test_heal_hitpoints_hero() -> None:
    hero = make_hero()

    hero.take_damage(2)

    Heal(amount=2).apply(hero)

    assert hero.hitpoints == 20


def test_heal_hitpoints_hero_not_above_20() -> None:
    hero = make_hero()

    hero.take_damage(2)

    Heal(amount=5).apply(hero)

    assert hero.hitpoints == 20


@pytest.mark.parametrize("amount", [0, -1])
def test_deal_damage_amount_must_be_positive(amount: int) -> None:
    with pytest.raises(ValueError):
        DealDamage(amount=amount)


@pytest.mark.parametrize("amount", [0, -1])
def test_heal_amount_must_be_positive(amount: int) -> None:
    with pytest.raises(ValueError):
        Heal(amount=amount)
