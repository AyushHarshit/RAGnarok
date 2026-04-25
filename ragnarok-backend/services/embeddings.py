import logging
import time

import requests

from config.settings import get_settings


log = logging.getLogger(__name__)

# all-MiniLM-L6-v2 is a fixed-dim model.
EMBED_DIM = 384


def _normalize(vec: list[float]) -> list[float]:
    n = sum(x * x for x in vec) ** 0.5
    if n == 0:
        return vec
    inv = 1.0 / n
    return [x * inv for x in vec]


def _post_with_retry(payload: dict) -> list:
    settings = get_settings()
    if not settings.HF_API_TOKEN:
        raise RuntimeError(
            "HF_API_TOKEN is not set. Add it to .env or your deployment env."
        )

    headers = {
        "Authorization": f"Bearer {settings.HF_API_TOKEN}",
        "Content-Type": "application/json",
    }

    delay = 2.0
    last_err: Exception | None = None
    for attempt in range(1, settings.HF_MAX_RETRIES + 1):
        try:
            resp = requests.post(
                settings.HF_EMBED_URL,
                headers=headers,
                json=payload,
                timeout=settings.HF_TIMEOUT_SECS,
            )
        except requests.RequestException as e:
            last_err = e
            log.warning("HF embed network error (attempt %s): %s", attempt, e)
            if attempt < settings.HF_MAX_RETRIES:
                time.sleep(delay)
                delay *= 2
            continue

        # 503 typically means the model is loading on HF Inference.
        if resp.status_code in (503, 504, 429):
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            last_err = RuntimeError(f"HF {resp.status_code}: {detail}")
            log.warning(
                "HF embed transient %s (attempt %s): %s",
                resp.status_code,
                attempt,
                detail,
            )
            if attempt < settings.HF_MAX_RETRIES:
                time.sleep(delay)
                delay *= 2
            continue

        if resp.status_code >= 400:
            raise RuntimeError(
                f"HF embed failed with {resp.status_code}: {resp.text}"
            )

        return resp.json()

    raise RuntimeError(
        f"HF embed failed after {settings.HF_MAX_RETRIES} attempts: {last_err}"
    )


def _embed_batch(texts: list[str]) -> list[list[float]]:
    raw = _post_with_retry(
        {"inputs": texts, "options": {"wait_for_model": True}}
    )
    # The HF feature-extraction pipeline returns either:
    #   - shape (n, dim) → list[list[float]] when given a list of strings
    #   - shape (dim,)   → list[float] when given a single string
    # We always pass a list of strings, but handle both shapes defensively.
    if not raw:
        return []
    if isinstance(raw[0], (int, float)):
        return [_normalize([float(x) for x in raw])]
    return [_normalize([float(x) for x in v]) for v in raw]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    settings = get_settings()
    batch = max(1, settings.HF_BATCH_SIZE)
    out: list[list[float]] = []
    for start in range(0, len(texts), batch):
        out.extend(_embed_batch(texts[start : start + batch]))
    return out


def embed_query(text: str) -> list[float]:
    res = embed_texts([text])
    if not res:
        raise RuntimeError("HF returned empty embedding for query.")
    return res[0]


def embedding_dim() -> int:
    return EMBED_DIM
