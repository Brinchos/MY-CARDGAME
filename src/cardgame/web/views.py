"""Turn the game into dicts that can be sent to the browser as JSON.

Like console/render.py, but the output is data instead of text, so the frontend
decides how it looks. Legal moves are included, so the browser can highlight them.
"""

from typing import Any

from cardgame.console.render import format_effect, format_power
from cardgame.engine.actions import Attack, Play
from cardgame.engine.cards import Card, MinionCard, SpellCard
from cardgame.engine.effects import DealDamage
from cardgame.engine.game import Game
from cardgame.engine.minion import Minion
from cardgame.engine.player import Player
from cardgame.engine.powers import SpecialPower

# A JSON object: text keys and any kind of value
type Json = dict[str, Any]


def card_view(card: Card) -> Json:
    """Everything printed on a card in the hand."""
    view: Json = {"name": card.name, "cost": card.cost, "text": ""}
    if isinstance(card, MinionCard):
        view["kind"] = "minion"
        view["attack"] = card.attack
        view["health"] = card.health
        view["text"] = powers_text(card.special_powers)
    elif isinstance(card, SpellCard):
        view["kind"] = "spell"
        view["text"] = format_effect(card.effect)
    return view


def minion_view(minion: Minion) -> Json:
    """A minion on the board, with its current health."""
    return {
        "kind": "minion",
        "name": minion.name,
        "cost": minion.card.cost,
        "attack": minion.attack,
        "health": minion.health,
        "max_health": minion.card.health,
        "guard": minion.has_guard,
        "can_attack": minion.can_attack,
        "text": powers_text(minion.card.special_powers),
    }


def powers_text(powers: tuple[SpecialPower, ...]) -> str:
    """The card text for a minion's special powers, one power per line."""
    lines: list[str] = []
    for power in powers:
        lines.append(format_power(power))
    return "\n".join(lines)


def hero_view(player: Player) -> Json:
    """A hero and the numbers around it that both players can see."""
    return {
        "name": player.hero.name,
        "hitpoints": player.hero.hitpoints,
        "prayer": player.prayer,
        "max_prayer": player.max_prayer,
        "deck_size": len(player.deck),
        "hand_size": len(player.hand),
    }


def game_view(game: Game, viewer_index: int) -> Json:
    """The game as seen by player `viewer_index`: the enemy hand stays hidden.

    Legal moves are only filled in when it is the viewer's turn.
    """
    me = game.players[viewer_index]
    enemy = game.players[1 - viewer_index]
    my_turn = game.current_index == viewer_index and not game.is_over

    my_hand: list[Json] = []
    for hand_index, card in enumerate(me.hand):
        view = card_view(card)
        if my_turn:
            view["targets"] = _play_targets(game, hand_index)
        else:
            view["targets"] = []
        view["needs_target"] = _needs_target(card)
        my_hand.append(view)

    my_board: list[Json] = []
    for board_index, minion in enumerate(me.board):
        view = minion_view(minion)
        if my_turn:
            view["targets"] = _attack_targets(game, board_index)
        else:
            view["targets"] = []
        my_board.append(view)

    enemy_board: list[Json] = []
    for minion in enemy.board:
        enemy_board.append(minion_view(minion))

    you = hero_view(me)
    you["board"] = my_board
    you["hand"] = my_hand

    enemy_side = hero_view(enemy)
    enemy_side["board"] = enemy_board

    winner = None
    if game.winner is not None:
        winner = game.winner.hero.name

    return {"my_turn": my_turn, "winner": winner, "you": you, "enemy": enemy_side}


def _needs_target(card: Card) -> bool:
    """True for cards where the player must click a target, like Wind Strike."""
    return isinstance(card, SpellCard) and isinstance(card.effect, DealDamage)


def _enemy_target_options(game: Game) -> list[int | None]:
    """Every possible target: None (the enemy hero) and each enemy minion's index."""
    options: list[int | None] = [None]
    for board_index in range(len(game.opponent.board)):
        options.append(board_index)
    return options


def _play_targets(game: Game, hand_index: int) -> list[int | None]:
    """The target indexes that make playing this card legal (None = enemy hero)."""
    legal: list[int | None] = []
    for target_index in _enemy_target_options(game):
        action = Play(hand_index=hand_index, target_index=target_index)
        if game.can_perform(action):
            legal.append(target_index)
    return legal


def _attack_targets(game: Game, attacker_index: int) -> list[int | None]:
    """The target indexes this minion may attack (None = enemy hero)."""
    legal: list[int | None] = []
    for target_index in _enemy_target_options(game):
        action = Attack(attacker_index=attacker_index, target_index=target_index)
        if game.can_perform(action):
            legal.append(target_index)
    return legal
