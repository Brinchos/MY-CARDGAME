"""Tests for players."""

from osrs_cardgame.engine.cards import Card, MinionCard
from osrs_cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from osrs_cardgame.engine.minion import Minion
from osrs_cardgame.engine.player import (
    FATIGUE_DAMAGE,
    MAX_HAND_SIZE,
    MAX_PRAYER,
    Player,
)

GOBLIN = MinionCard(name="Goblin", cost=1, attack=1, health=2)
HILL_GIANT = MinionCard(name="Hill Giant", cost=4, attack=3, health=5)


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
