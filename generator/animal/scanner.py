from __future__ import annotations

from typing import Any

from .cache import AnimalCache, display_reference, text_value
from .model import HorseBreed, HorseTier, HorseTrait, Livestock, QuestAnimal

LIVESTOCK_ORDER = (
    "ChickenTemplate.json",
    "CowTemplate.json",
    "SheepTemplate.json",
    "GoatTemplate.json",
    "GooseTemplate.json",
    "PigTemplate.json",
)


def _value(properties: dict[str, Any], key: str) -> Any:
    value = properties.get(key)

    return value if value is not None else ""


def discover_livestock(cache: AnimalCache) -> list[Livestock]:
    by_name = {path.name: path for path in cache.animal_templates()}
    result = []

    for filename in LIVESTOCK_ORDER:
        path = by_name.get(filename)

        if path is None:
            continue

        props = cache.properties(path)
        name = text_value(props.get("Name")) or path.stem.removesuffix("Template")

        result.append(
            Livestock(
                source=path,
                name=name,
                price=_value(props, "DefaultPrice"),
                lifespan=_value(props, "LifeSpanDaysPeriod"),
                cub_stage=_value(props, "CubStageDaysPeriod"),
                male=text_value(props.get("MaleName")),
                female=text_value(props.get("FemaleName")),
                cub=text_value(props.get("CubName")),
                manure_amount=_value(props, "ManureAmount"),
                manure_interval=_value(props, "ManureInterval"),
                wandering_distance=_value(props, "MaxHousingWanderingDistance"),
                properties=props,
            )
        )

    return result


def _stat_rows(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}

    labels = {
        "Health": "Health",
        "Stamina": "Stamina",
        "TopSpeed": "Top speed",
        "Acceleration": "Acceleration",
        "Turning": "Turning",
        "Carry": "Carry",
    }

    return {labels[key]: item for key, item in value.items() if key in labels}


def discover_horse_breeds(cache: AnimalCache) -> list[HorseBreed]:
    result = []

    for path in cache.horse_breeds():
        props = cache.properties(path)
        traits = props.get("Traits")

        default_traits = (
            tuple(
                filter(
                    None,
                    (display_reference(item) for item in traits),
                )
            )
            if isinstance(traits, list)
            else ()
        )

        result.append(
            HorseBreed(
                path,
                text_value(props.get("Name")) or path.stem.removesuffix("Breed"),
                _value(props, "DefaultPrice"),
                _stat_rows(props.get("Standard")),
                default_traits,
            )
        )

    return result


def discover_horse_tiers(cache: AnimalCache) -> list[HorseTier]:
    result = []

    for path in cache.horse_tiers():
        props = cache.properties(path)
        breed = display_reference(props.get("Breed")) or path.parent.name
        tier = path.stem.removesuffix("Template")

        for prefix in ("LowTier", "MedTier", "HighTier"):
            if tier.startswith(prefix):
                tier = {
                    "LowTier": "Low",
                    "MedTier": "Medium",
                    "HighTier": "High",
                }[prefix]
                break

        skills = display_reference(props.get("AnimalSkillTemplate"))
        equipment = display_reference(props.get("AnimalStartingEquipmentTemplate"))
        variants: list[str] = []
        raw_variations = props.get("AnimalVariations")

        if isinstance(raw_variations, list):
            for variation in raw_variations:
                if not isinstance(variation, dict):
                    continue

                materials = variation.get("MaterialsList")

                if not isinstance(materials, list):
                    continue

                # The body material is the final slot in the exported material list.
                if materials:
                    body = display_reference(materials[-1])

                    if body and body not in variants:
                        variants.append(body)

        result.append(
            HorseTier(
                path,
                breed,
                tier,
                skills,
                equipment,
                tuple(variants),
            )
        )

    return result


def _trait_effects(props: dict[str, Any]) -> tuple[str, ...]:
    effects = []
    modifiers = props.get("StatModifiers")

    if isinstance(modifiers, list):
        for modifier in modifiers:
            if not isinstance(modifier, dict):
                continue

            stat = str(modifier.get("Key", "")).rsplit("::", 1)[-1]
            value = modifier.get("Value")

            if not stat or not isinstance(value, dict):
                continue

            multiplier = value.get("Multiplier")
            additive = value.get("Additive")
            parts = []

            if isinstance(multiplier, (int, float)) and multiplier != 1:
                parts.append(f"×{multiplier:g}")

            if isinstance(additive, (int, float)) and additive:
                parts.append(f"{additive:+g}")

            if parts:
                effects.append(f"{stat}: {' '.join(parts)}")

    for key, label in (
        ("Heritability", "Heritability"),
        ("StressGainMultiplier", "Stress gain"),
    ):
        value = props.get(key)

        if isinstance(value, (int, float)):
            effects.append(f"{label}: {value:g}")

    return tuple(effects)


def discover_horse_traits(cache: AnimalCache) -> list[HorseTrait]:
    result = []

    for path in cache.horse_traits():
        props = cache.properties(path)

        result.append(
            HorseTrait(
                path,
                text_value(props.get("Name")) or path.stem.removesuffix("HorseTrait"),
                text_value(props.get("Description")),
                _trait_effects(props),
                props,
            )
        )

    return result


def discover_quest_animals(cache: AnimalCache) -> list[QuestAnimal]:
    result = []

    for path in cache.quest_animals():
        cdo = cache.cdo(path)
        props = cache.properties(path)

        # Save-reference assets have no normal CDO and are filtered by the cache.
        if not props or "NpcTemplate" not in str(cdo.get("Type", "")):
            continue

        name = text_value(props.get("Nickname")) or display_reference(
            {"ObjectPath": f"/{path.stem}"}
        )
        special = []

        if props.get("bIsImmortal") is True:
            special.append("Immortal")

        if isinstance(props.get("bCanBeStolen"), bool):
            special.append(
                "Can be stolen" if props["bCanBeStolen"] else "Cannot be stolen"
            )

        result.append(
            QuestAnimal(
                source=path,
                name=name,
                species=display_reference(props.get("AnimalTypeTemplate")),
                breed=display_reference(props.get("Breed")),
                life_stage=str(props.get("LifeStage", "")).rsplit("::", 1)[-1],
                gender=str(props.get("Gender", "")).rsplit("::", 1)[-1],
                skills=display_reference(props.get("AnimalSkillTemplate")),
                equipment=display_reference(
                    props.get("AnimalStartingEquipmentTemplate")
                ),
                special=tuple(special),
            )
        )

    return result
