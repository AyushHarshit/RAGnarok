import json
from pathlib import Path
from typing import Any

import pandas as pd
from pypdf import PdfReader


def load_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text)
    return "\n\n".join(parts)


def load_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def load_csv(path: Path) -> str:
    df = pd.read_csv(path)
    header = ", ".join(map(str, df.columns))
    rows = [
        ", ".join(f"{col}={val}" for col, val in zip(df.columns, row))
        for row in df.itertuples(index=False, name=None)
    ]
    return f"Columns: {header}\n\n" + "\n".join(rows)


def _flatten(value: Any, prefix: str = "") -> list[str]:
    """Flatten nested dict/list JSON into 'a.b.c=value' lines for retrieval."""
    lines: list[str] = []
    if isinstance(value, dict):
        if not value:
            lines.append(f"{prefix}={{}}")
        for k, v in value.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            lines.extend(_flatten(v, key))
    elif isinstance(value, list):
        if not value:
            lines.append(f"{prefix}=[]")
        for i, v in enumerate(value):
            lines.extend(_flatten(v, f"{prefix}[{i}]"))
    else:
        lines.append(f"{prefix}={value}" if prefix else str(value))
    return lines


def load_json(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # JSON Lines fallback: one JSON object per line.
        records = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON: {e}") from e
        data = records

    return "\n".join(_flatten(data))


def load_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix == ".txt":
        return load_txt(path)
    if suffix == ".csv":
        return load_csv(path)
    if suffix == ".json":
        return load_json(path)
    if suffix in (".md", ".markdown"):
        return load_txt(path)
    raise ValueError(f"Unsupported file type: {suffix}")
