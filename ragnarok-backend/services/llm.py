from functools import lru_cache
from typing import AsyncIterator

from openai import APIError, APITimeoutError, AsyncOpenAI, OpenAI, RateLimitError

from config.settings import get_settings


SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions strictly using the "
    "provided context. If the answer cannot be found in the context, reply "
    "exactly: \"I don't know based on the provided documents.\" "
    "Do not use outside knowledge. Cite the source filename(s) you used at "
    "the end of your answer in the form: Sources: [filename1, filename2]."
)


def build_messages(
    question: str, context_blocks: list[tuple[str, str]]
) -> list[dict]:
    """Return a Groq/OpenAI chat messages array. context_blocks: (filename, text)."""
    context = "\n\n".join(
        f"[Source: {name}]\n{text}" for name, text in context_blocks
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {question}",
        },
    ]


# Kept for any old callers / tests that imported it. Equivalent to messages flattened.
def build_prompt(question: str, context_blocks: list[tuple[str, str]]) -> str:
    msgs = build_messages(question, context_blocks)
    return f"{msgs[0]['content']}\n\n{msgs[1]['content']}"


def _require_key() -> str:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to .env or your deployment env."
        )
    return settings.GROQ_API_KEY


@lru_cache
def _sync_client() -> OpenAI:
    settings = get_settings()
    return OpenAI(
        api_key=_require_key(),
        base_url=settings.GROQ_BASE_URL,
        timeout=settings.GROQ_TIMEOUT_SECS,
    )


def _async_client() -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(
        api_key=_require_key(),
        base_url=settings.GROQ_BASE_URL,
        timeout=settings.GROQ_TIMEOUT_SECS,
    )


def generate(question: str, context_blocks: list[tuple[str, str]]) -> str:
    settings = get_settings()
    messages = build_messages(question, context_blocks)
    try:
        resp = _sync_client().chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.2,
            stream=False,
        )
    except RateLimitError as e:
        raise RuntimeError(
            f"Groq rate limit hit. Free tier is ~30 RPM / 14,400 RPD. "
            f"Underlying error: {e}"
        ) from e
    except (APITimeoutError, APIError) as e:
        raise RuntimeError(f"Groq request failed: {e}") from e

    choice = resp.choices[0] if resp.choices else None
    if not choice or not choice.message or not choice.message.content:
        return ""
    return choice.message.content.strip()


async def generate_stream(
    question: str, context_blocks: list[tuple[str, str]]
) -> AsyncIterator[str]:
    settings = get_settings()
    messages = build_messages(question, context_blocks)
    client = _async_client()
    try:
        stream = await client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.2,
            stream=True,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            token = getattr(delta, "content", None)
            if token:
                yield token
    except RateLimitError as e:
        raise RuntimeError(f"Groq rate limit hit: {e}") from e
    except (APITimeoutError, APIError) as e:
        raise RuntimeError(f"Groq stream failed: {e}") from e
    finally:
        await client.close()
