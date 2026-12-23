"""Tests for the starter deck."""

import random

from cardgame.engine.decks import STARTER_DECK, build_starter_deck


def test_starter_deck_has_20_cards() -> None:
    assert len(build_starter_deck(random.Random(1))) == 20


def test_starter_deck_has_the_right_number_of_each_card() -> None:
    deck = build_starter_deck(random.Random(1))

    for card, copies in STARTER_DECK.items():
        assert deck.count(card) == copies


def test_same_seed_gives_same_order() -> None:
    first = build_starter_deck(random.Random(42))
    second = build_starter_deck(random.Random(42))

    assert first == second


def test_deck_is_shuffled() -> None:
    unshuffled = []
    for card, copies in STARTER_DECK.items():
        unshuffled.extend([card] * copies)

    shuffled = build_starter_deck(random.Random(1))

    assert shuffled != unshuffled


def test_each_call_returns_a_new_list() -> None:
    rng = random.Random(1)
    first = build_starter_deck(rng)

    first.pop()

    assert len(build_starter_deck(rng)) == 20
