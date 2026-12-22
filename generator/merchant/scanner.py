from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..item.cache import game_path, string_value
from .cache import MerchantCache

CAMEL_CASE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
NON_SLUG = re.compile(r"[^a-z0-9]+")
ELDER_PROFESSION = "/Game/Mist/Characters/NPC/Professions/ElderProfession.0"


def _display_name(value: str) -> str:
    value = value.removesuffix("_C")

    for suffix in ("_NpcTemplate", "NPCTemplate", "NpcTemplate"):
        value = value.removesuffix(suffix)

    value = value.replace("_", " ")
    return CAMEL_CASE.sub(" ", value).strip()


def _item_display_name(reference: Any) -> str:
    """Extract a readable item name from an Unreal asset reference."""
    object_path = game_path(reference)

    if object_path.startswith("/Game/"):
        name = object_path.rsplit("/", 1)[-1].split(".", 1)[0]
        return _display_name(name)

    value = string_value(reference)

    match = re.search(r"'([^']+)'", value)
    if match:
        value = match.group(1)

    return _display_name(value)


def _quantity(minimum: Any, maximum: Any) -> str:
    if minimum in (None, ""):
        return str(maximum) if maximum not in (None, "") else ""

    if maximum in (None, "") or minimum == maximum:
        return str(minimum)

    return f"{minimum}–{maximum}"


def _asset_display_name(
    cache: MerchantCache,
    reference: Any,
    fallback_suffix: str = "",
) -> tuple[str, dict[str, Any]]:
    """Resolve an asset reference to its display name and properties."""
    path = cache.referenced_asset(reference)

    if path is None:
        return _item_display_name(reference), {}

    properties = cache.properties(path)
    name = string_value(properties.get("Name"))

    if not name:
        name = _display_name(path.stem.removesuffix(fallback_suffix))

    return name, properties


def _table_offers(
    cache: MerchantCache,
    table_path: Path,
    item_name_cache: dict[Path, str],
) -> list[dict[str, Any]]:
    offers = []

    for row in cache.table_rows(table_path).values():
        if not isinstance(row, dict):
            continue

        item_reference = row.get("ItemClass")
        item_path = cache.referenced_asset(item_reference)
        item_properties = cache.properties(item_path) if item_path is not None else {}

        if item_path is None:
            item = _item_display_name(item_reference)
        else:
            item = item_name_cache.get(item_path)

            if item is None:
                item = next(
                    (
                        name
                        for key in ("DisplayName", "ItemName", "Name")
                        if (name := string_value(item_properties.get(key)))
                    ),
                    _display_name(item_path.stem),
                )
                item_name_cache[item_path] = item

        if not item:
            continue

        offers.append(
            {
                "item": item,
                "breed": "",
                "action": ("Sells" if row.get("bSellOrder") else "Buys"),
                "quantity": _quantity(
                    row.get("MinQuantity"),
                    row.get("MaxQuantity"),
                ),
                "price": row.get("Price", ""),
                "icon_properties": item_properties,
            }
        )

    offers.sort(
        key=lambda offer: (
            offer["action"] != "Buys",
            offer["item"].casefold(),
        )
    )

    return offers


