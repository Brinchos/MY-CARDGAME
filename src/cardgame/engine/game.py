"""The game: two players taking turns until one hero dies."""

import copy
import random
from dataclasses import dataclass
from typing import assert_never

from cardgame.engine import combat
from cardgame.engine.actions import Action, Attack, EndTurn, Play
from cardgame.engine.decks import build_starter_deck
from cardgame.engine.heroes import Hero
from cardgame.engine.minion import Minion
from cardgame.engine.player import IllegalPlayError, Player

FIRST_PLAYER_START_CARDS = 3
SECOND_PLAYER_START_CARDS = 4


@dataclass(kw_only=True)
class Game:
    """Keeps track of whose turn it is and enforces the rules between the players.

    This is the only object a UI (or AI) should talk to. Every action is checked,
    and dead minions are cleaned up and the winner is found after each one.
    """

    players: tuple[Player, Player]
    current_index: int = 0
    winner: Player | None = None

    @property
    def current_player(self) -> Player:
        """The player whose turn it is."""
        return self.players[self.current_index]

    @property
    def opponent(self) -> Player:
        """The player who is waiting for their turn."""
        return self.players[1 - self.current_index]

    @property
    def is_over(self) -> bool:
        """True once a hero has died."""
        return self.winner is not None

    def start(self) -> None:
        """Draw the starting hands and begin the first player's first turn.

        The decks are expected to be shuffled already.
        """
        first, second = self.players
        for _ in range(FIRST_PLAYER_START_CARDS):
            first.draw_card()
        for _ in range(SECOND_PLAYER_START_CARDS):
            second.draw_card()
        first.start_turn()

    def play_card(self, hand_index: int, target_index: int | None = None) -> None:
        """Let the current player play the card at `hand_index` in their hand.

        `target_index` is only used by spells that need a target: it points into
        the opponent's board, or is None to target the enemy hero.
        """
        self._check_not_over()
        target = self._enemy_target(target_index)
        self.current_player.play_card(hand_index, target)
        self._resolve_deaths()

    def attack(self, attacker_index: int, target_index: int | None = None) -> None:
        """Let one of the current player's minions attack.

        `attacker_index` points into the current player's board. `target_index`
        points into the opponent's board, or is None to attack the enemy hero.
        """
        self._check_not_over()
        attacker = _minion_at(self.current_player.board, attacker_index)
        target = self._enemy_target(target_index)
        self._check_guard(target)
        combat.attack(attacker, target)
        self._resolve_deaths()

    def perform(self, action: Action) -> None:
        """Carry out `action` for the current player."""
        match action:
            case Play(hand_index=hand_index, target_index=target_index):
                self.play_card(hand_index, target_index)
            case Attack(attacker_index=attacker_index, target_index=target_index):
                self.attack(attacker_index, target_index)
            case EndTurn():
                self.end_turn()
            case _:
                assert_never(action)

    def can_perform(self, action: Action) -> bool:
        """True if the rules allow `action` right now. The game itself is not changed.

        The action is tried on a copy of the game, so the rules only live in one place.
        """
        trial = copy.deepcopy(self)
        try:
            trial.perform(action)
        except IllegalPlayError:
            return False
        return True

    def end_turn(self) -> None:
        """Pass the turn to the opponent and start their turn."""
        self._check_not_over()
        self.current_index = 1 - self.current_index
        self.current_player.start_turn()
        # Fatigue damage at turn start can kill a hero
        self._resolve_deaths()

    def _enemy_target(self, target_index: int | None) -> Minion | Hero:
        """Return the enemy minion at `target_index`, or the enemy hero if None."""
        if target_index is None:
            return self.opponent.hero
        return _minion_at(self.opponent.board, target_index)

    def _check_not_over(self) -> None:
        """Raise IllegalPlayError if the game has already been won."""
        if self.is_over:
            raise IllegalPlayError("The game is over")

    def _resolve_deaths(self) -> None:
        """Remove dead minions from both boards and set the winner if a hero died."""
        for player in self.players:
            player.remove_dead_minions()

        first, second = self.players
        if first.hero.is_dead:
            self.winner = second
        elif second.hero.is_dead:
            self.winner = first

    def _check_guard(self, target: Minion | Hero) -> None:
        """Raise IllegalPlayError if the opponent has a Guard minion and `target`
        is not one of them."""
        enemy_has_guard = False
        for minion in self.opponent.board:
            if minion.has_guard:
                enemy_has_guard = True

        target_has_guard = isinstance(target, Minion) and target.has_guard
        if enemy_has_guard and not target_has_guard:
            raise IllegalPlayError("You must attack a minion with Guard first")


def _minion_at(board: list[Minion], index: int) -> Minion:
    """Return the minion at `index` on `board`, or raise IllegalPlayError."""
    if not 0 <= index < len(board):
        raise IllegalPlayError(f"No minion at position {index}")
    return board[index]


def new_game(rng: random.Random) -> Game:
    """Create a new game of two players, each with their own deck and start the game."""
    game = Game(
        players=(
            Player(hero=Hero(name="Tureal"), deck=build_starter_deck(rng)),
            Player(hero=Hero(name="Wise Old Man"), deck=build_starter_deck(rng)),
        )
    )

    game.start()

    return game
