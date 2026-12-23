"""Tests for the game: turns, actions between players and winning."""

import random

import pytest

from cardgame.engine.actions import Attack, EndTurn, Play
from cardgame.engine.cards import Card, MinionCard, SpellCard
from cardgame.engine.effects import DealDamage
from cardgame.engine.game import Game, new_game
from cardgame.engine.heroes import MAX_HERO_HITPOINTS, Hero
from cardgame.engine.minion import Minion
from cardgame.engine.player import IllegalPlayError, Player
from cardgame.engine.powers import Guard

GOBLIN = MinionCard(name="Goblin", cost=1, attack=1, health=2)
HILL_GIANT = MinionCard(name="Hill Giant", cost=4, attack=3, health=5)
WIND_STRIKE = SpellCard(name="Wind Strike", cost=1, effect=DealDamage(amount=2))
GUARD_GIANT = MinionCard(
    name="Hill Giant", cost=4, attack=3, health=5, special_powers=(Guard(),)
)


def make_game(deck: list[Card] | None = None) -> Game:
    """Create a game where both players get a copy of `deck` (default: 20 Goblins)."""
    if deck is None:
        deck = [GOBLIN] * 20
    return Game(
        players=(
            Player(hero=Hero(name="Zezima"), deck=list(deck)),
            Player(hero=Hero(name="Wise Old Man"), deck=list(deck)),
        )
    )


def ready_minion(card: MinionCard) -> Minion:
    """Create a minion that is allowed to attack."""
    return Minion(card=card, can_attack=True)


def test_start_draws_starting_hands_and_begins_first_turn() -> None:
    game = make_game()

    game.start()

    first, second = game.players
    assert len(first.hand) == 3 + 1  # starting hand + draw at turn start
    assert len(second.hand) == 4
    assert first.prayer == 1
    assert game.current_player is first


def test_end_turn_switches_player_and_starts_their_turn() -> None:
    game = make_game()
    game.start()
    second = game.players[1]

    game.end_turn()

    assert game.current_player is second
    assert game.opponent is game.players[0]
    assert second.prayer == 1
    assert len(second.hand) == 5


def test_turns_go_back_and_forth() -> None:
    game = make_game()
    game.start()

    game.end_turn()
    game.end_turn()

    assert game.current_player is game.players[0]
    assert game.current_player.max_prayer == 2


def test_current_player_plays_card() -> None:
    game = make_game()
    game.start()

    game.play_card(0)

    assert len(game.current_player.board) == 1
    assert game.opponent.board == []


def test_attack_enemy_hero() -> None:
    game = make_game()
    game.current_player.board = [ready_minion(HILL_GIANT)]

    game.attack(0)

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS - 3


def test_attack_enemy_minion_removes_dead_minions() -> None:
    game = make_game()
    giant = ready_minion(HILL_GIANT)
    game.current_player.board = [giant]
    game.opponent.board = [ready_minion(GOBLIN)]

    game.attack(0, target_index=0)

    assert game.opponent.board == []
    assert game.current_player.board == [giant]


@pytest.mark.parametrize(
    ("attacker_index", "target_index"), [(1, None), (0, 1), (-1, 0)]
)
def test_attack_with_invalid_index_is_not_allowed(
    attacker_index: int, target_index: int | None
) -> None:
    game = make_game()
    game.current_player.board = [ready_minion(GOBLIN)]
    game.opponent.board = [ready_minion(GOBLIN)]

    with pytest.raises(IllegalPlayError):
        game.attack(attacker_index, target_index)


def test_spell_that_kills_minion_removes_it() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.current_player.prayer = 1
    goblin = Minion(card=GOBLIN)
    game.opponent.board = [goblin]

    game.play_card(0, target_index=0)

    assert game.opponent.board == []


def test_spell_without_target_index_hits_enemy_hero() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.current_player.prayer = 1

    game.play_card(0)

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS - 2


def test_spell_with_invalid_target_index_is_not_allowed() -> None:
    game = make_game()
    game.current_player.hand = [WIND_STRIKE]
    game.current_player.prayer = 1

    with pytest.raises(IllegalPlayError):
        game.play_card(0, target_index=0)

    assert game.current_player.hand == [WIND_STRIKE]


