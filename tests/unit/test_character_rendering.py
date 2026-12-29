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


def test_morale_page_is_generated_with_factor_data(tmp_path):
    from generator.renderer.character import write_morale_page

    output = tmp_path / "characters" / "morale.md"

    write_morale_page(
        output,
        [
            {
                "name": "Inspired",
                "category": "Positive",
                "value": 5,
                "duration": 2,
                "description": "A positive morale factor.",
            }
        ],
    )

    rendered = output.read_text(encoding="utf-8")

    assert "# Morale" in rendered
    assert "Inspired" in rendered
    assert "Positive" in rendered
    assert "A positive morale factor." in rendered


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


def test_status_effect_page_excludes_morale_category(tmp_path):
    from generator.renderer.character import write_status_effects_page

    effects = {
        "MoraleStatusEffects": {
            "name": "MoraleStatusEffects",
            "category": "Morale",
        },
        "FoodEffect": {
            "name": "Well Fed",
            "category": "Food",
            "Value": 0.1,
            "ModifierType": "AccumulativeMultiplier",
            "ActionType": "HealthRegeneration",
            "Duration": 10,
            "StackingMode": "",
            "StressFactorName": "",
            "StressValue": "",
            "StatType": "",
            "DamageTypeModified": "",
            "DeathChance": "",
            "source": "FoodEffect",
        },
    }

    output = tmp_path / "characters" / "status-effects.md"

    write_status_effects_page(output, effects, {})

    rendered = output.read_text(encoding="utf-8")

    assert "## Morale" not in rendered
    assert "MoraleStatusEffects" not in rendered
    assert "## Food" in rendered
    assert "Well Fed" in rendered


def test_character_trait_relationships_use_names_without_aggregate_links(tmp_path):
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
    assert "Inspired: Increases morale." in rendered
    assert "[Inspired](status-effects.md)" not in rendered
    assert "Brave" in rendered
    assert "[Brave](traits.md)" not in rendered


def test_injury_status_effect_references_use_names_without_collection_links(tmp_path):
    from generator.entity import EntityRegistry
    from generator.renderer.character import write_injuries_page

    registry = EntityRegistry()
    registry.register(
        "Bellwright/Content/Characters/StatusEffects/Inspired.json",
        "status-effect",
        "Inspired",
        tmp_path / "docs" / "characters" / "status-effects.md",
        authoritative=True,
    )
    output = tmp_path / "docs" / "characters" / "injuries.md"

    write_injuries_page(
        output,
        [
            {
                "name": "Old Injury Name",
                "description": "An injury.",
                "effects": [
                    {
                        "name": "Old Effect Name",
                        "asset_path": (
                            "Bellwright/Content/Characters/StatusEffects/Inspired.json"
                        ),
                        "description": "Reduces morale.",
                    }
                ],
            }
        ],
        registry,
    )

    rendered = output.read_text(encoding="utf-8")
    assert "Inspired: Reduces morale." in rendered
    assert "[Inspired](status-effects.md)" not in rendered
