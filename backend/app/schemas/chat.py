from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

MAX_TOTAL_CHARS = 60_000


class ChatMessageIn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20_000)


class ChatRequest(BaseModel):
    messages: list[ChatMessageIn] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def _check_conversation(self) -> Self:
        if self.messages[0].role != "user" or self.messages[-1].role != "user":
            raise ValueError("le premier et le dernier message doivent venir de l'utilisateur")
        if sum(len(m.content) for m in self.messages) > MAX_TOTAL_CHARS:
            raise ValueError(f"la conversation dépasse {MAX_TOTAL_CHARS} caractères au total")
        return self