def _animal_offers(
    cache: MerchantCache,
    profile: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build offers from an animal merchant's AnimalOrdersArray."""
    offers = []
    orders = profile.get("AnimalOrdersArray")

    if not isinstance(orders, list):
        return offers

    for order in orders:
        if not isinstance(order, dict):
            continue

        animal, animal_properties = _asset_display_name(
            cache,
            order.get("AnimalDataTemplate"),
            "Template",
        )

        if not animal:
            continue

        breed = ""
        breed_reference = order.get("Breed")

        if breed_reference:
            breed, _ = _asset_display_name(
                cache,
                breed_reference,
                "Breed",
            )

        offers.append(
            {
                "item": animal,
                "breed": breed,
                "action": ("Sells" if order.get("bSellOrder") else "Buys"),
                "quantity": _quantity(
                    order.get("MinQuantity"),
                    order.get("MaxQuantity"),
                ),
                "price": order.get("Price", ""),
                "icon_properties": animal_properties,
            }
        )

    offers.sort(
        key=lambda offer: (
            offer["action"] != "Buys",
            offer["item"].casefold(),
            offer["breed"].casefold(),
        )
    )

    return offers


def profession_slug(value: str) -> str:
    """Create a stable page slug from a profession name."""
    return NON_SLUG.sub("-", value.casefold()).strip("-") or "unknown"


def discover_merchants(
    cache: MerchantCache,
    unresolved_professions: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Discover merchants and their offers from NPC templates."""
    candidates: dict[tuple[str, str], dict[str, Any]] = {}
    offer_cache: dict[Path, list[dict[str, Any]]] = {}
    item_name_cache: dict[Path, str] = {}

    for template_path in cache.npc_templates():
        template = cache.properties(template_path)

        profession_reference = template.get("Profession")

        if not profession_reference and template.get("bIsVillageElder"):
            profession_reference = ELDER_PROFESSION
        if not profession_reference:
            profession_title = "Merchant"
        else:
            profession_path = cache.referenced_asset(profession_reference)

            if profession_path is None:
                reference_name = (
                    game_path(profession_reference)
                    or string_value(profession_reference)
                    or repr(profession_reference)
                )
                unresolved = (
                    f"{template_path.relative_to(cache.npc_root).as_posix()}"
                    f" -> {reference_name}"
                )

                if unresolved_professions is not None:
                    unresolved_professions.append(unresolved)

                continue

            profession_properties = cache.properties(profession_path)
            profession_title = string_value(
                profession_properties.get("Name")
            ) or _display_name(profession_path.stem.removesuffix("Profession"))

        profile_path = cache.referenced_asset(template.get("TraderProfileClass"))

        if profile_path is None:
            continue

        profile = cache.properties(profile_path)

        animal_orders = profile.get("AnimalOrdersArray")
        is_animal_merchant = isinstance(animal_orders, list)

        if is_animal_merchant:
            offers = _animal_offers(cache, profile)
        else:
            if not profile.get("bUseTable", True):
                continue

            table_path = cache.referenced_asset(profile.get("OrdersTable"))

            if table_path is None:
                continue

            offers = offer_cache.get(table_path)

            if offers is None:
                offers = _table_offers(
                    cache,
                    table_path,
                    item_name_cache,
                )
                offer_cache[table_path] = offers

        if not offers:
            continue

        npc_name = " ".join(
            part
            for part in (
                string_value(template.get("OverrideNpcFirstName"))
                or string_value(template.get("NpcFirstName")),
                string_value(template.get("OverrideNpcLastName"))
                or string_value(template.get("NpcLastName")),
            )
            if part
        )

        location = ""
        profile_parts = profile_path.relative_to(cache.npc_root).parts

        if profile_parts:
            if profile_parts[-2:-1] == ("NPCProfile",) and len(profile_parts) >= 3:
                location = profile_parts[-3]
            else:
                location = profile_parts[-2] if len(profile_parts) >= 2 else ""

            if location in {"GenericNpcs", "NPCProfile"}:
                location = ""

            if location:
                location = (
                    "Caravan" if location == "AICaravan" else _display_name(location)
                )

        if not location:
            template_parent = template_path.relative_to(cache.npc_root).parent.name
            location = (
                "Caravan"
                if template_parent == "AICaravan"
                else _display_name(template_parent)
            )

        relative = template_path.relative_to(cache.npc_root)
        is_generic = "GenericNpcs" in relative.parts

        merchant = {
            "title": _display_name(template_path.stem),
            "npc": npc_name,
            "location": location,
            "profession": profession_title,
            "profession_title": profession_title,
            "is_animal_merchant": is_animal_merchant,
            "offers": offers,
        }

        identity = (str(profile_path), npc_name.casefold())
        current = candidates.get(identity)

        if current is None or (current["_generic"] and not is_generic):
            merchant["_generic"] = is_generic
            candidates[identity] = merchant

    merchants = list(candidates.values())

    for merchant in merchants:
        merchant.pop("_generic", None)

    merchants.sort(
        key=lambda merchant: (
            merchant["profession"].casefold(),
            merchant["location"].casefold(),
            merchant["title"].casefold(),
        )
    )

    return merchants
