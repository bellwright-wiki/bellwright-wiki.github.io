from pathlib import Path

import pytest

from generator.indexer.item_references import (
    IndexedAssetReference,
    IndexedAssetReferences,
)
from generator.renderer.item_markdown import markdown_value, render_table
from generator.renderer.item_schema_common import (
    _recipe_item_name,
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
    records = [
        IndexedAssetReference(
            "/Game/Effects/Healing.Healing",
            tmp_path / "HealingEffect.json",
            {
                "HealingValue": 20,
                "Duration": 10,
                "Interval": 2,
                "bIsCancelledByDamage": True,
                "CancelDamageThreshold": 5,
            },
        ),
        IndexedAssetReference(
            "/Game/Effects/Knowledge.Knowledge",
            tmp_path / "KnowledgeEffect.json",
            {
                "Skill": "ESkill::Hunting",
                "SkillExpToGain": 25,
            },
        ),
        IndexedAssetReference(
            "/Game/Effects/Food.Food",
            tmp_path / "FoodEffect.json",
            {
                "ActionType": "EActionType::HealthRegenerationModifier",
                "ModifierType": "EModifierType::AccumulativeMultiplier",
                "Value": 0.1,
            },
        ),
        IndexedAssetReference(
            "/Game/Items/Ingredient.Ingredient",
            tmp_path / "Ingredient.json",
            {"Name": "Iron Ingot"},
        ),
        IndexedAssetReference(
            "/Game/Items/LootItem.LootItem",
            tmp_path / "LootItem.json",
            {"Name": "Iron Ore"},
        ),
    ]
    indexed = IndexedAssetReferences(records)
    context = {
        "asset_references": indexed,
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


def test_item_schema_uses_preindexed_data_without_a_live_asset_cache():
    indexed = IndexedAssetReferences(
        [
            IndexedAssetReference(
                "/Game/Effects/Healing.Healing",
                Path("HealingEffect.json"),
                {"HealingValue": 15},
            )
        ]
    )

    context = {"asset_references": indexed}

    result = healing_status_effect_field("StatusEffects", "HealingValue")(
        {"StatusEffects": [{"ObjectPath": "/Game/Effects/Healing.Healing"}]},
        context,
    )

    assert result == 15


def test_item_renderer_has_no_live_asset_cache_dependency():
    from generator.renderer import item

    assert not hasattr(item, "AssetCache")


def test_item_recipe_references_use_canonical_registry_names_and_links(tmp_path):
    from generator.entity import EntityRegistry

    asset_path = Path("/assets/Bellwright/Content/Items/IronIngot.json")
    output = tmp_path / "docs" / "items" / "recipes" / "sword.md"
    target = tmp_path / "docs" / "items" / "iron-ingot.md"
    registry = EntityRegistry()
    registry.register(asset_path, "item", "Iron Ingot", target, authoritative=True)
    indexed = IndexedAssetReferences(
        [
            IndexedAssetReference(
                "/Game/Items/IronIngot.IronIngot",
                asset_path,
                {"Name": "Old Ingot Name"},
            )
        ]
    )

    result = _recipe_item_name(
        {"ObjectPath": "/Game/Items/IronIngot.IronIngot"},
        {
            "asset_references": indexed,
            "registry": registry,
            "output": output,
            "item_outputs": {},
        },
    )

    assert result == "[Iron Ingot](../iron-ingot.md)"


def test_item_reference_display_names_support_immutable_nested_properties(tmp_path):
    from generator.renderer.item_schema_common import _recipe_item_name

    indexed = IndexedAssetReferences(
        [
            IndexedAssetReference(
                "/Game/Items/LocalizedItem.LocalizedItem",
                tmp_path / "LocalizedItem.json",
                {"Name": {"LocalizedString": "Localized Item"}},
            )
        ]
    )

    result = _recipe_item_name(
        {"ObjectPath": "/Game/Items/LocalizedItem.LocalizedItem"},
        {
            "asset_references": indexed,
            "item_outputs": {},
            "output": tmp_path / "docs" / "items" / "source.md",
        },
    )

    assert result == "Localized Item"
