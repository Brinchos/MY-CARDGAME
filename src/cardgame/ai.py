"""A simple AI opponent that picks one action at a time for the current player.

How it works: make a list of the actions the AI would like to do, best first.
Then pick the first one that the rules allow. If none are allowed, end the turn.
"""

from cardgame.engine.actions import Action, Attack, EndTurn, Play
from cardgame.engine.cards import MAX_COST, SpellCard
from cardgame.engine.effects import DealDamage, Heal
from cardgame.engine.game import Game
from cardgame.engine.heroes import MAX_HERO_HITPOINTS
from cardgame.engine.player import Player


def choose_action(game: Game) -> Action:
    """Return the first wanted action that is legal right now, or EndTurn.

    Call it again after performing the action, until it returns EndTurn.
    """
    wanted_actions = _card_actions(game) + _attack_actions(game)
    for action in wanted_actions:
        if game.can_perform(action):
            return action
    return EndTurn()


def _card_actions(game: Game) -> list[Action]:
    """The cards the AI would like to play, most expensive first.

    Some may be too expensive right now; choose_action skips those.
    """
    actions: list[Action] = []
    for hand_index in _hand_indexes_most_expensive_first(game.current_player):
        card = game.current_player.hand[hand_index]
        if isinstance(card, SpellCard):
            actions.extend(_spell_actions(game, hand_index, card))
        else:
            actions.append(Play(hand_index=hand_index))
    return actions


def _spell_actions(game: Game, hand_index: int, spell: SpellCard) -> list[Action]:
    """The ways the AI would like to cast this spell, best first."""
    actions: list[Action] = []
    me = game.current_player
    enemy = game.opponent

    if isinstance(spell.effect, DealDamage):
        # Best: kill an enemy minion. Otherwise: hit the enemy hero.
        for target_index, minion in enumerate(enemy.board):
            if minion.health <= spell.effect.amount:
                actions.append(Play(hand_index=hand_index, target_index=target_index))
        actions.append(Play(hand_index=hand_index))

    if isinstance(spell.effect, Heal):
        # Only heal if the whole heal is useful, so it isn't wasted
        missing_hitpoints = MAX_HERO_HITPOINTS - me.hero.hitpoints
        if missing_hitpoints >= spell.effect.amount:
            actions.append(Play(hand_index=hand_index))

    return actions


def _attack_actions(game: Game) -> list[Action]:
    """The attacks the AI would like to make: Guard minions first, then the hero."""
    actions: list[Action] = []
    for attacker_index, attacker in enumerate(game.current_player.board):
        if not attacker.can_attack:
            continue
        for target_index, enemy_minion in enumerate(game.opponent.board):
            if enemy_minion.has_guard:
                actions.append(
                    Attack(attacker_index=attacker_index, target_index=target_index)
                )
        actions.append(Attack(attacker_index=attacker_index))
    return actions


def _hand_indexes_most_expensive_first(player: Player) -> list[int]:
    """The positions in the hand, sorted so the most expensive card comes first."""
    indexes: list[int] = []
    # Go through the costs from MAX_COST down to 0 and collect the cards with that cost
    for cost in range(MAX_COST, -1, -1):
        for index, card in enumerate(player.hand):
            if card.cost == cost:
                indexes.append(index)
    return indexes
