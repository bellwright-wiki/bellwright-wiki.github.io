from __future__ import annotations

from importlib import import_module
from typing import Any

_SCHEMA_PACKAGE = "generator.item.category_schema"

_SCHEMA_MODULES = {
    "ammo": "ammo",
    "ammunition": "ammo",
    "armor": "armors",
    "armors": "armors",
    "clothing": "clothing",
    "equipment": "equipment",
    "food": "food",
    "knowledgebook": "knowledge_books",
    "liquid": "liquids",
    "medicine": "medicine",
    "ranged": "ranged",
    "seed": "seeds",
    "shield": "shields",
    "tool": "tools",
    "weapon": "weapons",
}

_SCHEMA_MATCHES = tuple(
    sorted(
        _SCHEMA_MODULES.items(),
        key=lambda entry: len(entry[0]),
        reverse=True,
    )
)

_DEFAULT_SCHEMA = f"{_SCHEMA_PACKAGE}.default"
_WARNED_DEFAULTS: set[str] = set()


def schema_module(index: Any, category_node: Any):
    candidates = [
        str(getattr(category_node, "class_name", "") or ""),
        str(getattr(category_node, "title", "") or ""),
    ]

    nodes = getattr(index, "nodes", {})

    for group_key in reversed(getattr(category_node, "group_ancestors", ())):
        group = nodes.get(group_key)

        if group is not None:
            candidates.extend(
                (
                    str(getattr(group, "class_name", "") or ""),
                    str(getattr(group, "title", "") or ""),
                )
            )

    for candidate in candidates:
        normalized = "".join(
            character for character in candidate.casefold() if character.isalnum()
        )

        for alias, module in _SCHEMA_MATCHES:
            if alias in normalized:
                return import_module(f"{_SCHEMA_PACKAGE}.{module}")

    category = (
        str(getattr(category_node, "title", "") or "")
        or str(getattr(category_node, "class_name", "") or "")
        or "<unknown>"
    )

    if category not in _WARNED_DEFAULTS:
        _WARNED_DEFAULTS.add(category)
        print(f"\tWARNING: using default item schema for category '{category}'")

    return import_module(_DEFAULT_SCHEMA)
