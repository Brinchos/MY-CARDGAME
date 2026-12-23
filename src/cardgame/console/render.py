"""Turn the game state into text. Never prints, it only returns strings (testable)."""

from typing import assert_never

from cardgame.engine.actions import Action, Attack, EndTurn, Play
from cardgame.engine.cards import Card, MinionCard, SpellCard
from cardgame.engine.effects import DealDamage, Effect, Heal
from cardgame.engine.game import Game
from cardgame.engine.minion import Minion
from cardgame.engine.powers import Guard, SpecialPower


def format_effect(effect: Effect) -> str:
    """Describe what a spell effect does, e.g. 'Deal 2 damage'."""
    match effect:
        case DealDamage(amount=amount):
            return f"Deal {amount} damage"
        case Heal(amount=amount):
            return f"Heal your hero for {amount}"
        case _:
            assert_never(effect)


def format_power(power: SpecialPower) -> str:
    """Describe a special power with its trigger, e.g. 'Passive: Guard'."""
    match power:
        case Guard():
            text = "Guard"
        case _:
            assert_never(power)
    return f"{power.trigger.value}: {text}"


def format_card(card: Card) -> str:
    """Describe a card in the hand, e.g. 'Goblin (1) - Minion 1/2'."""
    match card:
        case MinionCard():
            details = f"Minion {card.attack}/{card.health}"
            for power in card.special_powers:
                details += f" - {format_power(power)}"
        case SpellCard():
            details = format_effect(card.effect)
        case _:
            details = "Unknown card"
    return f"{card.name} ({card.cost}) - {details}"


def format_minion(minion: Minion) -> str:
    """Describe a minion on the board, e.g. 'Hill Giant 3/5 [Guard]*'.

    The '*' means the minion can attack this turn.
    """
    guard = " [Guard]" if minion.has_guard else ""
    ready = "*" if minion.can_attack else ""
    return f"{minion.name} {minion.attack}/{minion.health}{guard}{ready}"


def format_board(board: list[Minion]) -> str:
    """List the minions on a board with their positions, or '(empty)'."""
    if not board:
        return "(empty)"
    parts: list[str] = []
    for index, minion in enumerate(board):
        parts.append(f"[{index}] {format_minion(minion)}")
    return "  ".join(parts)


def format_action(action: Action, game: Game) -> str:
    """Describe an action in words, e.g. 'Hill Giant attacks Zezima'.

    Call it before performing the action, while the cards are still where it says.
    """
    me = game.current_player

    match action:
        case Play(hand_index=hand_index, target_index=target_index):
            card = me.hand[hand_index]
            if isinstance(card, SpellCard) and isinstance(card.effect, DealDamage):
                target = _enemy_target_name(game, target_index)
                return f"{me.hero.name} casts {card.name} on {target}"
            return f"{me.hero.name} plays {card.name}"
        case Attack(attacker_index=attacker_index, target_index=target_index):
            attacker = me.board[attacker_index].name
            target = _enemy_target_name(game, target_index)
            return f"{attacker} attacks {target}"
        case EndTurn():
            return f"{me.hero.name} ends the turn"
        case _:
            assert_never(action)


def _enemy_target_name(game: Game, target_index: int | None) -> str:
    """Name of the enemy minion at `target_index`, or of the enemy hero if None."""
    enemy = game.opponent
    if target_index is None:
        return enemy.hero.name
    if target_index < 0 or target_index >= len(enemy.board):
        return enemy.hero.name
    return enemy.board[target_index].name


def render_game(game: Game) -> str:
    """Show the game from the current player's point of view.

    The opponent's hand is hidden; only the number of cards is shown.
    """
    me = game.current_player
    enemy = game.opponent
    lines = [
        f"=== {enemy.hero.name}: {enemy.hero.hitpoints} HP"
        f" | Hand: {len(enemy.hand)} | Deck: {len(enemy.deck)}",
        f"Enemy board: {format_board(enemy.board)}",
        "-" * 40,
        f"Your board:  {format_board(me.board)}",
        f"=== {me.hero.name}: {me.hero.hitpoints} HP"
        f" | Prayer: {me.prayer}/{me.max_prayer} | Deck: {len(me.deck)}",
        "Your hand:",
    ]
    for i, card in enumerate(me.hand):
        lines.append(f"  [{i}] {format_card(card)}")

    if game.winner is not None:
        lines.append(f"*** {game.winner.hero.name} wins! ***")

    return "\n".join(lines)
