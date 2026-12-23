"""Entry point, run with `uv run cardgame` or `python -m cardgame`."""

import random

from cardgame.console.loop import run
from cardgame.engine.game import new_game


def main() -> None:
    """Start a new game in the terminal, against the AI or hot-seat."""
    print("New Cardgame")
    ai_index: int | None = None
    choice = input("Play against the AI? (y/n) ")
    if choice.strip().lower() == "y":
        ai_index = 1
    run(new_game(random.Random()), ai_index=ai_index)


if __name__ == "__main__":
    main()
