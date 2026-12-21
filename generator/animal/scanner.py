from __future__ import annotations

import re
from typing import Any

from .cache import AnimalCache, display_reference, reference_name, text_value
from .model import HorseBreed, HorseTier, HorseTrait, Livestock, QuestAnimal


def _value(properties: dict[str, Any], key: str) -> Any:
    value = properties.get(key)

    return value if value is not None else ""


def discover_livestock(cache: AnimalCache) -> list[Livestock]:
    result = []

    for path in cache.animal_templates():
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


def _trait_effects(
    props: dict[str, Any],
    status_effects: dict[str, dict[str, Any]],
) -> tuple[str, ...]:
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

    raw_status_effects = props.get("StatusEffects")

    if isinstance(raw_status_effects, list):
        for reference in raw_status_effects:
            name = reference_name(reference)

            if not name:
                continue

            status = status_effects.get(name)

            if not status:
                effects.append(f"Status effect: {name}")
                continue

            action = str(status.get("ActionType", "")).rsplit("::", 1)[-1]
            modifier = str(status.get("ModifierType", "")).rsplit("::", 1)[-1]
            value = status.get("Value")

            action = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", action)
            modifier = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", modifier)

            details = []

            if action:
                details.append(action)

            if isinstance(value, (int, float)):
                details.append(f"{value:+.0%}")

            if modifier:
                details.append(modifier)

            if status.get("bPermanent") is True:
                details.append("permanent")
            elif status.get("bPermanent") is False:
                details.append("temporary")

            effects.append(
                ": ".join(details[:2])
                + (f" ({'; '.join(details[2:])})" if len(details) > 2 else "")
            )

    return tuple(effects)


def _trait_polarity(props: dict[str, Any]) -> str:
    polarity = str(props.get("Polarity", "")).rsplit("::", 1)[-1]

    return {
        "Positive": "Positive",
        "Negative": "Negative",
    }.get(polarity, "Not specified")


def _incompatible_traits(props: dict[str, Any]) -> tuple[str, ...]:
    references = props.get("IncompatibleTraits")

    if not isinstance(references, list):
        return ()

    result = []

    for reference in references:
        name = reference_name(reference)

        if not name:
            name = display_reference(reference)

        name = name.removesuffix("HorseTrait")
        name = name.replace("_", " ")
        name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
        name = " ".join(name.split())

        if name and name not in result:
            result.append(name)

    return tuple(result)


def _horse_status_effects(cache: AnimalCache) -> dict[str, dict[str, Any]]:
    root = cache.horse_traits_root / "StatusEffects"

    if not root.is_dir():
        return {}

    result = {}

    for path in sorted(root.glob("*.json"), key=lambda item: item.stem.casefold()):
        if not path.is_file():
            continue

        props = cache.properties(path)

        if props:
            result[path.stem] = props

    return result


def discover_horse_traits(cache: AnimalCache) -> list[HorseTrait]:
    result = []
    status_effects = _horse_status_effects(cache)

    for path in cache.horse_traits():
        props = cache.properties(path)

        result.append(
            HorseTrait(
                path,
                text_value(props.get("Name")) or path.stem.removesuffix("HorseTrait"),
                text_value(props.get("Description")),
                _trait_effects(props, status_effects),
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
