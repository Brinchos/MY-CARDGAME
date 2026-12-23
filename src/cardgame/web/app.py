"""The web server: a JSON API around Game, plus the static frontend files."""

import random
import threading
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from cardgame.ai import choose_action
from cardgame.console.render import format_action
from cardgame.engine.actions import Action, Attack, EndTurn, Play
from cardgame.engine.game import Game, new_game
from cardgame.engine.player import IllegalPlayError
from cardgame.web.views import Json, game_view

STATIC_DIR = Path(__file__).parent / "static"
# Optional local images (gitignored). The game works without them.
ASSETS_DIR = Path(__file__).parents[3] / "assets"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
HOST = "127.0.0.1"
PORT = 8000


class NewGameRequest(BaseModel):
    """Body of POST /api/new-game."""

    vs_ai: bool = True


class ActionRequest(BaseModel):
    """Body of POST /api/action, e.g. {"type": "attack", "attacker_index": 0}."""

    type: Literal["play", "attack", "end_turn"]
    hand_index: int = 0
    attacker_index: int = 0
    target_index: int | None = None

    def to_action(self) -> Action:
        """Turn the JSON request into one of the engine's Action objects."""
        match self.type:
            case "play":
                return Play(hand_index=self.hand_index, target_index=self.target_index)
            case "attack":
                return Attack(
                    attacker_index=self.attacker_index, target_index=self.target_index
                )
            case "end_turn":
                return EndTurn()


@dataclass(kw_only=True)
class Session:
    """The one game running on this local server."""

    game: Game
    ai_index: int | None

    @property
    def viewer_index(self) -> int:
        """Whose view the browser shows: the human vs the AI, else whoever's turn."""
        if self.ai_index is not None:
            return 1 - self.ai_index
        return self.game.current_index

    def view(self) -> Json:
        """The current game state for the browser."""
        return game_view(self.game, self.viewer_index) | {
            "vs_ai": self.ai_index is not None
        }

    def run_ai(self) -> list[Json]:
        """Let the AI play until its turn ends. Returns one step per AI action.

        Each step has a description and the state right after it, so the browser
        can replay the AI's turn slowly.
        """
        steps: list[Json] = []
        while not self.game.is_over and self.game.current_index == self.ai_index:
            action = choose_action(self.game)
            text = format_action(action, self.game)
            self.game.perform(action)
            steps.append({"text": text, "state": self.view()})
        return steps


def create_app(rng: random.Random | None = None) -> FastAPI:
    """Build the FastAPI app. Tests pass a seeded `rng` to get the same game."""
    app = FastAPI(title="Cardgame")
    game_rng = rng or random.Random()
    session = Session(game=new_game(game_rng), ai_index=1)

    @app.post("/api/new-game")
    def start_new_game(request: NewGameRequest) -> Json:
        """Throw away the current game and start a fresh one."""
        nonlocal session
        session = Session(
            game=new_game(game_rng), ai_index=1 if request.vs_ai else None
        )
        return session.view() | {"after_action": session.view(), "ai_steps": []}

    @app.get("/api/state")
    def get_state() -> Json:
        """The current game, as seen by the browser's player."""
        return session.view()

    @app.post("/api/action")
    def perform_action(request: ActionRequest) -> Json:
        """Do one action for the current player, then let the AI take its turn."""
        try:
            session.game.perform(request.to_action())
        except (IllegalPlayError, IndexError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from None
        after_action = session.view()
        ai_steps = session.run_ai()
        return session.view() | {"after_action": after_action, "ai_steps": ai_steps}

    @app.get("/api/images")
    def card_images() -> dict[str, str]:
        """Map card slugs (e.g. 'hill_giant') to local images in assets/cards/."""
        cards_dir = ASSETS_DIR / "cards"
        if not cards_dir.is_dir():
            return {}
        return {
            path.stem: f"/assets/cards/{path.name}"
            for path in sorted(cards_dir.iterdir())
            if path.suffix.lower() in IMAGE_SUFFIXES
        }

    @app.get("/")
    def index() -> FileResponse:
        """The single page of the frontend."""
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    if ASSETS_DIR.is_dir():
        app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")
    return app


def main() -> None:
    """Start the server and open the game in the browser."""
    url = f"http://{HOST}:{PORT}"
    print(f"Cardgame is running at {url} - press Ctrl+C to stop")
    # Open the browser a moment later, when the server is ready
    threading.Timer(1.0, webbrowser.open, args=[url]).start()
    uvicorn.run(create_app(), host=HOST, port=PORT, log_level="warning")
