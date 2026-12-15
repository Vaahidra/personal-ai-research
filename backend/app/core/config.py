from functools import lru_cache
from typing import Annotated, Any

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    # Le fichier suivant de la liste a priorité : ../.env (racine) puis backend/.env.
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Personal AI Research"
    app_env: str = "production"  # sûr par défaut ; .env.example fixe development
    app_version: str = "0.1.0"
    api_prefix: str = "/api"
    backend_cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    # Hôtes acceptés dans l'en-tête Host (protection contre le DNS rebinding).
    allowed_hosts: Annotated[list[str], NoDecode] = ["localhost", "127.0.0.1"]
    database_url: str = (
        "postgresql+asyncpg://par:change-me@localhost:5433/personal_ai_research"
    )
    qdrant_url: str = "http://localhost:6333"
    qdrant_enabled: bool = False
    log_level: str = "INFO"

    # Clés LLM futures : jamais de valeur en dur.
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-opus-5-5"
    # Fixé explicitement : ne suit pas une variable ANTHROPIC_BASE_URL du shell.
    anthropic_base_url: str = "https://api.anthropic.com"
    # Nombre maximal de streams chat simultanés (au-delà : 429).
    chat_max_concurrency: int = Field(default=2, ge=1)
    openai_api_key: SecretStr | None = None

    @field_validator("backend_cors_origins", "allowed_hosts", mode="before")
    @classmethod
    def _split_list(cls, value: Any) -> Any:
        if isinstance(value, str):
            text = value.strip()
            if text.startswith("["):
                import json

                return json.loads(text)
            return [item.strip() for item in text.split(",") if item.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
