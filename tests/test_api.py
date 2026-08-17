"""Tests for the FastAPI layer."""
from fastapi.testclient import TestClient

from src.api.routes import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_endpoint():
    response = client.post("/chat", json={"message": "hi"})
    assert response.status_code == 200
    assert "reply" in response.json()
