import pytest

from generator.cache.icon import IconCache
from generator.indexer.animal_model import (
    HorseBreed,
    HorseTier,
    Livestock,
    QuestAnimal,
)
from generator.renderer.animal import _cell, _table, render

pytestmark = pytest.mark.unit


def test_animal_renderer_escapes_table_cells_and_omits_empty_rows():
    assert _cell("a|b") == r"a\|b"
    assert _cell(None) == ""
    assert _cell("first\nsecond") == "first<br>second"

    table = _table(["Name"], [{"Name": "Cow"}])

    assert table == [
        "| Name |",
        "| --- |",
        "| Cow |",
        "",
    ]

    assert _table(["Name"], []) == []


def test_animal_renderer_consumes_indexed_data_without_domain_cache(
    tmp_path,
):
    indexed = {
        "livestock": [
            Livestock(
                name="Cow",
                price=100,
                lifespan=365,
                cub_stage=30,
                male="Bull",
                female="Cow",
                cub="Calf",
                manure_amount=2,
                manure_interval=10,
                wandering_distance=20,
            )
        ],
        "livestock_icons": {"Cow": {}},
        "livestock_facilities": [
            {
                "Facility": "Cow Barn",
                "Consumed item": "Straw",
                "Configured possible outputs": "Manure × 2",
                "Investment cost": 10,
                "Construction points": 4,
            }
        ],
        "breeds": [
            HorseBreed(
                name="Arabian",
                price=500,
                stats={"Speed": 4},
                default_traits=("Brave",),
            )
        ],
        "tiers": [
            HorseTier(
                breed="Arabian",
                tier="1",
                skills="HorseSkills",
                equipment="HorseEquipment",
            )
        ],
        "traits": [],
        "trait_rows": [
            {
                "Icon properties": {},
                "Trait": "Brave",
                "Polarity": "Positive",
                "Description": "A brave horse.",
                "Effects": "Speed: ×1.2",
                "Incompatible traits": "Fearful",
            }
        ],
        "horse_facilities": [],
        "quest_animals": [
            QuestAnimal(
                name="Quest Cow",
                species="Cow",
                breed="Holstein",
                life_stage="Adult",
                gender="Female",
                skills="CowSkills",
                equipment="CowEquipment",
                special=("Immortal",),
            )
        ],
        "skill_rows": [
            {
                "Icon properties": {},
                "Animal": "Cow",
                "Skill template": "CowSkills",
                "Skills": "Herding: 1–3 max 5",
            }
        ],
        "skills_count": 1,
        "horse_equipment_rows": [
            {
                "Equipment template": "HorseEquipment",
                "Item (Probability)": "Saddle: 100%",
            }
        ],
        "inventory_equipment_rows": [
            {
                "Equipment template": "CowEquipment",
                "Item": "Meat",
                "Chance": "50%",
                "Amount": "1–3",
            }
        ],
        "equipment_count": 2,
    }

    docs = tmp_path / "docs"
    icon_out = docs / "assets" / "icons"
    icon_index = IconCache(tmp_path, icon_out)

    result = render(
        indexed,
        docs,
        icon_out,
        icon_index,
        registry=None,
    )

    assert result["title"] == "Animals"
    assert [page["slug"] for page in result["pages"]] == [
        "animals/livestock",
        "animals/horses",
        "animals/skills",
        "animals/equipment",
        "animals/quest-animals",
    ]

    expected_pages = {
        "livestock.md": (
            "Cow",
            "Cow Barn",
            "Manure × 2",
        ),
        "horses.md": (
            "Arabian",
            "HorseSkills",
            "Brave",
            "Fearful",
        ),
        "skills.md": (
            "Cow",
            "CowSkills",
            "Herding: 1–3 max 5",
        ),
        "equipment.md": (
            "HorseEquipment",
            "Saddle: 100%",
            "CowEquipment",
            "Meat",
        ),
        "quest-animals.md": (
            "Quest Cow",
            "Holstein",
            "Immortal",
        ),
    }

    for filename, expected_content in expected_pages.items():
        page = docs / "animals" / filename

        assert page.is_file()

        content = page.read_text(encoding="utf-8")

        for expected in expected_content:
            assert expected in content


def test_animal_renderer_handles_empty_indexed_data(tmp_path):
    indexed = {
        "livestock": [],
        "livestock_icons": {},
        "livestock_facilities": [],
        "breeds": [],
        "tiers": [],
        "traits": [],
        "trait_rows": [],
        "horse_facilities": [],
        "quest_animals": [],
        "skill_rows": [],
        "skills_count": 0,
        "horse_equipment_rows": [],
        "inventory_equipment_rows": [],
        "equipment_count": 0,
    }

    docs = tmp_path / "docs"
    icon_out = docs / "assets" / "icons"
    icon_index = IconCache(tmp_path, icon_out)

    render(
        indexed,
        docs,
        icon_out,
        icon_index,
        registry=None,
    )

    assert sorted(path.name for path in (docs / "animals").iterdir()) == [
        "equipment.md",
        "horses.md",
        "livestock.md",
        "quest-animals.md",
        "skills.md",
    ]


def test_animal_item_references_link_to_individual_pages(tmp_path):
    from generator.entity import EntityRegistry
    from generator.renderer.animal import _link_facility_rows

    registry = EntityRegistry()
    straw = tmp_path / "docs" / "items" / "straw.md"
    manure = tmp_path / "docs" / "items" / "manure.md"
    registry.register(
        "/Game/Items/Straw.Straw", "item", "Straw", straw, authoritative=True
    )
    registry.register(
        "/Game/Items/Manure.Manure", "item", "Manure", manure, authoritative=True
    )
    source = tmp_path / "docs" / "animals" / "livestock.md"
    rows = _link_facility_rows(
        [
            {
                "Facility": "Cow Barn",
                "Consumed item": "Old Straw",
                "Consumed item asset_path": "/Game/Items/Straw.Straw",
                "Configured possible outputs": "Old Manure × 2",
                "Configured possible outputs references": [
                    {
                        "name": "Old Manure",
                        "asset_path": "/Game/Items/Manure.Manure",
                        "amount": 2,
                    }
                ],
            }
        ],
        registry,
        source,
    )

    assert rows[0]["Consumed item"] == "[Straw](../items/straw.md)"
    assert rows[0]["Configured possible outputs"] == "[Manure](../items/manure.md) × 2"


def test_animal_equipment_items_link_to_individual_pages(tmp_path):
    from generator.entity import EntityRegistry
    from generator.renderer.animal import write_animal_equipment_page

    registry = EntityRegistry()
    target = tmp_path / "docs" / "items" / "meat.md"
    registry.register(
        "/Game/Items/Meat.Meat", "item", "Raw Meat", target, authoritative=True
    )
    output = tmp_path / "docs" / "animals" / "equipment.md"

    write_animal_equipment_page(
        output,
        [],
        [
            {
                "Equipment template": "CowEquipment",
                "Item": "Meat",
                "Item asset_path": "/Game/Items/Meat.Meat",
                "Chance": "50%",
                "Amount": "1–3",
            }
        ],
        registry,
    )

    assert "[Raw Meat](../items/meat.md)" in output.read_text(encoding="utf-8")
