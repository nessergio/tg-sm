"""Tests for FastAPI endpoints.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock

from tg_sm.api import create_app
from tg_sm.models import Bot


@pytest.fixture
def mock_redis():
    """Create a mock Redis client."""
    redis_mock = MagicMock()
    redis_mock.get.return_value = None
    redis_mock.set.return_value = True
    return redis_mock


@pytest.fixture
def client(mock_redis):
    """Create a test client."""
    app = create_app(mock_redis)
    return TestClient(app)


def test_post_bot(client, mock_redis):
    """Test creating a bot."""
    bot_data = {
        "api_id": 12345,
        "api_hash": "abcdef123456",
        "phone": "1234567890"
    }
    response = client.post("/bot/test_bot", json=bot_data)
    assert response.status_code == 200
    assert response.json() == {}
    mock_redis.set.assert_called_once()


def test_get_bot_not_found(client, mock_redis):
    """Test getting a non-existent bot."""
    mock_redis.get.return_value = None
    response = client.get("/bot/nonexistent")
    assert response.status_code == 404
    assert response.json() == {"detail": "Bot not found"}


def test_get_bot_success(client, mock_redis):
    """Test getting an existing bot."""
    bot_data = Bot(
        api_id=12345,
        api_hash="abcdef123456",
        phone="1234567890"
    )
    mock_redis.get.return_value = bot_data.model_dump_json()

    response = client.get("/bot/test_bot")
    assert response.status_code == 200
    json_response = response.json()
    assert json_response["api_id"] == 12345
    assert json_response["phone"] == "1234567890"


def test_get_session_not_found(client, mock_redis):
    """Test getting a non-existent session."""
    mock_redis.get.return_value = None
    response = client.get("/session/test_bot/test_session")
    assert response.status_code == 404
    assert response.json() == {"detail": "Session is not found"}


def test_get_session_success(client, mock_redis):
    """Test getting an existing session."""
    mock_redis.get.return_value = "session_string_here"

    response = client.get("/session/test_bot/test_session")
    assert response.status_code == 200
    assert response.json() == {"session": "session_string_here"}


def test_health_check(client):
    """Test that the API is accessible."""
    response = client.get("/docs")
    assert response.status_code == 200
