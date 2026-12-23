"""Tests for the simple AI opponent."""

import random

from cardgame.ai import choose_action
from cardgame.engine.actions import Attack, EndTurn, Play
from cardgame.engine.decks import (
    AL_KHARID_WARRIOR,
    GOBLIN,
    HILL_GIANT,
    SHARK,
    WIND_STRIKE,
)
from cardgame.engine.game import Game, new_game
from cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from cardgame.engine.minion import Minion
from cardgame.engine.player import Player


def make_game() -> Game:
    """Create a game with empty hands and boards, and 10 prayer to spend."""
    game = Game(
        players=(
            Player(hero=Hero(name="Bot"), deck=[]),
            Player(hero=Hero(name="Zezima"), deck=[]),
        )
    )
    game.current_player.prayer = 10
    return game


def test_ends_turn_when_there_is_nothing_to_do() -> None:
    assert choose_action(make_game()) == EndTurn()


def test_plays_the_most_expensive_card_it_can_afford() -> None:
    game = make_game()
    game.current_player.hand = [GOBLIN, HILL_GIANT, AL_KHARID_WARRIOR]
    game.current_player.prayer = 3

    assert choose_action(game) == Play(hand_index=2)


def test_does_not_play_cards_it_cannot_afford() -> None:
    game = make_game()
    game.current_player.hand = [HILL_GIANT]
    game.current_player.prayer = 3

    assert choose_action(game) == EndTurn()


def test_wind_strike_kills_a_minion_it_can_kill() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.opponent.board = [Minion(card=HILL_GIANT), Minion(card=GOBLIN)]

    assert choose_action(game) == Play(hand_index=0, target_index=1)


def test_wind_strike_hits_hero_when_it_cannot_kill_anything() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.opponent.board = [Minion(card=HILL_GIANT)]

    assert choose_action(game) == Play(hand_index=0)


def test_does_not_heal_at_full_hitpoints() -> None:
    game = make_game()
    game.current_player.hand = [SHARK]

    assert choose_action(game) == EndTurn()


def test_heals_when_damaged() -> None:
    game = make_game()
    game.current_player.hand = [SHARK]
    game.current_player.hero.take_damage(5)

    assert choose_action(game) == Play(hand_index=0)


def test_attacks_the_enemy_hero() -> None:
    game = make_game()
    game.current_player.board = [Minion(card=GOBLIN, can_attack=True)]

    assert choose_action(game) == Attack(attacker_index=0)


def test_attacks_guard_minion_first() -> None:
    game = make_game()
    game.current_player.board = [Minion(card=GOBLIN, can_attack=True)]
    game.opponent.board = [Minion(card=GOBLIN), Minion(card=HILL_GIANT)]

    assert choose_action(game) == Attack(attacker_index=0, target_index=1)


def test_does_not_attack_with_summoning_sick_minion() -> None:
    game = make_game()
    game.current_player.board = [Minion(card=GOBLIN)]

    assert choose_action(game) == EndTurn()


def test_choosing_does_not_change_the_game() -> None:
    game = make_game()
    game.current_player.hand = [GOBLIN]

    choose_action(game)

    assert game.current_player.hand == [GOBLIN]
    assert game.current_player.board == []


def test_two_ais_can_play_a_whole_game() -> None:
    game = new_game(random.Random(7))

    for _ in range(1000):
        if game.is_over:
            break
        game.perform(choose_action(game))

    assert game.is_over
    assert game.winner is not None
    assert game.winner.hero.hitpoints > 0
    assert game.winner.hero.hitpoints <= MAX_HERO_HITPOINTS
