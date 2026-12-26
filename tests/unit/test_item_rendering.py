from pathlib import Path

import pytest

from generator.indexer.item_references import IndexedAssetReferences
from generator.renderer.item_markdown import markdown_value, render_table
from generator.renderer.item_schema_common import (
    asset_reference_name,
    enum_value,
    extract_value,
    food_effects,
    healing_status_effect_field,
    knowledge_status_effect_field,
    loot_contents,
    nested_value,
    nonzero_value,
)

pytestmark = pytest.mark.unit


def test_item_renderer_escapes_markdown_and_table_content():
    assert markdown_value("a|b") == r"a\|b"
    assert "Sword" in "\n".join(render_table([{"Name": "Sword"}], ["Name"]))


def test_item_schema_extractors_handle_nested_and_empty_values():
    assert extract_value({"Name": {"LocalizedString": "Sword"}}, "Name") == "Sword"
    assert nested_value({"A": {"B": 2}}, ["A", "B"]) == 2
    assert asset_reference_name("/Game/Items/Sword.Sword_C") == "Sword"
    assert enum_value("EType::Sword") == "Sword"
    assert nonzero_value(0) == ""


def test_item_renderer_relative_links_are_relative_to_source_page(tmp_path):
    from generator.renderer.item import _relative_link

    source = tmp_path / "items/tools/index.md"
    target = tmp_path / "items/tools/sword.md"

    assert _relative_link(source, target) == "sword"


def test_item_schema_uses_only_preindexed_external_asset_data(tmp_path):
    indexed = IndexedAssetReferences()

    healing_path = tmp_path / "HealingEffect.json"
    knowledge_path = tmp_path / "KnowledgeEffect.json"
    food_path = tmp_path / "FoodEffect.json"
    ingredient_path = tmp_path / "Ingredient.json"
    loot_path = tmp_path / "LootItem.json"

    indexed.register(
        "/Game/Effects/Healing.Healing",
        healing_path,
        {
            "HealingValue": 20,
            "Duration": 10,
            "Interval": 2,
            "bIsCancelledByDamage": True,
            "CancelDamageThreshold": 5,
        },
    )
    indexed.register(
        "/Game/Effects/Knowledge.Knowledge",
        knowledge_path,
        {
            "Skill": "ESkill::Hunting",
            "SkillExpToGain": 25,
        },
    )
    indexed.register(
        "/Game/Effects/Food.Food",
        food_path,
        {
            "ActionType": "EActionType::HealthRegenerationModifier",
            "ModifierType": "EModifierType::AccumulativeMultiplier",
            "Value": 0.1,
        },
    )
    indexed.register(
        "/Game/Items/Ingredient.Ingredient",
        ingredient_path,
        {"Name": "Iron Ingot"},
    )
    indexed.register(
        "/Game/Items/LootItem.LootItem",
        loot_path,
        {"Name": "Iron Ore"},
    )

    context = {
        "asset_cache": indexed,
        "item_outputs": {},
        "output": tmp_path / "docs" / "items" / "sword.md",
    }

    healing_properties = {
        "StatusEffects": [{"ObjectPath": "/Game/Effects/Healing.Healing"}]
    }

    assert (
        healing_status_effect_field("StatusEffects", "HealingValue")(
            healing_properties,
            context,
        )
        == 20
    )

    assert (
        healing_status_effect_field("StatusEffects", "Duration")(
            healing_properties,
            context,
        )
        == 10
    )

    knowledge_properties = {
        "KnowledgeItemStatusEffect": {"ObjectPath": "/Game/Effects/Knowledge.Knowledge"}
    }

    assert (
        knowledge_status_effect_field(
            "KnowledgeItemStatusEffect",
            "Skill",
            transform=enum_value,
        )(knowledge_properties, context)
        == "Hunting"
    )

    assert (
        knowledge_status_effect_field(
            "KnowledgeItemStatusEffect",
            "SkillExpToGain",
        )(knowledge_properties, context)
        == 25
    )

    food_properties = {
        "ActiveFoodStatusEffects": [{"ObjectPath": "/Game/Effects/Food.Food"}]
    }

    assert (
        food_effects("ActiveFoodStatusEffects")(
            food_properties,
            context,
        )
        == "Health Regeneration: +10%"
    )

    loot_properties = {
        "Loot": {
            "Outputs": [
                {
                    "ItemClass": {"ObjectPath": "/Game/Items/LootItem.LootItem"},
                    "LowerBoundMinQuantity": 1,
                    "UpperBoundMaxQuantity": 3,
                }
            ]
        }
    }

    assert loot_contents("Loot")(loot_properties, context) == "Iron Ore: 1–3"


def test_item_renderer_does_not_require_a_live_asset_cache():
    indexed = IndexedAssetReferences()
    indexed.register(
        "/Game/Effects/Healing.Healing",
        Path("HealingEffect.json"),
        {"HealingValue": 15},
    )

    context = {"asset_cache": indexed}

    result = healing_status_effect_field("StatusEffects", "HealingValue")(
        {"StatusEffects": [{"ObjectPath": "/Game/Effects/Healing.Healing"}]},
        context,
    )

    assert result == 15
