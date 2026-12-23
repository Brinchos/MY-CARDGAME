"""The web server: a JSON API around Game, plus the static frontend files."""

import random
import threading
import webbrowser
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
from cardgame.engine.game import new_game
from cardgame.engine.player import IllegalPlayError
from cardgame.web.views import Json, game_view

STATIC_DIR = Path(__file__).parent / "static"
# Optional local images (gitignored). The game works without them.
# This file is src/cardgame/web/app.py, so the repo root is 4 folders up.
REPO_ROOT = Path(__file__).parent.parent.parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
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


class Session:
    """The one game running on this local server."""

    def __init__(self, rng: random.Random) -> None:
        """Remember the random generator and start a first game against the AI."""
        self.rng = rng
        self.game = new_game(rng)
        self.ai_index: int | None = 1

    def start_new_game(self, vs_ai: bool) -> None:
        """Throw away the current game and start a fresh one."""
        self.game = new_game(self.rng)
        if vs_ai:
            self.ai_index = 1
        else:
            self.ai_index = None

    @property
    def viewer_index(self) -> int:
        """Whose view the browser shows: the human vs the AI, else whoever's turn."""
        if self.ai_index is not None:
            return 1 - self.ai_index
        return self.game.current_index

    def view(self) -> Json:
        """The current game state for the browser."""
        view = game_view(self.game, self.viewer_index)
        view["vs_ai"] = self.ai_index is not None
        return view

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
    if rng is None:
        rng = random.Random()
    app = FastAPI(title="Cardgame")
    session = Session(rng)

    # The route functions below are defined inside create_app, so each app
    # (one per test) gets its own `session`.

    @app.post("/api/new-game")
    def start_new_game(request: NewGameRequest) -> Json:
        """Throw away the current game and start a fresh one."""
        session.start_new_game(request.vs_ai)
        response = session.view()
        response["after_action"] = session.view()
        response["ai_steps"] = []
        return response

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
            # 400 Bad Request: the browser shows the message to the player.
            # "from error" keeps the original error attached, for debugging.
            raise HTTPException(status_code=400, detail=str(error)) from error

        after_action = session.view()
        ai_steps = session.run_ai()

        response = session.view()
        response["after_action"] = after_action
        response["ai_steps"] = ai_steps
        return response

    @app.get("/api/images")
    def card_images() -> dict[str, str]:
        """Map card slugs (e.g. 'hill_giant') to local images in assets/cards/."""
        images: dict[str, str] = {}
        cards_dir = ASSETS_DIR / "cards"
        if not cards_dir.is_dir():
            return images
        for path in sorted(cards_dir.iterdir()):
            if path.suffix.lower() in IMAGE_SUFFIXES:
                images[path.stem] = f"/assets/cards/{path.name}"
        return images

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
