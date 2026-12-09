"""Entry point, run with `uv run cardgame` or `python -m cardgame`."""

import random

from cardgame.console.loop import run
from cardgame.engine.game import new_game


def main() -> None:
    """Start a new hot-seat game in the terminal."""
    print("New Cardgame")
    run(new_game(random.Random()))


if __name__ == "__main__":
    main()
