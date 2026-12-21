from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .. import icon
from ..navigation import breadcrumb_include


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


def _injury_icon(
    value: Any,
    icon_index: dict[str, Path],
    icon_out: Path,
    name: str,
) -> str:
    if not isinstance(value, dict):
        return ""

    source = icon.find_icon({"Icon": value}, icon_index)

    if source is None:
        return ""

    copied = icon.copy_icon(source, icon_out)

    return f'<img src="../assets/icons/{copied.name}" alt="{name}" width="40">'


def write_morale_page(output: Path, factors: list[dict[str, Any]]) -> None:
    sections = [
        "Morale factors describe events and conditions that influence a character's morale. "
        "Values are the configured morale changes in the game data.",
        "",
    ]

    rows = [
        {
            "Factor": factor["name"],
            "Category": factor["category"],
            "Morale value": factor["value"],
            "Description": factor["description"],
            "Duration (days)": factor["duration"],
            "Lasting type": factor["lasting_type"],
            "Instant": factor["instant"],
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
                "Lasting type",
                "Instant",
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
    icon_index: dict[str, Path],
    icon_out: Path,
) -> None:
    sections = [
        "Injuries are character conditions that can apply one or more status effects. "
        "The listed effects are resolved from the injury's configured references.",
        "",
    ]

    rows = []

    for injury in injuries:
        effects = ", ".join(effect["name"] for effect in injury["effects"])

        rows.append(
            {
                "Icon": _injury_icon(
                    injury["icon"],
                    icon_index,
                    icon_out,
                    injury["name"],
                ),
                "Injury": injury["name"],
                "Injury tag": injury["tag"],
                "Description": injury["description"],
                "Status effects": effects,
            }
        )

    sections.extend(
        _table(
            ["Icon", "Injury", "Injury tag", "Description", "Status effects"],
            rows,
        )
    )

    _write_page(
        output,
        "Injuries",
        "Character injuries, descriptions, injury tags, and linked status effects.",
        sections,
    )


def write_status_effects_page(
    output: Path,
    effects: dict[str, dict[str, Any]],
    food_usage: dict[str, list[str]],
) -> None:
    sections = [
        "Status effects are configured modifiers and character conditions. "
        "The exported assets use several different effect classes, so some fields "
        "are only populated for applicable effect types.",
        "",
        "## Configured Effects",
        "",
    ]

    rows = []

    for key, effect in sorted(
        effects.items(),
        key=lambda item: (item[1]["category"].casefold(), item[1]["name"].casefold()),
    ):
        value = effect["value"]

        if value == "":
            value = effect["death_chance"]

        rows.append(
            {
                "Effect": effect["name"],
                "Category": effect["category"],
                "Action": effect["action"],
                "Modifier": effect["modifier"],
                "Value": value,
                "Damage type": effect["damage_type"],
                "Permanent": effect["permanent"],
                "Morale factor": effect["morale_factor"],
                "Food items": ", ".join(food_usage.get(key, [])),
            }
        )

    sections.extend(
        _table(
            [
                "Effect",
                "Category",
                "Action",
                "Modifier",
                "Value",
                "Damage type",
                "Permanent",
                "Morale factor",
                "Food items",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Status Effects",
        "Character status effects, modifiers, values, and food item relationships.",
        sections,
    )
