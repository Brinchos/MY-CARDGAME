"""Turn the game into JSON-friendly dicts for the browser.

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

type Json = dict[str, Any]


def card_view(card: Card) -> Json:
    """Everything printed on a card in the hand."""
    view: Json = {"name": card.name, "cost": card.cost, "text": ""}
    if isinstance(card, MinionCard):
        view |= {
            "kind": "minion",
            "attack": card.attack,
            "health": card.health,
            "text": "\n".join(format_power(p) for p in card.special_powers),
        }
    elif isinstance(card, SpellCard):
        view |= {"kind": "spell", "text": format_effect(card.effect)}
    return view


def minion_view(minion: Minion) -> Json:
    """A minion on the board, with its current health."""
    return {
        "name": minion.name,
        "cost": minion.card.cost,
        "attack": minion.attack,
        "health": minion.health,
        "max_health": minion.card.health,
        "guard": minion.has_guard,
        "can_attack": minion.can_attack,
        "text": "\n".join(format_power(p) for p in minion.card.special_powers),
    }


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

    hand = []
    for i, card in enumerate(me.hand):
        view = card_view(card)
        view["targets"] = _play_targets(game, i) if my_turn else []
        view["needs_target"] = isinstance(card, SpellCard) and isinstance(
            card.effect, DealDamage
        )
        hand.append(view)

    board = []
    for i, minion in enumerate(me.board):
        view = minion_view(minion)
        view["targets"] = _attack_targets(game, i) if my_turn else []
        board.append(view)

    winner = None
    if game.winner is not None:
        winner = game.winner.hero.name

    return {
        "my_turn": my_turn,
        "winner": winner,
        "you": hero_view(me) | {"board": board, "hand": hand},
        "enemy": hero_view(enemy) | {"board": [minion_view(m) for m in enemy.board]},
    }


def _enemy_target_options(game: Game) -> list[int | None]:
    """Every possible target: None (the enemy hero) and each enemy minion's index."""
    return [None, *range(len(game.opponent.board))]


def _play_targets(game: Game, hand_index: int) -> list[int | None]:
    """The target indexes that make playing this card legal (None = enemy hero)."""
    return [
        t
        for t in _enemy_target_options(game)
        if game.can_perform(Play(hand_index=hand_index, target_index=t))
    ]


def _attack_targets(game: Game, attacker_index: int) -> list[int | None]:
    """The target indexes this minion may attack (None = enemy hero)."""
    return [
        t
        for t in _enemy_target_options(game)
        if game.can_perform(Attack(attacker_index=attacker_index, target_index=t))
    ]
