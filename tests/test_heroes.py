"""Tests for heroes."""

import pytest

from osrs_cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero


def make_hero() -> Hero:
    """Create a fresh hero with full hitpoints to use in tests."""
    return Hero(name="Zezima")


def test_new_hero_has_full_hitpoints() -> None:
    hero = make_hero()

    assert hero.hitpoints == MAX_HERO_HITPOINTS
    assert not hero.is_dead


def test_hero_name_must_not_be_empty() -> None:
    with pytest.raises(ValueError):
        Hero(name="")


def test_take_damage_lowers_hitpoints() -> None:
    hero = make_hero()

    hero.take_damage(5)

    assert hero.hitpoints == 15


def test_heal_raises_hitpoints() -> None:
    hero = make_hero()
    hero.take_damage(5)

    hero.heal(3)

    assert hero.hitpoints == 18


def test_heal_cannot_go_above_max_hitpoints() -> None:
    hero = make_hero()
    hero.take_damage(2)

    hero.heal(5)

    assert hero.hitpoints == MAX_HERO_HITPOINTS


def test_hero_dies_at_exactly_zero_hitpoints() -> None:
    hero = make_hero()

    hero.take_damage(20)

    assert hero.hitpoints == 0
    assert hero.is_dead


def test_negative_damage_is_not_allowed() -> None:
    with pytest.raises(ValueError):
        make_hero().take_damage(-1)


def test_negative_heal_is_not_allowed() -> None:
    with pytest.raises(ValueError):
        make_hero().heal(-1)
