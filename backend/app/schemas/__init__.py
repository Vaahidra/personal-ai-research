"""Schémas Pydantic de l'API."""

from app.schemas.chat import ChatMessageIn, ChatRequest
from app.schemas.health import HealthResponse

__all__ = ["ChatMessageIn", "ChatRequest", "HealthResponse"]
