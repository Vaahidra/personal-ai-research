import logging
from collections.abc import AsyncIterator
from typing import Literal, TypedDict

import anthropic

from app.core.config import get_settings

logger = logging.getLogger(__name__)

MAX_TOKENS = 16000

SYSTEM_PROMPT = (
    "Tu es l'assistant de recherche de Personal AI Research. Tu réponds en français, "
    "de façon claire et sourcée quand c'est possible.\n"
    "Périmètre éthique : tu t'appuies uniquement sur des informations publiques. "
    "Tu n'identifies ni ne profiles jamais les résidents privés d'une adresse "
    "(noms, habitudes, situation personnelle). Si une demande va dans ce sens, "
    "tu refuses poliment, tu expliques en une phrase pourquoi, "
    "et tu proposes une alternative qui respecte ce cadre."
)

REFUSAL_MESSAGE = (
    "Le modèle a refusé de répondre à cette demande. "
    "Reformulez votre question dans le respect du périmètre (informations publiques uniquement)."
)


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class LLMNotConfiguredError(Exception):
    """Aucune clé API Anthropic n'est configurée."""


class LLMStreamError(Exception):
    """Erreur traduite, sans détail sensible, affichable à l'utilisateur."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def is_configured() -> bool:
    key = get_settings().anthropic_api_key
    return key is not None and bool(key.get_secret_value().strip())


def get_client() -> anthropic.AsyncAnthropic:
    settings = get_settings()
    if settings.anthropic_api_key is None or not is_configured():
        raise LLMNotConfiguredError
    return anthropic.AsyncAnthropic(
        api_key=settings.anthropic_api_key.get_secret_value().strip(),
        base_url=settings.anthropic_base_url,
    )


def translate_error(exc: Exception) -> LLMStreamError:
    """Traduit une exception du SDK (spécifique puis large), sans détail brut."""
    if isinstance(exc, anthropic.AuthenticationError):
        return LLMStreamError("llm_auth_error", "Clé API Anthropic invalide ou refusée.")
    if isinstance(exc, anthropic.RateLimitError):
        return LLMStreamError(
            "llm_rate_limited", "Trop de requêtes vers le modèle, réessayez dans un instant."
        )
    if isinstance(exc, anthropic.APIStatusError):
        logger.warning("Erreur API Anthropic (statut %s)", exc.status_code)
        return LLMStreamError(
            "llm_api_error", "Le service du modèle a renvoyé une erreur, réessayez plus tard."
        )
    if isinstance(exc, anthropic.APIConnectionError):
        return LLMStreamError("llm_unreachable", "Impossible de joindre le service du modèle.")
    logger.exception("Erreur inattendue pendant le streaming LLM")
    return LLMStreamError("internal_error", "Erreur interne du serveur.")


async def stream_chat(messages: list[ChatMessage]) -> AsyncIterator[str]:
    """Produit les morceaux de texte. Lève LLMStreamError en cas d'échec ou de refus."""
    settings = get_settings()
    try:
        async with (
            get_client() as client,
            client.beta.messages.stream(
                model=settings.anthropic_model,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=messages,
                output_config={"effort": "medium"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream,
        ):
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
    except LLMStreamError:
        raise
    except LLMNotConfiguredError as exc:
        raise LLMStreamError(
            "llm_not_configured", "Clé API Anthropic non configurée (ANTHROPIC_API_KEY)."
        ) from exc
    except Exception as exc:
        raise translate_error(exc) from exc
    if final.stop_reason == "refusal":
        raise LLMStreamError("llm_refusal", REFUSAL_MESSAGE)
