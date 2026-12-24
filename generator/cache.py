from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

_MISSING = object()
_FAILED = object()

_JSON_CACHE: dict[Path, Any] = {}
_READ_COUNT = 0
_FAILED_READ_COUNT = 0


def load_json(path: Path) -> Any:
    """Load a JSON file once and cache its decoded value."""
    global _READ_COUNT, _FAILED_READ_COUNT

    key = path.resolve()
    cached = _JSON_CACHE.get(key, _MISSING)

    if cached is not _MISSING:
        return None if cached is _FAILED else cached

    try:
        value = json.loads(key.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        _JSON_CACHE[key] = _FAILED
        _FAILED_READ_COUNT += 1
        return None

    _JSON_CACHE[key] = value
    _READ_COUNT += 1
    return value


def store_stats() -> dict[str, int]:
    """Return shared JSON cache read statistics."""
    return {
        "cached_files": len(_JSON_CACHE),
        "successful_reads": _READ_COUNT,
        "failed_reads": _FAILED_READ_COUNT,
    }


def discover_json(root: Path) -> Iterator[Path]:
    """Recursively yield JSON files under a directory."""
    if not root.is_dir():
        return

    for path in root.rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".json":
            yield path


def resolve_case_insensitive(root: Path, relative: Path) -> Path | None:
    """Resolve a relative file path, matching each component case-insensitively."""
    current = root

    for part in relative.parts:
        if part in ("", ".", ".."):
            return None

        exact = current / part

        if exact.exists():
            current = exact
            continue

        if not current.is_dir():
            return None

        matches = [
            child
            for child in current.iterdir()
            if child.name.casefold() == part.casefold()
        ]

        if len(matches) != 1:
            return None

        current = matches[0]

    return current if current.is_file() else None
