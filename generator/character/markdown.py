from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..navigation import breadcrumb_include

STATUS_EFFECT_CATEGORIES = {
    "Alcohol": "Alcohol",
    "AnimalStress": "Animal Stress",
    "DeathChanceStatusEffects": "Death Chance",
    "Food": "Food",
    "HappinessStatusEffects": "Happiness",
    "Hunger": "Hunger",
    "InjuryStatusEffects": "Injury",
    "MoraleStatusEffects": "Morale",
    "Sleep": "Sleep",
    "Traits": "Traits",
    "WinterStatusEffects": "Winter",
}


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


def _front_matter(title: str, description: str) -> list[str]:
    return [
        "---",
        "layout: default",
        f"title: {json.dumps(title)}",
        f"description: {json.dumps(description)}",
        "---",
        "",
        *breadcrumb_include(),
    ]


def _write_page(
    output: Path,
    title: str,
    description: str,
    sections: list[str],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *sections,
    ]

    output.write_text(
        "\n".join(lines).rstrip() + "\n",
        encoding="utf-8",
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
            "Modifier",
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
            "Permanent",
        ]

    if category == "Food":
        return [
            "Effect",
            "Action",
            "Modifier",
            "Value",
            "Permanent",
            "Food items",
        ]

    if category == "Happiness":
        return [
            "Effect",
            "Type",
            "Action",
            "Modifier",
            "Value",
            "Permanent",
        ]

    if category == "Hunger":
        return [
            "Effect",
            "Action",
            "Modifier",
            "Value",
            "Permanent",
        ]

    if category == "Injury":
        return [
            "Effect",
            "Stat / damage type",
            "Modifier",
            "Value",
            "Permanent",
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
            "Modifier",
            "Value",
            "Duration",
        ]

    if category in ("Traits", "Winter"):
        return [
            "Effect",
            "Action",
            "Modifier",
            "Value",
            "Permanent",
        ]

    return [
        "Effect",
        "Action",
        "Modifier",
        "Value",
        "Permanent",
        "Duration",
    ]


def _status_effect_row(
    effect: dict[str, Any],
    category: str,
    food_usage: dict[str, list[str]],
) -> dict[str, Any]:
    value = effect["value"]

    if value == "":
        value = effect["death_chance"]

    row = {
        "Effect": effect["name"],
        "Action": effect["action"],
        "Modifier": effect["modifier"],
        "Value": value,
        "Permanent": effect["permanent"],
        "Duration": effect["duration"],
        "Stacking": effect["stacking"],
        "Stress factor": effect["stress_factor"],
        "Stress value": effect["stress_value"],
        "Morale factor": effect["morale_factor"],
        "Stat / damage type": effect["stat_type"] or effect["damage_type"],
    }

    if category == "Happiness":
        row["Type"] = effect["type"]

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
