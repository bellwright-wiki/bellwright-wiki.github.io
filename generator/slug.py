"""Shared slug normalization for generated documentation paths."""

from __future__ import annotations

import re

_NON_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(value: str, fallback: str = "") -> str:
    """Convert a display value into a stable lowercase path component."""
    return _NON_SLUG.sub("-", value.casefold()).strip("-") or fallback
