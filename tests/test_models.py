"""Tests for Pydantic models.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

import pytest
from pydantic import ValidationError

from tg_sm.models import Bot, Proxy, Session, BodyParams


def test_body_params_with_code():
    """Test BodyParams model with code."""
    params = BodyParams(code="123456")
    assert params.code == "123456"


def test_body_params_without_code():
    """Test BodyParams model without code."""
    params = BodyParams()
    assert params.code is None


def test_proxy_model():
    """Test Proxy model with all fields."""
    proxy = Proxy(
        type="socks5",
        addr="127.0.0.1",
        port=1080,
        username="user",
        password="pass",
        rdns=True
    )
    assert proxy.type == "socks5"
    assert proxy.addr == "127.0.0.1"
    assert proxy.port == 1080
    assert proxy.username == "user"
    assert proxy.password == "pass"
    assert proxy.rdns is True


def test_bot_model_valid():
    """Test Bot model with valid data."""
    bot = Bot(
        api_id=12345,
        api_hash="abcdef123456",
        phone="1234567890"
    )
    assert bot.api_id == 12345
    assert bot.api_hash == "abcdef123456"
    assert bot.phone == "1234567890"
    assert bot.proxy is None


def test_bot_model_with_proxy():
    """Test Bot model with proxy."""
    proxy = Proxy(
        type="socks5",
        addr="127.0.0.1",
        port=1080
    )
    bot = Bot(
        api_id=12345,
        api_hash="abcdef123456",
        phone="1234567890",
        proxy=proxy
    )
    assert bot.proxy is not None
    assert bot.proxy.type == "socks5"


def test_bot_model_invalid_phone():
    """Test Bot model with invalid phone number."""
    with pytest.raises(ValidationError):
        Bot(
            api_id=12345,
            api_hash="abcdef123456",
            phone="invalid_phone"  # Should contain only digits
        )


def test_session_model():
    """Test Session model."""
    session = Session(session="session_string_here")
    assert session.session == "session_string_here"
