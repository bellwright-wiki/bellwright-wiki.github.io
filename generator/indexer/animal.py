"""Animal-domain discovery and model construction (indexing phase only)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from ..cache.animal import (
    AnimalCache,
    display_reference,
    text_value,
)
from . import animal_scanner


def _properties(cache: AnimalCache, path: Path) -> dict[str, Any]:
    return cache.properties(path)


def _reference_path(value: Any) -> str:
    if isinstance(value, str):
        raw = value
    elif isinstance(value, dict):
        raw = next(
            (
                value[key]
                for key in ("ObjectPath", "AssetPathName", "ObjectName")
                if isinstance(value.get(key), str) and value[key]
            ),
            "",
        )
    else:
        return ""

    if raw.count("'") >= 2:
        raw = raw.split("'", 2)[1]

    return raw.split(".", 1)[0] if raw.startswith("/Game/") else ""


def _icon_properties(properties: dict[str, Any]) -> dict[str, Any]:
    """Retain only the icon metadata needed by the renderer."""
    icon = properties.get("Icon")
    return {"Icon": icon} if isinstance(icon, dict) else {}


def _trait_name_lookup(cache: AnimalCache, traits) -> dict[str, str]:
    """Map asset-derived trait identifiers to their canonical display names."""
    return {
        display_reference(path.stem).casefold(): trait.name
        for path, trait in zip(cache.horse_traits(), traits)
        if display_reference(path.stem) and trait.name
    }


def _resolve_default_traits(breeds, trait_names: dict[str, str]):
    """Replace breed trait identifiers with canonical trait names."""
    return [
        replace(
            breed,
            default_traits=tuple(
                trait_names.get(name.casefold(), name) for name in breed.default_traits
            ),
        )
        for breed in breeds
    ]


def _facility_rows(
    cache: AnimalCache,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    livestock = []
    horses = []

    for path in cache.husbandry_facilities():
        props = _properties(cache, path)
        outputs = props.get("PossibleOutputs")
        output_text = []

        if isinstance(outputs, list):
            for entry in outputs:
                if not isinstance(entry, dict):
                    continue

                reference = entry.get("Key")
                item = display_reference(reference)
                amount = entry.get("Value")

                if item:
                    output_text.append(
                        {
                            "name": item,
                            "asset_path": _reference_path(reference),
                            "amount": amount,
                        }
                    )

        row = {
            "Facility": text_value(props.get("FacilityName")) or path.stem,
            "Consumed item": display_reference(props.get("ConsumedItem")),
            "Consumed item asset_path": _reference_path(props.get("ConsumedItem")),
            "Configured possible outputs": ", ".join(
                f"{entry['name']} × {entry['amount']}"
                if entry["amount"] is not None
                else entry["name"]
                for entry in output_text
            ),
            "Configured possible outputs references": output_text,
            "Investment cost": props.get("InvestmentCost", ""),
            "Construction points": props.get("ConstructionPointsCost", ""),
        }

        if path.stem == "HorseBreedingHusbandryFacility":
            horses.append(row)
        else:
            livestock.append(row)

    return livestock, horses


def _skill_range(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    minimum = value.get("Min")
    maximum = value.get("Max")

    if minimum is None or maximum is None:
        return ""

    return f"{minimum}–{maximum}"


def _skill_rows(
    cache: AnimalCache,
    paths: tuple[Path, ...],
) -> tuple[list[dict[str, Any]], int]:
    rows = []
    template_count = 0

    for path in paths:
        props = _properties(cache, path)
        skill_levels = props.get("SkillLevels")
        potential_levels = props.get("PotentialMaxSkillLevels")

        if not isinstance(skill_levels, list):
            continue

        potential_by_skill = {}

        if isinstance(potential_levels, list):
            for entry in potential_levels:
                if not isinstance(entry, dict):
                    continue

                key = entry.get("Key")

                if isinstance(key, str):
                    potential_by_skill[key] = entry.get("Value", "")

        template_count += 1
        animal = path.parent.name
        skills = []

        for entry in skill_levels:
            if not isinstance(entry, dict):
                continue

            key = entry.get("Key")

            if not isinstance(key, str):
                continue

            skill = key.rsplit("::", 1)[-1]
            starting_range = _skill_range(entry.get("Value"))
            potential = potential_by_skill.get(key, "")
            details = [f"{skill}: {starting_range}"]

            if potential != "":
                details.append(f"max {potential}")

            skills.append(" ".join(details))

        animal_properties = {}
        animals_root = getattr(cache, "animals_root", None)

        if animals_root is not None:
            animal_path = animals_root / f"{animal}Template.json"
            animal_properties = _properties(cache, animal_path)

        rows.append(
            {
                "Icon properties": _icon_properties(animal_properties),
                "Animal": animal,
                "Skill template": path.stem,
                "Skills": "\n".join(skills),
            }
        )

    return rows, template_count


def _equipment_probability(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return ""

    return f"{value:.0%}"


def _equipment_amount(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    minimum = value.get("Min")
    maximum = value.get("Max")

    if minimum is None or maximum is None:
        return ""

    if minimum == maximum:
        return str(minimum)

    return f"{minimum}–{maximum}"


def _equipment_rows(
    cache: AnimalCache,
    paths: tuple[Path, ...],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    horse_rows = []
    inventory_rows = []
    template_count = 0

    for path in paths:
        props = _properties(cache, path)

        if not props:
            continue

        horse_items = []

        for entries in props.values():
            if not isinstance(entries, list):
                continue

            for entry in entries:
                if not isinstance(entry, dict):
                    continue

                if "ItemTemplate" not in entry or "Probability" not in entry:
                    continue

                reference = entry.get("ItemTemplate")
                item = display_reference(reference)

                if not item:
                    continue

                probability = _equipment_probability(entry.get("Probability"))
                horse_items.append(
                    {
                        "name": item,
                        "asset_path": _reference_path(reference),
                        "probability": probability,
                    }
                )

        if horse_items:
            template_count += 1
            horse_rows.append(
                {
                    "Equipment template": path.stem,
                    "Item (Probability)": "<br>".join(
                        f"{entry['name']}: {entry['probability']}"
                        for entry in horse_items
                    ),
                    "Item references": horse_items,
                }
            )
            continue

        inventory_items = props.get("InventoryItems")

        if isinstance(inventory_items, list):
            template_count += 1

            for entry in inventory_items:
                if not isinstance(entry, dict):
                    continue

                reference = entry.get("ItemTemplate")
                item = display_reference(reference)

                if not item:
                    continue

                inventory_rows.append(
                    {
                        "Equipment template": path.stem,
                        "Item": item,
                        "Item asset_path": _reference_path(reference),
                        "Chance": _equipment_probability(entry.get("Chance")),
                        "Amount": _equipment_amount(entry.get("AmountRange")),
                    }
                )

    return horse_rows, inventory_rows, template_count


def _trait_rows(
    traits,
    trait_names: dict[str, str],
) -> list[dict[str, Any]]:
    rows = []

    for trait in traits:
        properties = trait.properties
        incompatible = properties.get("IncompatibleTraits")
        incompatible_names = []

        if isinstance(incompatible, list):
            for reference in incompatible:
                name = display_reference(reference)

                if not name:
                    continue

                canonical_name = trait_names.get(name.casefold(), name)

                if canonical_name not in incompatible_names:
                    incompatible_names.append(canonical_name)

        polarity = str(properties.get("Polarity", "")).rsplit("::", 1)[-1]

        if polarity not in ("Positive", "Negative"):
            polarity = "Not specified"

        rows.append(
            {
                "Icon properties": _icon_properties(properties),
                "Trait": trait.name,
                "Polarity": polarity,
                "Description": trait.description,
                "Effects": "\n".join(trait.effects),
                "Incompatible traits": "\n".join(incompatible_names),
            }
        )

    return rows


def index(assets_root, registry):
    cache = AnimalCache(assets_root)

    livestock = animal_scanner.discover_livestock(cache)
    breeds = animal_scanner.discover_horse_breeds(cache)
    tiers = animal_scanner.discover_horse_tiers(cache)
    traits = animal_scanner.discover_horse_traits(cache)
    quest_animals = animal_scanner.discover_quest_animals(cache)

    trait_names = _trait_name_lookup(cache, traits)
    breeds = _resolve_default_traits(breeds, trait_names)

    skill_paths = cache.animal_skill_templates()
    equipment_paths = cache.animal_equipment_templates()
    facility_paths = cache.husbandry_facilities()

    animal_paths = (
        *facility_paths,
        *cache.animal_templates(),
        *cache.horse_breeds(),
        *cache.horse_tiers(),
        *cache.horse_traits(),
        *cache.quest_animals(),
        *skill_paths,
        *equipment_paths,
    )

    for path in animal_paths:
        cache.objects(path)
        registry.register(path, "animal", path.stem, authoritative=True)

    livestock_facilities, horse_facilities = _facility_rows(cache)
    skills, skills_count = _skill_rows(cache, skill_paths)
    horse_equipment, inventory_equipment, equipment_count = _equipment_rows(
        cache,
        equipment_paths,
    )

    livestock_icons = {
        animal.name: _icon_properties(animal.properties) for animal in livestock
    }

    return {
        "livestock": livestock,
        "livestock_icons": livestock_icons,
        "livestock_facilities": livestock_facilities,
        "breeds": breeds,
        "tiers": tiers,
        "traits": traits,
        "trait_rows": _trait_rows(traits, trait_names),
        "horse_facilities": horse_facilities,
        "quest_animals": quest_animals,
        "skill_rows": skills,
        "skills_count": skills_count,
        "horse_equipment_rows": horse_equipment,
        "inventory_equipment_rows": inventory_equipment,
        "equipment_count": equipment_count,
    }
