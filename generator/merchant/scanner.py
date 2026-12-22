from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..item.cache import string_value
from .cache import MerchantCache

CAMEL_CASE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
NON_SLUG = re.compile(r"[^a-z0-9]+")


def _display_name(value: str) -> str:
    value = value.removesuffix("_C")
    for suffix in ("_NpcTemplate", "NPCTemplate", "NpcTemplate"):
        value = value.removesuffix(suffix)

    value = value.replace("Trader", "Merchant").replace("_", " ")
    if value.startswith("AICaravan"):
        value = "Caravan" + value.removeprefix("AICaravan")

    return CAMEL_CASE.sub(" ", value).strip()


def _type_name(value: str) -> str:
    name = _display_name(value)

    if name.casefold().endswith("merchants"):
        return name
    if name.casefold().endswith("merchant"):
        return f"{name}s"

    return f"{name} Merchants"


def merchant_type_slug(value: str) -> str:
    """Create a stable page slug from a TraderPostType enum value."""
    slug = NON_SLUG.sub("-", value.casefold()).strip("-")
    return slug or "unknown"


def _reference_display_name(cache: MerchantCache, value: Any) -> str:
    path = cache.referenced_asset(value)
    if path is not None:
        return _display_name(path.stem)
    return string_value(value)


def _unlock_requirements(cache: MerchantCache, value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    requirements: list[str] = []
    facilities = value.get("RequiredFacilities", [])

    if isinstance(facilities, list):
        names = [_reference_display_name(cache, item) for item in facilities]
        names = [name for name in names if name]

        if names:
            prefix = "Any of: " if value.get("bRequireAnyFacility") else "All of: "
            requirements.append("Facilities — " + prefix + ", ".join(names))

    prosperity = value.get("MinProsperityLevel", 0)
    if isinstance(prosperity, (int, float)) and prosperity > 0:
        requirements.append(f"Prosperity level {prosperity}")

    quests = value.get("RequiredCompletedQuests", [])
    if isinstance(quests, list):
        names = [_reference_display_name(cache, quest) for quest in quests]
        names = [name for name in names if name]

        if names:
            prefix = (
                "Any of: " if value.get("bRequireAnyCompletedQuest") else "All of: "
            )
            requirements.append("Completed quests — " + prefix + ", ".join(names))

    if value.get("bRequireLiberatedVillage"):
        requirements.append("Village liberated")

    global_key = value.get("GlobalDataKey")
    if isinstance(global_key, str) and global_key and global_key != "None":
        global_value = value.get("GlobalDataValue")

        if global_value not in (None, ""):
            requirements.append(f"{global_key} = {global_value}")
        else:
            requirements.append(global_key)

    return "; ".join(requirements)


def _item_name(cache: MerchantCache, item_class: Any) -> str:
    item_path = cache.referenced_asset(item_class)
    if item_path is None:
        return string_value(item_class)

    properties = cache.properties(item_path)
    for key in ("DisplayName", "ItemName", "Name"):
        name = string_value(properties.get(key))
        if name:
            return name

    return _display_name(item_path.stem)


def _quantity(minimum: Any, maximum: Any) -> str:
    if minimum in (None, "") and maximum in (None, ""):
        return ""
    if minimum in (None, ""):
        return str(maximum)
    if maximum in (None, ""):
        return str(minimum)
    if minimum == maximum:
        return str(minimum)

    return f"{minimum}–{maximum}"


def _offer_rows(cache: MerchantCache, table_path: Path) -> list[dict[str, Any]]:
    offers: list[dict[str, Any]] = []

    for row in cache.table_rows(table_path).values():
        if not isinstance(row, dict):
            continue

        item = _item_name(cache, row.get("ItemClass"))
        if not item:
            continue

        offers.append(
            {
                "item": item,
                "action": "Sells" if row.get("bSellOrder") else "Buys",
                "quantity": _quantity(
                    row.get("MinQuantity"),
                    row.get("MaxQuantity"),
                ),
                "package": row.get("ItemsInPackage", ""),
                "price": row.get("Price", ""),
                "unlock": _unlock_requirements(
                    cache,
                    row.get("UnlockConditions"),
                ),
            }
        )

    return sorted(
        offers,
        key=lambda offer: (
            offer["action"] != "Buys",
            offer["item"].casefold(),
        ),
    )


def _location(cache: MerchantCache, template_path: Path, profile_path: Path) -> str:
    """Prefer the profile's settlement folder, including generic NPC templates."""
    profile_relative = profile_path.relative_to(cache.npc_root)
    profile_parts = profile_relative.parts

    if profile_parts:
        if profile_parts[-2:-1] == ("NPCProfile",) and len(profile_parts) >= 3:
            location = profile_parts[-3]
        else:
            location = profile_parts[-2] if len(profile_parts) >= 2 else ""

        if location and location not in {"GenericNpcs", "NPCProfile"}:
            return "Caravan" if location == "AICaravan" else _display_name(location)

    template_relative = template_path.relative_to(cache.npc_root)
    location = template_relative.parent.name

    if location == "AICaravan":
        return "Caravan"

    return _display_name(location) if location else ""


def _npc_name(properties: dict[str, Any]) -> str:
    return " ".join(
        part
        for part in (
            string_value(properties.get("OverrideNpcFirstName")),
            string_value(properties.get("OverrideNpcLastName")),
        )
        if part
    )


def discover_merchants(cache: MerchantCache) -> list[dict[str, Any]]:
    """Discover merchants and their offer tables from NPC templates."""
    candidates: dict[tuple[str, str], dict[str, Any]] = {}

    for template_path in cache.npc_templates():
        template = cache.properties(template_path)
        profile_path = cache.referenced_asset(template.get("TraderProfileClass"))
        if profile_path is None:
            continue

        profile = cache.properties(profile_path)
        enum_value = profile.get("TraderPostType", "")
        merchant_type = str(enum_value).rsplit("::", 1)[-1]

        if not merchant_type or merchant_type == "VillageElder":
            continue
        if not profile.get("bUseTable", True):
            continue

        table_path = cache.referenced_asset(profile.get("OrdersTable"))
        if table_path is None:
            continue

        offers = _offer_rows(cache, table_path)
        if not offers:
            continue

        npc_name = _npc_name(template)
        location = _location(cache, template_path, profile_path)
        relative = template_path.relative_to(cache.npc_root)
        is_generic = "GenericNpcs" in relative.parts

        merchant = {
            "title": _display_name(template_path.stem),
            "npc": npc_name,
            "location": location,
            "type": merchant_type,
            "type_title": _type_name(merchant_type),
            "offers": offers,
        }

        identity = (str(profile_path), npc_name.casefold())
        current = candidates.get(identity)

        # Prefer a settlement-specific template over a generic template that
        # references the same profile and NPC name.
        if current is None or (current["_generic"] and not is_generic):
            merchant["_generic"] = is_generic
            candidates[identity] = merchant

    merchants = []
    for merchant in candidates.values():
        merchant.pop("_generic", None)
        merchants.append(merchant)

    return sorted(
        merchants,
        key=lambda merchant: (
            merchant["type"].casefold(),
            merchant["location"].casefold(),
            merchant["title"].casefold(),
        ),
    )
