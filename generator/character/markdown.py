from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import icon
from ..renderer import page_front_matter


def _cell(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return str(value).replace("|", r"\|").replace("\n", "<br>")


def _table(headers: list[str], rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return ["*No entries found.*", ""]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]

    lines.extend(
        "| " + " | ".join(_cell(row.get(header, "")) for header in headers) + " |"
        for row in rows
    )
    lines.append("")

    return lines


def _write_page(
    output: Path,
    title: str,
    description: str,
    sections: list[str],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *sections,
    ]

    output.write_text(
        "\n".join(lines).rstrip() + "\n",
        encoding="utf-8",
    )


def _icon_cell(
    properties: dict[str, Any],
    icon_index: dict[str, Path],
    icon_out: Path,
    alt: str,
) -> str:
    source = icon.find_icon(properties, icon_index)

    if source is None:
        return ""

    copied = icon.copy_icon(source, icon_out)

    return f'<img src="../assets/icons/{copied.name}" alt="{alt}" width="40">'


def write_traits_page(
    output: Path,
    traits: list[dict[str, Any]],
    icon_index: dict[str, Path],
    icon_out: Path,
) -> None:
    rows = []

    for trait in traits:
        properties = trait.get("properties", {})

        icon_html = _icon_cell(
            properties,
            icon_index,
            icon_out,
            trait["name"],
        )

        skill_modifiers = "\n".join(
            modifier["display"] for modifier in trait["skill_modifiers"]
        )

        effects = "\n".join(
            (f"**{effect['name']}**: {effect['description']}")
            for effect in trait["status_effects"]
        )

        incompatible = "\n".join(trait["incompatible_traits"])

        rows.append(
            {
                "Icon": icon_html,
                "Trait": trait["name"],
                "Skill modifiers": skill_modifiers,
                "Gameplay effects": effects,
                "Incompatible traits": incompatible,
            }
        )

    sections = [
        "Character traits provide skill modifiers and additional gameplay effects.",
        "",
        "Skill modifiers are shown as configured flat values. Gameplay effects "
        "are resolved from the linked status-effect definitions where available.",
        "",
    ]

    sections.extend(
        _table(
            [
                "Icon",
                "Trait",
                "Skill modifiers",
                "Gameplay effects",
                "Incompatible traits",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Character Traits",
        "Character traits, skill modifiers, gameplay effects, icons, and incompatible traits.",
        sections,
    )


def write_morale_page(output: Path, factors: list[dict[str, Any]]) -> None:
    sections = []

    rows = [
        {
            "Factor": factor["name"],
            "Category": factor["category"],
            "Morale value": factor["value"],
            "Description": factor["description"],
            "Duration (days)": factor["duration"],
        }
        for factor in factors
    ]

    sections.extend(
        _table(
            [
                "Factor",
                "Category",
                "Morale value",
                "Description",
                "Duration (days)",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Morale",
        "Character morale factors, categories, values, descriptions, and durations.",
        sections,
    )


def write_injuries_page(
    output: Path,
    injuries: list[dict[str, Any]],
) -> None:
    sections = []
    rows = []

    for injury in injuries:
        effects = "\n".join(effect["name"] for effect in injury["effects"])

        rows.append(
            {
                "Injury": injury["name"],
                "Description": injury["description"],
                "Status effects": effects,
            }
        )

    sections.extend(
        _table(
            ["Injury", "Description", "Status effects"],
            rows,
        )
    )

    _write_page(
        output,
        "Injuries",
        "Character injuries, descriptions, and linked status effects.",
        sections,
    )


def _status_effect_headers(category: str) -> list[str]:
    if category == "Alcohol":
        return [
            "Effect",
            "Action",
            "Value",
            "Stacking",
            "Duration",
        ]

    if category == "Animal Stress":
        return [
            "Effect",
            "Stress factor",
            "Stress value",
            "Stacking",
            "Duration",
        ]

    if category == "Death Chance":
        return [
            "Effect",
            "Death chance",
        ]

    if category == "Food":
        return [
            "Effect",
            "Action",
            "Value",
            "Food items",
        ]

    if category == "Happiness":
        return [
            "Effect",
            "Action",
            "Value",
        ]

    if category == "Hunger":
        return [
            "Effect",
            "Action",
            "Value",
        ]

    if category == "Injury":
        return [
            "Effect",
            "Stat / damage type",
            "Value",
        ]

    if category == "Morale":
        return [
            "Effect",
            "Morale factor",
            "Stacking",
            "Duration",
        ]

    if category == "Sleep":
        return [
            "Effect",
            "Action",
            "Value",
            "Duration",
        ]

    if category in ("Traits", "Winter"):
        return [
            "Effect",
            "Action",
            "Value",
        ]

    return [
        "Effect",
        "Action",
        "Value",
        "Duration",
    ]


def _status_effect_row(
    effect: dict[str, Any],
    category: str,
    food_usage: dict[str, list[str]],
) -> dict[str, Any]:
    value = effect["value"]
    modifier = effect["modifier"]

    if modifier.rsplit("::", 1)[-1] == "AccumulativeMultiplier":
        try:
            value = f"{float(value) * 100:+g}%"
        except (TypeError, ValueError):
            value = str(value)
    else:
        value = str(value)

    if value == "":
        value = effect["death_chance"]

    row = {
        "Effect": effect["name"],
        "Action": effect["action"],
        "Value": value,
        "Duration": effect["duration"],
        "Stacking": effect["stacking"],
        "Stress factor": effect["stress_factor"],
        "Stress value": effect["stress_value"],
        "Morale factor": effect["morale_factor"],
        "Stat / damage type": effect["stat_type"] or effect["damage_type"],
        "Death chance": effect["death_chance"],
    }

    if category == "Food":
        row["Food items"] = "\n".join(food_usage.get(effect["source"], []))

    return row


def write_status_effects_page(
    output: Path,
    effects: dict[str, dict[str, Any]],
    food_usage: dict[str, list[str]],
) -> None:
    grouped: dict[str, list[dict[str, Any]]] = {}

    for effect in effects.values():
        category = effect["category"]
        grouped.setdefault(category, []).append(effect)

    sections = []

    for category in sorted(grouped, key=str.casefold):
        rows = sorted(
            grouped[category],
            key=lambda effect: effect["name"].casefold(),
        )

        sections.extend(
            [
                f"## {category}",
                "",
            ]
        )

        sections.extend(
            _table(
                _status_effect_headers(category),
                [_status_effect_row(effect, category, food_usage) for effect in rows],
            )
        )

    _write_page(
        output,
        "Status Effects",
        "Character status effects grouped by category, with category-specific properties and food item relationships.",
        sections,
    )
