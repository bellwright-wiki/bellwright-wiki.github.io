from __future__ import annotations

from importlib import import_module
from typing import Any

_SCHEMA_PACKAGE = "generator.item.item_page_schema"

_SCHEMA_PRIORITY = (
    "ammo",
    "armors",
    "weapons",
    "clothing",
    "equipment",
)


def _normalize(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


def _schema_name(index: Any, category_node: Any) -> str:
    names = [
        str(getattr(category_node, "class_name", "") or ""),
        str(getattr(category_node, "title", "") or ""),
    ]

    nodes = getattr(index, "nodes", {})

    for key in reversed(getattr(category_node, "group_ancestors", ())):
        group = nodes.get(key)

        if group is None:
            continue

        names.extend(
            (
                str(getattr(group, "class_name", "") or ""),
                str(getattr(group, "title", "") or ""),
            )
        )

    normalized_names = tuple(_normalize(name) for name in names if name)

    for schema_name in _SCHEMA_PRIORITY:
        normalized_schema = _normalize(schema_name)

        if any(normalized_schema in name for name in normalized_names):
            return schema_name

    return "default"


def schema_module(index: Any, category_node: Any):
    name = _schema_name(index, category_node)

    return import_module(f"{_SCHEMA_PACKAGE}.{name}")
