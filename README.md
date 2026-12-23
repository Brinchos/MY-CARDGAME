# Cardgame

A simplified, Hearthstone-inspired card game in the terminal with an Old School RuneScape theme.
Built as a learning project in Python. See [RULES.md](RULES.md) for the game rules.

> Non-commercial fan project. Not affiliated with or endorsed by Jagex.
> No Jagex assets (images, music) are included in this repository.

## Requirements

- [uv](https://docs.astral.sh/uv/) (installs the right Python version for you)

## Getting started

```sh
uv sync              # create .venv and install dependencies
uv run cardgame      # play in the terminal
uv run cardgame-web  # play in the browser (opens automatically)
```

## Development

```sh
uv run pytest        # run tests
uv run ruff check .  # lint
uv run ruff format . # format code
uv run mypy          # type check
```
