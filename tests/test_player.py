"""Tests for players."""

import pytest

from osrs_cardgame.engine.cards import Card, MinionCard, SpellCard
from osrs_cardgame.engine.effects import DealDamage, Heal
from osrs_cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from osrs_cardgame.engine.minion import Minion
from osrs_cardgame.engine.player import (
    FATIGUE_DAMAGE,
    MAX_BOARD_SIZE,
    MAX_HAND_SIZE,
    MAX_PRAYER,
    IllegalPlayError,
    Player,
)

GOBLIN = MinionCard(name="Goblin", cost=1, attack=1, health=2)
HILL_GIANT = MinionCard(name="Hill Giant", cost=4, attack=3, health=5)
WIND_STRIKE = SpellCard(name="Wind Strike", cost=1, effect=DealDamage(amount=2))
SHARK = SpellCard(name="Shark", cost=2, effect=Heal(amount=5))


def make_player(deck: list[Card]) -> Player:
    """Create a player with a fresh hero and the given deck."""
    return Player(hero=Hero(name="Zezima"), deck=deck)


def test_new_player_starts_empty() -> None:
    player = make_player([GOBLIN])

    assert player.hand == []
    assert player.board == []
    assert player.max_prayer == 0
    assert player.prayer == 0


def test_players_do_not_share_hands() -> None:
    first = make_player([])
    second = make_player([])

    first.hand.append(GOBLIN)

    assert second.hand == []


def test_draw_card_moves_top_card_from_deck_to_hand() -> None:
    player = make_player([GOBLIN, HILL_GIANT])

    player.draw_card()

    assert player.hand == [HILL_GIANT]
    assert player.deck == [GOBLIN]


def test_draw_from_empty_deck_deals_fatigue_damage() -> None:
    player = make_player([])

    player.draw_card()

    assert player.hand == []
    assert player.hero.hitpoints == MAX_HERO_HITPOINTS - FATIGUE_DAMAGE


def test_draw_with_full_hand_discards_the_card() -> None:
    player = make_player([HILL_GIANT])
    player.hand = [GOBLIN] * MAX_HAND_SIZE

    player.draw_card()

    assert player.hand == [GOBLIN] * MAX_HAND_SIZE
    assert player.deck == []


def test_max_prayer_and_prayer_should_be_1_at_turn_1() -> None:
    player = make_player([])

    player.start_turn()

    assert player.max_prayer == 1
    assert player.prayer == 1


def test_max_prayer_cant_go_above_10() -> None:
    player = make_player([])

    player.max_prayer = MAX_PRAYER

    player.start_turn()

    assert player.max_prayer == MAX_PRAYER
    assert player.prayer == MAX_PRAYER


def test_prayer_refills() -> None:
    player = make_player([])

    player.max_prayer = 4
    player.prayer = 0

    player.start_turn()

    assert player.max_prayer == 5
    assert player.prayer == 5


def test_player_draws_card_at_turn_start() -> None:
    player = make_player([HILL_GIANT])

    player.start_turn()

    assert len(player.deck) == 0
    assert len(player.hand) == 1


def test_minions_can_attack_after_turn_start() -> None:
    player = make_player([])
    player.board = [Minion(card=GOBLIN)]

    player.start_turn()

    assert player.board[0].can_attack


def make_player_with_hand(hand: list[Card], prayer: int) -> Player:
    """Create a player holding `hand` with `prayer` prayer points to spend."""
    player = make_player([])
    player.hand = hand
    player.max_prayer = prayer
    player.prayer = prayer
    return player


def test_play_minion_puts_it_on_the_board() -> None:
    player = make_player_with_hand([GOBLIN], prayer=1)

    player.play_card(0)

    assert player.hand == []
    assert len(player.board) == 1
    assert player.board[0].card == GOBLIN


def test_played_minion_cannot_attack_this_turn() -> None:
    player = make_player_with_hand([GOBLIN], prayer=1)

    player.play_card(0)

    assert player.board[0].can_attack is False


def test_play_card_pays_its_cost() -> None:
    player = make_player_with_hand([HILL_GIANT], prayer=6)

    player.play_card(0)

    assert player.prayer == 2


def test_play_card_removes_only_that_card_from_hand() -> None:
    player = make_player_with_hand([HILL_GIANT, GOBLIN, SHARK], prayer=10)

    player.play_card(1)

    assert player.hand == [HILL_GIANT, SHARK]


def test_cannot_play_card_without_enough_prayer() -> None:
    player = make_player_with_hand([HILL_GIANT], prayer=3)

    with pytest.raises(IllegalPlayError):
        player.play_card(0)

    assert player.hand == [HILL_GIANT]
    assert player.board == []
    assert player.prayer == 3


@pytest.mark.parametrize("index", [-1, 1])
def test_cannot_play_card_outside_the_hand(index: int) -> None:
    player = make_player_with_hand([GOBLIN], prayer=1)

    with pytest.raises(IllegalPlayError):
        player.play_card(index)


def test_cannot_play_minion_on_full_board() -> None:
    player = make_player_with_hand([GOBLIN], prayer=1)
    player.board = [Minion(card=GOBLIN) for _ in range(MAX_BOARD_SIZE)]

    with pytest.raises(IllegalPlayError):
        player.play_card(0)

    assert player.hand == [GOBLIN]
    assert len(player.board) == MAX_BOARD_SIZE
    assert player.prayer == 1


def test_wind_strike_damages_the_target() -> None:
    player = make_player_with_hand([WIND_STRIKE], prayer=1)
    enemy_hero = Hero(name="Wise Old Man")

    player.play_card(0, target=enemy_hero)

    assert enemy_hero.hitpoints == MAX_HERO_HITPOINTS - 2
    assert player.hand == []
    assert player.prayer == 0


def test_wind_strike_without_target_is_not_allowed() -> None:
    player = make_player_with_hand([WIND_STRIKE], prayer=1)

    with pytest.raises(IllegalPlayError):
        player.play_card(0)

    assert player.hand == [WIND_STRIKE]
    assert player.prayer == 1


def test_shark_heals_own_hero() -> None:
    player = make_player_with_hand([SHARK], prayer=2)

    player.hero.take_damage(10)

    player.play_card(0)

    assert player.hero.hitpoints == MAX_HERO_HITPOINTS - 5
    assert player.hand == []
    assert player.prayer == 0


def test_shark_cannot_heal_own_hero_above_max_hitpoints() -> None:
    player = make_player_with_hand([SHARK], prayer=2)

    player.hero.take_damage(2)

    player.play_card(0)

    assert player.hero.hitpoints == MAX_HERO_HITPOINTS
    assert player.hand == []
    assert player.prayer == 0


def test_minion_with_zero_health_is_removed() -> None:
    player = make_player([])

    goblin = Minion(card=GOBLIN)
    goblin2 = Minion(card=GOBLIN)
    giant = Minion(card=HILL_GIANT)

    player.board = [goblin, goblin2, giant]

    player.board[0].take_damage(2)

    player.remove_dead_minions()

    assert player.board == [goblin2, giant]


def test_two_minions_with_zero_health_is_removed() -> None:
    player = make_player([])

    goblin = Minion(card=GOBLIN)
    goblin2 = Minion(card=GOBLIN)
    giant = Minion(card=HILL_GIANT)

    player.board = [goblin, goblin2, giant]

    player.board[0].take_damage(2)
    player.board[1].take_damage(2)

    player.remove_dead_minions()

    assert player.board == [giant]
