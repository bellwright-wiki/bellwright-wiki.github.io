from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from ..category_schema.common import (
    FieldExtractor,
    asset_reference_name,
    enum_value,
    field,
    required_skill_value,
)

DEFAULT_FIELDS: dict[str, FieldExtractor] = {
    "Name": field("Name"),
    "Description": field("Description"),
    "Rarity": field("Rarity", transform=asset_reference_name),
    "Tier": field("Tier"),
}

EQUIPMENT_FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Expected Price": field("ExpectedPrice"),
    "Acquisition Hint": field("AcquisitionHint"),
}

ARMOR_FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Armor Slot": field("ArmorSlot", transform=enum_value),
    "Armor": field("Armor"),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}

WEAPON_FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Damage Type": field("DamageType", transform=enum_value),
    "Damage": field("Damage"),
    "Speed": field("AttackSpeed"),
    "Length": field("Length"),
}

SCHEMAS: dict[str, dict[str, FieldExtractor]] = {
    "default": DEFAULT_FIELDS,
    "equipment": EQUIPMENT_FIELDS,
    "armors": ARMOR_FIELDS,
    "weapons": WEAPON_FIELDS,
}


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

    for schema_name in ("armors", "weapons", "equipment"):
        normalized_schema = _normalize(schema_name)

        if any(normalized_schema in name for name in normalized_names):
            return schema_name

    return "default"


def schema_module(index: Any, category_node: Any):
    name = _schema_name(index, category_node)

    return SimpleNamespace(
        __name__=f"generator.item.item_page_schema.{name}",
        FIELDS=SCHEMAS[name],
    )
