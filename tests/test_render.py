"""Tests for turning the game state into text."""

from cardgame.console.render import (
    format_action,
    format_board,
    format_card,
    format_effect,
    format_minion,
    format_power,
    render_game,
)
from cardgame.engine.actions import Attack, EndTurn, Play
from cardgame.engine.decks import GOBLIN, HILL_GIANT, SHARK, WIND_STRIKE
from cardgame.engine.effects import DealDamage, Heal
from cardgame.engine.game import Game
from cardgame.engine.heroes import Hero
from cardgame.engine.minion import Minion
from cardgame.engine.player import Player
from cardgame.engine.powers import Guard


def make_game() -> Game:
    """Create a game with empty decks, so each test sets up exactly what it needs."""
    return Game(
        players=(
            Player(hero=Hero(name="Zezima"), deck=[]),
            Player(hero=Hero(name="Wise Old Man"), deck=[]),
        )
    )


def test_format_effect() -> None:
    assert format_effect(DealDamage(amount=2)) == "Deal 2 damage"
    assert format_effect(Heal(amount=5)) == "Heal your hero for 5"


def test_format_minion_card() -> None:
    assert format_card(GOBLIN) == "Goblin (1) - Minion 1/2"


def test_format_spell_card() -> None:
    assert format_card(WIND_STRIKE) == "Wind Strike (1) - Deal 2 damage"


def test_format_minion_shows_damage() -> None:
    giant = Minion(card=HILL_GIANT)
    giant.take_damage(2)

    assert format_minion(giant) == "Hill Giant 3/3 [Guard]"


def test_format_minion_marks_minions_that_can_attack() -> None:
    assert format_minion(Minion(card=GOBLIN, can_attack=True)) == "Goblin 1/2*"


def test_format_empty_board() -> None:
    assert format_board([]) == "(empty)"


def test_format_board_shows_positions() -> None:
    board = [Minion(card=GOBLIN), Minion(card=HILL_GIANT)]

    assert format_board(board) == "[0] Goblin 1/2  [1] Hill Giant 3/5 [Guard]"


def test_render_game_shows_both_heroes() -> None:
    text = render_game(make_game())

    assert "Zezima: 20 HP" in text
    assert "Wise Old Man: 20 HP" in text


def test_render_game_shows_own_hand_with_positions() -> None:
    game = make_game()
    game.current_player.hand = [GOBLIN, SHARK]

    text = render_game(game)

    assert "[0] Goblin (1)" in text
    assert "[1] Shark (2)" in text


def test_render_game_hides_enemy_hand() -> None:
    game = make_game()
    game.opponent.hand = [HILL_GIANT]

    text = render_game(game)

    assert "Hill Giant" not in text
    assert "Hand: 1" in text


def test_render_games_shows_who_won() -> None:
    game = make_game()

    game.winner = game.players[1]

    text = render_game(game)

    assert "*** Wise Old Man wins! ***" in text


def test_format_power() -> None:
    assert format_power(Guard()) == "Passive: Guard"


def test_format_minion_card_shows_special_powers() -> None:
    assert format_card(HILL_GIANT) == "Hill Giant (4) - Minion 3/5 - Passive: Guard"


def test_format_action_play_minion() -> None:
    game = make_game()
    game.current_player.hand = [GOBLIN]

    assert format_action(Play(hand_index=0), game) == "Zezima plays Goblin"


def test_format_action_spell_on_minion() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.opponent.board = [Minion(card=GOBLIN)]

    text = format_action(Play(hand_index=0, target_index=0), game)

    assert text == "Zezima casts Wind Strike on Goblin"


def test_format_action_attack_hero() -> None:
    game = make_game()
    game.current_player.board = [Minion(card=HILL_GIANT)]

    text = format_action(Attack(attacker_index=0), game)

    assert text == "Hill Giant attacks Wise Old Man"


def test_format_action_end_turn() -> None:
    assert format_action(EndTurn(), make_game()) == "Zezima ends the turn"
