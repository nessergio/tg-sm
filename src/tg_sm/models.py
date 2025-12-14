"""Pydantic models for the Telegram Session Manager API.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

from typing import Annotated
from pydantic import BaseModel, Field


class BodyParams(BaseModel):
    """Request body parameters for verification code submission."""
    code: str | None = None


class Proxy(BaseModel):
    """Telegram proxy configuration."""
    type: str
    addr: str
    port: int
    username: str | None = None
    password: str | None = None
    rdns: bool = True


class Bot(BaseModel):
    """Bot credentials and configuration."""
    api_id: int
    api_hash: str
    phone: str = Field(pattern=r"^\d+$")
    proxy: Proxy | None = None


class ErrResult(BaseModel):
    """Error response model."""
    detail: str


class Session(BaseModel):
    """Session string response model."""
    session: str


class NullResult(BaseModel):
    """Empty response model."""
    pass
