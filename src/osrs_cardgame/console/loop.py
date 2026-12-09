"""The game loop: show the game, read a command, run it, repeat."""

from collections.abc import Callable
from typing import assert_never

from osrs_cardgame.console.commands import (
    Attack,
    CommandError,
    EndTurn,
    Help,
    Play,
    Quit,
    parse_command,
)
from osrs_cardgame.console.render import render_game
from osrs_cardgame.engine.game import Game
from osrs_cardgame.engine.player import IllegalPlayError

HELP = """Commands:
  play <card> [minion]      play a card; spells hit the enemy minion, or the hero
  attack <minion> [minion]  attack an enemy minion, or the enemy hero if left out
  end                       end your turn
  quit                      leave the game"""


def run(
    game: Game,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    """Play `game` until a hero dies or a player quits.

    Input and output are passed in, so tests can use a fake keyboard and screen.
    """
    write(HELP)
    while not game.is_over:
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
                case Play(hand_index=hand_index, target_index=target_index):
                    game.play_card(hand_index, target_index)
                case Attack(attacker_index=attacker_index, target_index=target_index):
                    game.attack(attacker_index, target_index)
                case EndTurn():
                    game.end_turn()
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
