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
