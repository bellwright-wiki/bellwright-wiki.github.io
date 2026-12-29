import pytest

from generator.renderer.character import (
    _cell,
    _format_category_heading,
    _format_duration,
)

pytestmark = pytest.mark.unit


def test_character_renderer_formats_values_and_headings():
    assert _cell("a|b") == r"a\|b"
    assert _format_duration(60) == "60"
    assert _format_category_heading("StatusEffects") == "Status Effects"


def test_food_item_references_link_to_individual_item_pages(tmp_path):
    from generator.entity import EntityRegistry
    from generator.renderer.character import _status_effect_row

    registry = EntityRegistry()
    target = tmp_path / "docs" / "items" / "bread.md"
    registry.register(
        "Bellwright/Content/Mist/Data/Items/Bread.json",
        "item",
        "Bread",
        target,
        authoritative=True,
    )
    source = tmp_path / "docs" / "characters" / "status-effects.md"
    effect = {
        "Value": 0.1,
        "ModifierType": "AccumulativeMultiplier",
        "name": "Well Fed",
        "ActionType": "HealthRegeneration",
        "Duration": 10,
        "StackingMode": "",
        "StressFactorName": "",
        "StressValue": "",
        "MoraleFactor": "",
        "StatType": "",
        "DamageTypeModified": "",
        "DeathChance": "",
        "source": "FoodEffect",
    }

    row = _status_effect_row(
        effect,
        "Food",
        {
            "FoodEffect": [
                {
                    "name": "Old Bread Name",
                    "asset_path": "Bellwright/Content/Mist/Data/Items/Bread.json",
                }
            ]
        },
        registry,
        source,
    )

    assert row["Food items"] == "[Bread](../items/bread.md)"


def test_character_trait_relationships_use_registry_names_and_links(tmp_path):
    from generator.entity import EntityRegistry
    from generator.renderer.character import write_traits_page

    registry = EntityRegistry()
    traits_page = tmp_path / "docs" / "characters" / "traits.md"
    status_page = tmp_path / "docs" / "characters" / "status-effects.md"
    registry.register(
        "Bellwright/Content/Characters/Traits/Brave.json",
        "character-trait",
        "Brave",
        traits_page,
    )
    registry.register(
        "Bellwright/Content/Characters/StatusEffects/Inspired.json",
        "status-effect",
        "Inspired",
        status_page,
    )
    write_traits_page(
        traits_page,
        [
            {
                "name": "Courageous",
                "properties": {},
                "skill_modifiers": [],
                "status_effects": [
                    {
                        "name": "Old Effect Name",
                        "asset_path": (
                            "Bellwright/Content/Characters/StatusEffects/Inspired.json"
                        ),
                        "description": "Increases morale.",
                    }
                ],
                "incompatible_traits": [
                    {
                        "name": "Old Trait Name",
                        "asset_path": "Bellwright/Content/Characters/Traits/Brave.json",
                    }
                ],
            }
        ],
        object(),
        tmp_path / "icons",
        registry,
    )

    rendered = traits_page.read_text(encoding="utf-8")
    assert "[Inspired](status-effects.md): Increases morale." in rendered
    assert "[Brave](traits.md)" in rendered
