"""Tests for the web API, using FastAPI's TestClient (no real server needed)."""

import random

from fastapi.testclient import TestClient

from cardgame.web.app import create_app


def make_client() -> TestClient:
    """A client talking to a fresh app with a seeded game."""
    return TestClient(create_app(random.Random(1)))


def test_index_page_is_served() -> None:
    response = make_client().get("/")

    assert response.status_code == 200
    assert "<html" in response.text


def test_state_shows_my_hand_but_hides_enemy_hand() -> None:
    state = make_client().get("/api/state").json()

    assert state["my_turn"] is True
    assert state["vs_ai"] is True
    assert len(state["you"]["hand"]) == 4
    assert "hand" not in state["enemy"]
    assert state["enemy"]["hand_size"] == 4


def test_cards_carry_everything_printed_on_them() -> None:
    state = make_client().get("/api/state").json()

    card = state["you"]["hand"][0]
    assert {"name", "cost", "kind", "text", "targets", "needs_target"} <= card.keys()


def test_new_hot_seat_game() -> None:
    state = make_client().post("/api/new-game", json={"vs_ai": False}).json()

    assert state["vs_ai"] is False
    assert state["you"]["hitpoints"] == 20


def test_illegal_action_gives_400_with_message() -> None:
    response = make_client().post(
        "/api/action", json={"type": "attack", "attacker_index": 0}
    )

    assert response.status_code == 400
    assert "No minion" in response.json()["detail"]


def test_invalid_hand_index_gives_400() -> None:
    response = make_client().post("/api/action", json={"type": "play", "hand_index": 9})

    assert response.status_code == 400


def test_unknown_action_type_is_rejected() -> None:
    response = make_client().post("/api/action", json={"type": "dance"})

    assert response.status_code == 422


def test_end_turn_lets_the_ai_play_and_gives_the_turn_back() -> None:
    client = make_client()

    state = client.post("/api/action", json={"type": "end_turn"}).json()

    assert state["my_turn"] is True
    assert state["ai_steps"][-1]["text"].endswith("ends the turn")
    assert state["you"]["max_prayer"] == 2


def test_playable_cards_list_their_legal_targets() -> None:
    client = make_client()
    hand = client.get("/api/state").json()["you"]["hand"]

    for i, card in enumerate(hand):
        if card["targets"]:
            target = card["targets"][0]
            response = client.post(
                "/api/action",
                json={"type": "play", "hand_index": i, "target_index": target},
            )
            assert response.status_code == 200
            break


def test_action_response_includes_state_before_the_ai_moves() -> None:
    state = make_client().post("/api/action", json={"type": "end_turn"}).json()

    assert state["after_action"]["my_turn"] is False
    assert state["my_turn"] is True


def test_images_endpoint_returns_a_mapping() -> None:
    response = make_client().get("/api/images")

    assert response.status_code == 200
    assert isinstance(response.json(), dict)
