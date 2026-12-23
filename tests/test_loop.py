"""Tests for the game loop, using a fake keyboard and screen."""

from cardgame.console.loop import run
from cardgame.engine.decks import GOBLIN, HILL_GIANT
from cardgame.engine.game import Game
from cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from cardgame.engine.minion import Minion
from cardgame.engine.player import Player


def make_game() -> Game:
    """Create a game where both players have a few Goblins in their deck."""
    return Game(
        players=(
            Player(hero=Hero(name="Zezima"), deck=[GOBLIN] * 5),
            Player(hero=Hero(name="Wise Old Man"), deck=[GOBLIN] * 5),
        )
    )


class FakeKeyboard:
    """Pretends to be a player typing `lines`, one line each time it is asked."""

    def __init__(self, lines: list[str]) -> None:
        """Remember the lines that will be typed, in order."""
        self.lines = list(lines)

    def read(self, prompt: str) -> str:
        """Return the next typed line. With no lines left, act like Ctrl+D."""
        if not self.lines:
            raise EOFError
        return self.lines.pop(0)


class FakeScreen:
    """Collects everything the game prints, so tests can check it."""

    def __init__(self) -> None:
        """Start with nothing printed."""
        self.lines: list[str] = []

    def write(self, text: str) -> None:
        """Remember one printed line."""
        self.lines.append(text)

    def text(self) -> str:
        """Everything printed so far, as one string."""
        return "\n".join(self.lines)


def play(game: Game, lines: list[str], ai_index: int | None = None) -> str:
    """Run the loop with `lines` as input and return everything it printed."""
    keyboard = FakeKeyboard(lines)
    screen = FakeScreen()
    run(game, read=keyboard.read, write=screen.write, ai_index=ai_index)
    return screen.text()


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
    game.opponent.hero.take_damage(MAX_HERO_HITPOINTS - 3)  # leave 3 hitpoints

    output = play(game, ["attack 0"])

    assert game.is_over
    assert "*** Zezima wins! ***" in output
    assert "Bye!" not in output


def test_help_text_is_included_twice_when_help_is_typed() -> None:
    game = make_game()
    game.start()

    output = play(game, ["help", "quit"])

    assert output.count("Commands:") == 2


def test_ai_takes_its_turn() -> None:
    game = make_game()
    game.start()

    output = play(game, ["end", "quit"], ai_index=1)

    assert "AI: Wise Old Man plays Goblin" in output
    assert "AI: Wise Old Man ends the turn" in output
    assert game.current_player is game.players[0]
    assert len(game.players[1].board) == 1


def test_ai_turn_does_not_read_input() -> None:
    game = make_game()
    game.start()
    game.end_turn()  # the AI starts on its own turn

    output = play(game, [], ai_index=1)

    # The AI played its whole turn before the empty keyboard made the human quit
    assert "AI: Wise Old Man ends the turn" in output
    assert output.endswith("Bye!")


def test_ai_can_be_the_first_player() -> None:
    game = make_game()
    game.start()

    play(game, [], ai_index=0)

    assert game.current_player is game.players[1]
