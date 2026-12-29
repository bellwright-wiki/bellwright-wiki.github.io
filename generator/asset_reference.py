"""Pure helpers for normalizing serialized Unreal asset references."""

from __future__ import annotations

import re
from typing import Any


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
