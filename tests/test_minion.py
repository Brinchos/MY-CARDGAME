"""Tests for minions on the board."""

import pytest

from cardgame.engine.cards import MinionCard
from cardgame.engine.minion import Minion
from cardgame.engine.powers import Guard


def make_hill_giant() -> Minion:
    """Create a freshly played Hill Giant (3 attack, 5 health) to use in tests."""
    card = MinionCard(name="Hill Giant", cost=4, attack=3, health=5)
    return Minion(card=card)


def test_new_minion_uses_values_from_card() -> None:
    giant = make_hill_giant()

    assert giant.name == "Hill Giant"
    assert giant.attack == 3
    assert giant.health == 5


def test_new_minion_cannot_attack() -> None:
    assert make_hill_giant().can_attack is False


def test_take_damage_lowers_health() -> None:
    giant = make_hill_giant()

    giant.take_damage(2)

    assert giant.health == 3
    assert not giant.is_dead


def test_damage_adds_up() -> None:
    giant = make_hill_giant()

    giant.take_damage(2)
    giant.take_damage(2)

    assert giant.health == 1


def test_minion_dies_when_health_goes_below_zero() -> None:
    giant = make_hill_giant()

    giant.take_damage(7)

    assert giant.health == -2
    assert giant.is_dead


def test_damage_does_not_change_the_card() -> None:
    giant = make_hill_giant()

    giant.take_damage(2)

    assert giant.card.health == 5


def test_negative_damage_is_not_allowed() -> None:
    with pytest.raises(ValueError):
        make_hill_giant().take_damage(-1)


def test_minion_dies_at_exactly_zero_health() -> None:
    giant = make_hill_giant()

    giant.take_damage(5)

    assert giant.health == 0
    assert giant.is_dead


def test_minion_without_guard() -> None:
    assert not make_hill_giant().has_guard


def test_minion_with_guard() -> None:
    card = MinionCard(
        name="Hill Giant", cost=4, attack=3, health=5, special_powers=(Guard(),)
    )

    assert Minion(card=card).has_guard
