from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ..cache import icon
from ..indexer.animal_model import (
    HorseBreed,
    HorseTier,
    Livestock,
    QuestAnimal,
)
from .common import page_front_matter


def _cell(value: Any) -> str:
    if value is None:
        return ""

    return str(value).replace("|", r"\|").replace("\n", "<br>")


def _linked_item(name: str, asset_path: str, registry, source: Path) -> str:
    if not name or not asset_path or registry is None:
        return name

    target = registry.resolve_link(asset_path, source)
    if not target:
        return name

    canonical = registry.resolve_name(asset_path, name)
    label = canonical.replace("[", r"\[").replace("]", r"\]")
    return f"[{label}]({target})"


def _link_facility_rows(rows, registry, source: Path):
    linked = []
    for row in rows:
        value = dict(row)
        value["Consumed item"] = _linked_item(
            row.get("Consumed item", ""),
            row.get("Consumed item asset_path", ""),
            registry,
            source,
        )
        outputs = row.get("Configured possible outputs references", [])
        if outputs:
            value["Configured possible outputs"] = ", ".join(
                _linked_item(
                    entry["name"], entry.get("asset_path", ""), registry, source
                )
                + (f" × {entry['amount']}" if entry.get("amount") is not None else "")
                for entry in outputs
            )
        linked.append(value)
    return linked


def _table(headers: list[str], rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return []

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
    path: Path,
    title: str,
    description: str,
    sections: list[str],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *sections,
    ]

    path.write_text(
        "\n".join(lines).rstrip() + "\n",
        encoding="utf-8",
    )


def _icon_cell(
    properties: dict[str, Any],
    icon_index: icon.IconCache,
    icon_out: Path,
    prefix: str,
    alt: str,
) -> str:
    source = icon.find_icon(properties, icon_index)

    if source is None:
        return ""

    copied = icon_index.queue_copy(source, icon_out)

    return f"![{alt}]({prefix}assets/icons/{copied.name})"


def write_livestock_page(
    output: Path,
    animals: list[Livestock],
    icons: dict[str, dict[str, Any]],
    facilities: list[dict[str, Any]],
    icon_index: icon.IconCache,
    icon_out: Path,
    registry=None,
) -> None:
    rows = []

    for animal in animals:
        icon_html = _icon_cell(
            icons.get(animal.name, {}),
            icon_index,
            icon_out,
            "../",
            animal.name,
        )

        rows.append(
            {
                "Icon": icon_html,
                "Animal": animal.name,
                "Price": animal.price,
                "Lifespan (days)": animal.lifespan,
                "Young stage (days)": animal.cub_stage,
                "Male": animal.male,
                "Female": animal.female,
                "Young": animal.cub,
                "Manure amount": animal.manure_amount,
                "Manure interval": animal.manure_interval,
                "Housing wander distance": animal.wandering_distance,
            }
        )

    sections = [
        "## Livestock",
        "",
    ]

    sections.extend(
        _table(
            [
                "Icon",
                "Animal",
                "Price",
                "Lifespan (days)",
                "Young stage (days)",
                "Male",
                "Female",
                "Young",
                "Manure amount",
                "Manure interval",
                "Housing wander distance",
            ],
            rows,
        )
    )

    sections.extend(
        [
            "## Husbandry Facilities",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Facility",
                "Consumed item",
                "Configured possible outputs",
                "Investment cost",
                "Construction points",
            ],
            _link_facility_rows(facilities, registry, output),
        )
    )

    _write_page(
        output,
        "Livestock",
        "Livestock prices, lifecycle stages, breeding names, manure production, "
        "and husbandry facilities.",
        sections,
    )


