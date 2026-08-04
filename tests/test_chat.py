from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_mock_chat_is_deterministic() -> None:
    response = client.post("/api/chat", json={"message": "Why is checkout-api failing?"})
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "mock"
    assert body["model"] == "mock-investigator-v1"
    assert "checkout-api" in body["content"]


def test_empty_question_is_rejected() -> None:
    response = client.post("/api/chat", json={"message": ""})
    assert response.status_code == 422
