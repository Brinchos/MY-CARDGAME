"""Entry point, run with `uv run osrs-cardgame` or `python -m osrs_cardgame`."""

import random

from osrs_cardgame.console.loop import run
from osrs_cardgame.engine.game import new_game


def main() -> None:
    """Start a new hot-seat game in the terminal."""
    print("New Cardgame")
    run(new_game(random.Random()))


if __name__ == "__main__":
    main()
