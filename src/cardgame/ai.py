"""A simple AI opponent that picks one action at a time for the current player."""

import copy
from collections.abc import Iterator

from cardgame.engine.actions import Action, Attack, EndTurn, Play
from cardgame.engine.cards import SpellCard
from cardgame.engine.effects import DealDamage, Heal
from cardgame.engine.game import Game
from cardgame.engine.heroes import MAX_HERO_HITPOINTS
from cardgame.engine.player import IllegalPlayError


def choose_action(game: Game) -> Action:
    """Return the first good action that is legal right now, or EndTurn.

    Call it again after performing the action, until it returns EndTurn.
    """
    for action in _candidate_actions(game):
        if _is_legal(game, action):
            return action
    return EndTurn()


def _candidate_actions(game: Game) -> Iterator[Action]:
    """Yield the actions the AI would like to take, best first.

    Some of them may be illegal (too expensive, board full, ...); choose_action
    skips those.
    """
    me = game.current_player
    enemy = game.opponent

    # Most expensive cards first, to spend as much prayer as possible
    by_cost = sorted(range(len(me.hand)), key=lambda i: me.hand[i].cost, reverse=True)
    for i in by_cost:
        card = me.hand[i]
        if not isinstance(card, SpellCard):
            yield Play(hand_index=i)
        elif isinstance(card.effect, DealDamage):
            # Kill an enemy minion if the spell is strong enough, else hit the hero
            for j, minion in enumerate(enemy.board):
                if minion.health <= card.effect.amount:
                    yield Play(hand_index=i, target_index=j)
            yield Play(hand_index=i)
        elif (
            isinstance(card.effect, Heal)
            # Don't waste a heal at (nearly) full hitpoints
            and me.hero.hitpoints <= MAX_HERO_HITPOINTS - card.effect.amount
        ):
            yield Play(hand_index=i)

    # Attack Guard minions if there are any, otherwise go for the enemy hero
    for i, minion in enumerate(me.board):
        if minion.can_attack:
            for j, enemy_minion in enumerate(enemy.board):
                if enemy_minion.has_guard:
                    yield Attack(attacker_index=i, target_index=j)
            yield Attack(attacker_index=i)


def _is_legal(game: Game, action: Action) -> bool:
    """Try `action` on a copy of the game and report whether the rules allow it."""
    trial = copy.deepcopy(game)
    try:
        trial.perform(action)
    except IllegalPlayError:
        return False
    return True
