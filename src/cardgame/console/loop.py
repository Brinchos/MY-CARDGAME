"""The game loop: show the game, read a command, run it, repeat."""

from collections.abc import Callable
from typing import assert_never

from cardgame.ai import choose_action
from cardgame.console.commands import CommandError, Help, Quit, parse_command
from cardgame.console.render import format_action, render_game
from cardgame.engine.actions import Attack, EndTurn, Play
from cardgame.engine.game import Game
from cardgame.engine.player import IllegalPlayError

HELP = """Commands:
  play <card> [minion]      play a card; spells hit the enemy minion, or the hero
  attack <minion> [minion]  attack an enemy minion, or the enemy hero if left out
  end                       end your turn
  quit                      leave the game"""


def run(
    game: Game,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
    ai_index: int | None = None,
) -> None:
    """Play `game` until a hero dies or a player quits.

    Input and output are passed in, so tests can use a fake keyboard and screen.
    `ai_index` is the player (0 or 1) controlled by the AI, or None for hot-seat.
    """
    write(HELP)
    while not game.is_over:
        if game.current_index == ai_index:
            action = choose_action(game)
            write(f"AI: {format_action(action, game)}")
            game.perform(action)
            # Let the AI pick its next action instead of asking for input
            continue
        write("")
        write(render_game(game))
        try:
            command = parse_command(read(f"{game.current_player.hero.name}> "))
        except EOFError:
            # Ctrl+D / Ctrl+Z: treat the end of input like quitting
            command = Quit()
        except CommandError as error:
            write(f"!! {error}")
            continue

        try:
            match command:
                case Play() | Attack() | EndTurn():
                    game.perform(command)
                case Help():
                    write(HELP)
                case Quit():
                    write("Bye!")
                    return
                case _:
                    assert_never(command)
        except IllegalPlayError as error:
            write(f"!! {error}")

    write("")
    write(render_game(game))
