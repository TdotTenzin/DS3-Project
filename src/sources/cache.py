"""Saving API responses to disk so you never download the same thing twice.

Why this matters: the APIs are slow and sometimes down. If every response is
saved, a second run of the pipeline costs nothing, you can work on a train with
no wifi, and your demo cannot be broken by someone else's server.

How it works: we turn the request into a short fingerprint (a "hash"), and use
that as the filename. Same request means same fingerprint means same file.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.config import RAW_DIR


def _fingerprint(payload: Any) -> str:
    """Turn any request description into a short, stable filename."""
    # sort_keys makes {"a":1,"b":2} and {"b":2,"a":1} produce the same text,
    # so the same request is never cached twice under two names.
    text = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def cache_path(source: str, payload: Any) -> Path:
    """Where the response for this request belongs: data/raw/<source>/<hash>.json"""
    folder = RAW_DIR / source
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{_fingerprint(payload)}.json"


def read_cache(source: str, payload: Any) -> Any | None:
    """Return the saved response, or None if we have never fetched this."""
    path = cache_path(source, payload)
    if path.exists():
        return json.loads(path.read_text())
    return None


def write_cache(source: str, payload: Any, response: Any) -> Path:
    """Save a response, plus a small note of where and when it came from.

    The sibling .meta.json file is your provenance record. When someone asks in
    the viva where a number came from, you open that file.
    """
    path = cache_path(source, payload)
    path.write_text(json.dumps(response, indent=2))

    meta = {
        "source": source,
        "request": payload,
        "fetched_at": datetime.now(UTC).isoformat(),
    }
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    return path
