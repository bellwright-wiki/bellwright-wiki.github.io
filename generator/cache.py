from __future__ import annotations

import json
import re
from pathlib import Path
from threading import RLock
from typing import Any

_MISSING = object()
_JSON_CACHE: dict[Path, Any] = {}
_CACHE_LOCK = RLock()
_READ_COUNT = 0
_FAILED_READ_COUNT = 0


def load_json(path: Path) -> Any:
    """Load a JSON asset once and cache its decoded value."""
    global _READ_COUNT, _FAILED_READ_COUNT

    key = path.resolve()

    with _CACHE_LOCK:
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


_FAILED = object()


def store_stats() -> dict[str, int]:
    """Return shared JSON cache read statistics."""
    with _CACHE_LOCK:
        return {
            "cached_files": len(_JSON_CACHE),
            "successful_reads": _READ_COUNT,
            "failed_reads": _FAILED_READ_COUNT,
        }


def game_path(value: Any) -> str:
    if isinstance(value, str):
        candidates = (value,)
    elif isinstance(value, dict):
        candidates = tuple(
            nested
            for key in ("ObjectPath", "AssetPathName", "ObjectName")
            if isinstance(nested := value.get(key), str) and nested
        )
    else:
        return ""

    for candidate in candidates:
        match = re.search(r"(/Game/[^']+)", candidate)
        if match:
            return match.group(1)

        match = re.search(r"'([^']+)'", candidate)
        if match:
            return match.group(1)

        if candidate.startswith("/Game/"):
            return candidate

    return ""


def string_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "LocalizedString",
            "CultureInvariantString",
            "SourceString",
            "Value",
            "ObjectName",
            "AssetPathName",
            "ObjectPath",
        ):
            nested = value.get(key)
            if isinstance(nested, str) and nested.strip():
                return nested.strip()

    return ""


def reference_name(value: Any) -> str:
    reference = game_path(value)
    if reference:
        return reference.rsplit("/", 1)[-1].split(".", 1)[0].removesuffix("_C")
    return ""