def write_horses_page(
    output: Path,
    breeds: list[HorseBreed],
    tiers: list[HorseTier],
    trait_rows: list[dict[str, Any]],
    facilities: list[dict[str, Any]],
    icon_index: icon.IconCache,
    icon_out: Path,
    registry=None,
) -> None:
    stat_names = list(dict.fromkeys(name for breed in breeds for name in breed.stats))

    breed_rows = []

    for breed in breeds:
        breed_rows.append(
            {
                "Breed": breed.name,
                "Price": breed.price,
                **{name: breed.stats.get(name, "") for name in stat_names},
                "Default traits": "\n".join(breed.default_traits),
            }
        )

    sections = [
        "## Breeds",
        "",
    ]

    sections.extend(
        _table(
            ["Breed", "Price", *stat_names, "Default traits"],
            breed_rows,
        )
    )

    tier_rows = list(
        {
            (
                tier.tier,
                tier.skills,
                tier.equipment,
            ): {
                "Tier": tier.tier,
                "Skill template": tier.skills,
                "Starting equipment": tier.equipment,
            }
            for tier in tiers
        }.values()
    )

    sections.extend(
        [
            "## Horse Tiers",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Tier",
                "Skill template",
                "Starting equipment",
            ],
            tier_rows,
        )
    )

    if facilities:
        sections.extend(
            [
                "## Horse Husbandry",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Facility",
                    "Consumed item",
                    "Configured possible outputs",
                    "Investment cost",
                    "Construction points",
                ],
                _link_facility_rows(facilities, registry, output),
            )
        )

    rows = []

    for trait in trait_rows:
        icon_html = _icon_cell(
            trait.get("Icon properties", {}),
            icon_index,
            icon_out,
            "../",
            trait.get("Trait", ""),
        )

        rows.append(
            {
                "Icon": icon_html,
                "Trait": trait.get("Trait", ""),
                "Polarity": trait.get("Polarity", ""),
                "Description": trait.get("Description", ""),
                "Effects": trait.get("Effects", ""),
                "Incompatible traits": trait.get("Incompatible traits", ""),
            }
        )

    sections.extend(
        [
            "## Traits",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Icon",
                "Trait",
                "Polarity",
                "Description",
                "Effects",
                "Incompatible traits",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Horses",
        "Horse breed prices and stats, tier templates, breeding facilities, "
        "and traits.",
        sections,
    )


def write_animal_skills_page(
    output: Path,
    skill_rows: list[dict[str, Any]],
    icon_index: icon.IconCache,
    icon_out: Path,
) -> None:
    rows = []

    for skill in skill_rows:
        rows.append(
            {
                "Icon": _icon_cell(
                    skill.get("Icon properties", {}),
                    icon_index,
                    icon_out,
                    "../",
                    skill.get("Animal", ""),
                ),
                "Animal": skill.get("Animal", ""),
                "Skill template": skill.get("Skill template", ""),
                "Skills": skill.get("Skills", ""),
            }
        )

    _write_page(
        output,
        "Animal Skills",
        "Animal skill templates with starting skill ranges "
        "and potential maximum levels.",
        _table(
            [
                "Icon",
                "Animal",
                "Skill template",
                "Skills",
            ],
            rows,
        ),
    )


def write_animal_equipment_page(
    output: Path,
    horse_rows: list[dict[str, Any]],
    inventory_rows: list[dict[str, Any]],
    registry=None,
) -> None:
    sections = []

    horse_rows = [
        {
            **row,
            "Item (Probability)": "<br>".join(
                f"{
                    _linked_item(
                        entry['name'], entry.get('asset_path', ''), registry, output
                    )
                }: "
                f"{entry['probability']}"
                for entry in row.get("Item references", [])
            )
            or row.get("Item (Probability)", ""),
        }
        for row in horse_rows
    ]
    inventory_rows = [
        {
            **row,
            "Item": _linked_item(
                row.get("Item", ""), row.get("Item asset_path", ""), registry, output
            ),
        }
        for row in inventory_rows
    ]

    if horse_rows:
        sections.extend(
            [
                "## Horse Starting Gear",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Equipment template",
                    "Item (Probability)",
                ],
                horse_rows,
            )
        )

    if inventory_rows:
        sections.extend(
            [
                "## Animal Starting Equipment",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Equipment template",
                    "Item",
                    "Chance",
                    "Amount",
                ],
                inventory_rows,
            )
        )

    _write_page(
        output,
        "Animal Equipment",
        "Horse starting gear and animal starting equipment templates, "
        "including items, probabilities, and quantities.",
        sections,
    )


def write_quest_animals_page(
    output: Path,
    animals: list[QuestAnimal],
) -> None:
    rows = [
        {
            "Animal": animal.name,
            "Species": animal.species,
            "Breed": animal.breed,
            "Life stage": animal.life_stage,
            "Gender": animal.gender,
            "Skill template": animal.skills,
            "Starting equipment": animal.equipment,
            "Special properties": "\n".join(animal.special),
        }
        for animal in animals
    ]

    sections = []

    sections.extend(
        _table(
            [
                "Animal",
                "Species",
                "Breed",
                "Life stage",
                "Gender",
                "Skill template",
                "Starting equipment",
                "Special properties",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Quest Animals",
        "Named quest animals, including species, breed, life stage, "
        "skills, equipment, and special properties.",
        sections,
    )


def render(
    indexed, docs: Path, icon_out: Path, icon_index: icon.IconCache, registry
) -> dict:
    """Render animal pages using only indexed data and shared render services."""
    output = docs / "animals"
    output.mkdir(parents=True, exist_ok=True)

    write_livestock_page(
        output / "livestock.md",
        indexed["livestock"],
        indexed["livestock_icons"],
        indexed["livestock_facilities"],
        icon_index,
        icon_out,
        registry,
    )

    write_horses_page(
        output / "horses.md",
        indexed["breeds"],
        indexed["tiers"],
        indexed["trait_rows"],
        indexed["horse_facilities"],
        icon_index,
        icon_out,
        registry,
    )

    write_animal_skills_page(
        output / "skills.md",
        indexed["skill_rows"],
        icon_index,
        icon_out,
    )

    write_animal_equipment_page(
        output / "equipment.md",
        indexed["horse_equipment_rows"],
        indexed["inventory_equipment_rows"],
        registry,
    )

    write_quest_animals_page(
        output / "quest-animals.md",
        indexed["quest_animals"],
    )

    logging.getLogger(__name__).info(
        "Animals: livestock=%s, breeds=%s, tiers=%s, traits=%s, "
        "skill templates=%s, equipment templates=%s, quest=%s",
        len(indexed["livestock"]),
        len(indexed["breeds"]),
        len(indexed["tiers"]),
        len(indexed["traits"]),
        indexed["skills_count"],
        indexed["equipment_count"],
        len(indexed["quest_animals"]),
    )

    return {
        "title": "Animals",
        "pages": [
            {"title": "Livestock", "slug": "animals/livestock"},
            {"title": "Horses", "slug": "animals/horses"},
            {"title": "Animal Skills", "slug": "animals/skills"},
            {"title": "Animal Equipment", "slug": "animals/equipment"},
            {"title": "Quest Animals", "slug": "animals/quest-animals"},
        ],
    }
