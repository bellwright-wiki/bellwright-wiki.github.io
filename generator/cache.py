from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

_MISSING = object()
_FAILED = object()

_JSON_CACHE: dict[Path, Any] = {}


def load_json(path: Path) -> Any:
    """Load a JSON file once and cache its decoded value."""
    key = path.resolve()
    cached = _JSON_CACHE.get(key, _MISSING)

    if cached is not _MISSING:
        return None if cached is _FAILED else cached

    try:
        value = json.loads(key.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        _JSON_CACHE[key] = _FAILED
        return None

    _JSON_CACHE[key] = value
    return value


def discover_json(root: Path) -> Iterator[Path]:
    """Recursively yield JSON files under a directory."""
    if not root.is_dir():
        return

    for path in root.rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".json":
            yield path
