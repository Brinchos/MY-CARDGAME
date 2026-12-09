"""Tests for the game loop, using a fake keyboard and screen."""

from collections.abc import Callable

from osrs_cardgame.console.loop import run
from osrs_cardgame.engine.decks import GOBLIN, HILL_GIANT
from osrs_cardgame.engine.game import Game
from osrs_cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from osrs_cardgame.engine.minion import Minion
from osrs_cardgame.engine.player import Player


def make_game() -> Game:
    """Create a game where both players have a few Goblins in their deck."""
    return Game(
        players=(
            Player(hero=Hero(name="Zezima"), deck=[GOBLIN] * 5),
            Player(hero=Hero(name="Wise Old Man"), deck=[GOBLIN] * 5),
        )
    )


def fake_keyboard(lines: list[str]) -> Callable[[str], str]:
    """Return a `read` function that types `lines` one at a time, then Ctrl+D."""
    remaining = iter(lines)

    def read(prompt: str) -> str:
        """Ignore the prompt and return the next typed line."""
        try:
            return next(remaining)
        except StopIteration:
            raise EOFError from None

    return read


def play(game: Game, lines: list[str]) -> str:
    """Run the loop with `lines` as input and return everything it wrote."""
    output: list[str] = []
    run(game, read=fake_keyboard(lines), write=output.append)
    return "\n".join(output)


def test_quit_stops_the_game() -> None:
    output = play(make_game(), ["quit"])

    assert output.endswith("Bye!")


def test_end_of_input_stops_the_game() -> None:
    output = play(make_game(), [])

    assert output.endswith("Bye!")


def test_play_command_plays_the_card() -> None:
    game = make_game()
    game.start()

    play(game, ["play 0", "quit"])

    assert len(game.current_player.board) == 1


def test_end_command_passes_the_turn() -> None:
    game = make_game()
    game.start()

    play(game, ["end", "quit"])

    assert game.current_player is game.players[1]


def test_unknown_command_shows_error_and_keeps_going() -> None:
    game = make_game()
    game.start()

    output = play(game, ["dance", "play 0", "quit"])

    assert "!! Unknown command: 'dance'" in output
    assert len(game.current_player.board) == 1


def test_illegal_play_shows_error_and_keeps_going() -> None:
    game = make_game()
    game.start()

    output = play(game, ["attack 0", "quit"])

    assert "!! No minion at position 0" in output


def test_game_ends_when_a_hero_dies() -> None:
    game = make_game()
    game.current_player.board = [Minion(card=HILL_GIANT, can_attack=True)]
    game.opponent.hero.take_damage(MAX_HERO_HITPOINTS - 3)

    output = play(game, ["attack 0"])

    assert game.is_over
    assert "*** Zezima wins! ***" in output
    assert "Bye!" not in output


def test_help_text_is_included_twice_when_help_is_typed() -> None:
    game = make_game()
    game.start()

    output = play(game, ["help", "quit"])

    assert output.count("Commands:") == 2