def test_killing_enemy_hero_wins_the_game() -> None:
    game = make_game()
    game.current_player.board = [ready_minion(HILL_GIANT)]
    game.opponent.hero.take_damage(MAX_HERO_HITPOINTS - 3)  # leave 3 hitpoints

    game.attack(0)

    assert game.is_over
    assert game.winner is game.current_player


def test_fatigue_can_end_the_game() -> None:
    game = make_game(deck=[])
    game.players[1].hero.take_damage(MAX_HERO_HITPOINTS - 1)  # leave 1 hitpoint

    game.end_turn()

    assert game.winner is game.players[0]


def test_no_actions_after_the_game_is_over() -> None:
    game = make_game()
    game.winner = game.players[0]

    with pytest.raises(IllegalPlayError):
        game.end_turn()
    with pytest.raises(IllegalPlayError):
        game.attack(0)
    with pytest.raises(IllegalPlayError):
        game.play_card(0)


def test_minion_has_summoning_sickness_when_played() -> None:
    game = make_game()
    game.start()

    game.current_player.hand = [GOBLIN]
    game.play_card(0)

    with pytest.raises(IllegalPlayError):
        game.attack(0)
    game.end_turn()

    game.end_turn()

    game.attack(0)

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS - 1


def test_both_player_has_a_deck_and_a_hand_when_game_starts() -> None:
    game = new_game(random.Random(1))

    first, second = game.players

    player1_hand = first.hand
    player1_deck = first.deck

    player2_hand = second.hand
    player2_deck = second.deck

    assert len(player1_hand) == 4
    assert len(player1_deck) == 16
    assert len(player2_hand) == 4
    assert len(player2_deck) == 16
    assert player1_hand is not player2_hand
    assert player1_deck is not player2_deck


def make_game_with_enemy_guard() -> Game:
    """Create a game where the enemy board is a Goblin and a Guard minion."""
    game = make_game()
    game.current_player.board = [ready_minion(HILL_GIANT)]
    game.opponent.board = [Minion(card=GOBLIN), Minion(card=GUARD_GIANT)]
    return game


def test_cannot_attack_hero_past_guard() -> None:
    game = make_game_with_enemy_guard()

    with pytest.raises(IllegalPlayError, match="Guard"):
        game.attack(0)

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS
    assert game.current_player.board[0].can_attack


def test_cannot_attack_minion_without_guard_past_guard() -> None:
    game = make_game_with_enemy_guard()

    with pytest.raises(IllegalPlayError, match="Guard"):
        game.attack(0, target_index=0)

    assert game.opponent.board[0].health == 2


def test_can_attack_the_guard_minion() -> None:
    game = make_game_with_enemy_guard()

    game.attack(0, target_index=1)

    assert game.opponent.board[1].health == 5 - 3


def test_spells_ignore_guard() -> None:
    game = make_game_with_enemy_guard()
    game.current_player.hand = [WIND_STRIKE]
    game.current_player.prayer = 1

    game.play_card(0)

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS - 2


def test_perform_play_action() -> None:
    game = make_game()
    game.start()

    game.perform(Play(hand_index=0))

    assert len(game.current_player.board) == 1


def test_perform_attack_action() -> None:
    game = make_game()
    game.current_player.board = [ready_minion(HILL_GIANT)]

    game.perform(Attack(attacker_index=0))

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS - 3


def test_perform_end_turn_action() -> None:
    game = make_game()
    game.start()

    game.perform(EndTurn())

    assert game.current_player is game.players[1]


def test_can_perform_legal_action() -> None:
    game = make_game()
    game.current_player.board = [ready_minion(GOBLIN)]

    assert game.can_perform(Attack(attacker_index=0))


def test_can_perform_illegal_action() -> None:
    game = make_game()

    assert not game.can_perform(Attack(attacker_index=0))


def test_can_perform_does_not_change_the_game() -> None:
    game = make_game()
    game.current_player.board = [ready_minion(GOBLIN)]

    game.can_perform(Attack(attacker_index=0))

    assert game.opponent.hero.hitpoints == MAX_HERO_HITPOINTS
    assert game.current_player.board[0].can_attack
