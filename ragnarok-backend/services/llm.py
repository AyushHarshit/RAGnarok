import json
from typing import AsyncIterator, Iterator

import httpx
import requests

from config.settings import get_settings


SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions strictly using the "
    "provided context. If the answer cannot be found in the context, reply "
    "exactly: \"I don't know based on the provided documents.\" "
    "Do not use outside knowledge. Cite the source filename(s) you used at "
    "the end of your answer in the form: Sources: [filename1, filename2]."
)


def build_prompt(question: str, context_blocks: list[tuple[str, str]]) -> str:
    """context_blocks: list of (filename, text) tuples."""
    context = "\n\n".join(
        f"[Source: {name}]\n{text}" for name, text in context_blocks
    )
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer:"
    )


def generate(question: str, context_blocks: list[tuple[str, str]]) -> str:
    settings = get_settings()
    prompt = build_prompt(question, context_blocks)
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": settings.MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    try:
        resp = requests.post(url, json=payload, timeout=300)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(
            f"Failed to reach Ollama at {settings.OLLAMA_BASE_URL}. "
            f"Is `ollama serve` running and the model `{settings.MODEL_NAME}` pulled? "
            f"Underlying error: {e}"
        ) from e

    data = resp.json()
    return (data.get("response") or "").strip()


async def generate_stream(
    question: str, context_blocks: list[tuple[str, str]]
) -> AsyncIterator[str]:
    settings = get_settings()
    prompt = build_prompt(question, context_blocks)
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": settings.MODEL_NAME,
        "prompt": prompt,
        "stream": True,
        "options": {"temperature": 0.2},
    }
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("POST", url, json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                token = chunk.get("response", "")
                if token:
                    yield token
                if chunk.get("done"):
                    break
