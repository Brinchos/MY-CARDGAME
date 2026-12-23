"""Tests for card definitions."""

import dataclasses

import pytest

from cardgame.engine.cards import MinionCard, SpellCard
from cardgame.engine.effects import DealDamage, Heal
from cardgame.engine.heroes import Hero
from cardgame.engine.powers import Guard


def make_goblin() -> MinionCard:
    """Create a standard Goblin card to use in tests."""
    return MinionCard(name="Goblin", cost=1, attack=1, health=2)


def test_minion_card_stores_its_values() -> None:
    goblin = make_goblin()

    assert goblin.name == "Goblin"
    assert goblin.cost == 1
    assert goblin.attack == 1
    assert goblin.health == 2


def test_cards_with_same_values_are_equal() -> None:
    assert make_goblin() == make_goblin()


def test_card_is_immutable() -> None:
    goblin = make_goblin()

    with pytest.raises(dataclasses.FrozenInstanceError):
        goblin.attack = 99  # type: ignore[misc]


def test_card_name_must_not_be_empty() -> None:
    with pytest.raises(ValueError):
        MinionCard(name="", cost=1, attack=1, health=1)


@pytest.mark.parametrize("cost", [-1, 11])
def test_card_cost_must_be_within_range(cost: int) -> None:
    with pytest.raises(ValueError):
        MinionCard(name="Goblin", cost=cost, attack=1, health=1)


@pytest.mark.parametrize("cost", [0, 10])
def test_card_cost_boundaries_are_allowed(cost: int) -> None:
    card = MinionCard(name="Goblin", cost=cost, attack=1, health=1)

    assert card.cost == cost


def test_minion_attack_must_not_be_negative() -> None:
    with pytest.raises(ValueError):
        MinionCard(name="Goblin General", cost=1, attack=-1, health=1)


def test_minion_health_must_be_at_least_one() -> None:
    with pytest.raises(ValueError):
        MinionCard(name="Goblin General", cost=1, attack=1, health=0)


def test_minion_attack_can_be_zero() -> None:
    card = MinionCard(name="Goblin General", cost=1, attack=0, health=1)

    assert card.attack == 0


def test_spell_card_stores_its_effect() -> None:
    wind_strike = SpellCard(name="Wind Strike", cost=1, effect=DealDamage(amount=2))

    assert wind_strike.name == "Wind Strike"
    assert wind_strike.effect == DealDamage(amount=2)


def test_spell_card_effect_can_be_applied() -> None:
    shark = SpellCard(name="Shark", cost=2, effect=Heal(amount=5))
    hero = Hero(name="Zezima")
    hero.take_damage(10)

    shark.effect.apply(hero)

    assert hero.hitpoints == 15


def test_spell_card_is_validated_like_other_cards() -> None:
    with pytest.raises(ValueError):
        SpellCard(name="", cost=1, effect=DealDamage(amount=2))


def test_minion_card_has_no_special_powers_by_default() -> None:
    assert make_goblin().special_powers == ()


def test_card_with_special_powers_can_be_a_dict_key() -> None:
    giant = MinionCard(
        name="Hill Giant", cost=4, attack=3, health=5, special_powers=(Guard(),)
    )

    assert {giant: 3}[giant] == 3
