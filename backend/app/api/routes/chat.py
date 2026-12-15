import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.schemas import ChatRequest
from app.services import llm

router = APIRouter(tags=["chat"])


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _events(body: ChatRequest, semaphore: asyncio.Semaphore) -> AsyncIterator[str]:
    messages: list[llm.ChatMessage] = [
        {"role": m.role, "content": m.content} for m in body.messages
    ]
    async with semaphore:
        try:
            async for text in llm.stream_chat(messages):
                yield _sse("delta", {"text": text})
        except llm.LLMStreamError as exc:
            yield _sse("error", {"code": exc.code, "message": exc.message})
            return
        yield _sse("done", {})


@router.post("/chat")
async def chat(body: ChatRequest, request: Request) -> StreamingResponse:
    if not llm.is_configured():
        raise HTTPException(
            status_code=503, detail="Clé API Anthropic non configurée (ANTHROPIC_API_KEY)."
        )
    semaphore: asyncio.Semaphore = request.app.state.chat_semaphore
    if semaphore.locked():
        raise HTTPException(
            status_code=429,
            detail="Trop de conversations en cours, réessayez dans un instant.",
        )
    return StreamingResponse(
        _events(body, semaphore),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
