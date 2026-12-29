import pytest

from generator.indexer import item
from generator.indexer.item_references import (
    IndexedAssetReference,
    IndexedAssetReferences,
)

pytestmark = pytest.mark.unit


def test_item_indexer_registers_asset_relative_paths_as_authoritative(
    monkeypatch,
    tmp_path,
):
    assets_root = tmp_path / "assets"
    source = (
        assets_root
        / "Bellwright"
        / "Content"
        / "Mist"
        / "Data"
        / "Items"
        / "Sword.json"
    )

    class Cache:
        def __init__(self, root):
            self.root = root

    class Categories:
        nodes = {}

        @classmethod
        def from_assets(cls, cache):
            return cls()

    item_obj = type(
        "Item",
        (),
        {
            "path": source,
            "name": "Sword",
            "stem": "Sword",
            "category_key": "weapons",
            "properties": {},
        },
    )()

    monkeypatch.setattr(item, "AssetCache", Cache)
    monkeypatch.setattr(item, "CategoryIndex", Categories)
    monkeypatch.setattr(item, "discover_items", lambda *args: [item_obj])
    monkeypatch.setattr(item, "load_broken_relationships", lambda cache: {})
    monkeypatch.setattr(
        "generator.indexer.item.item_output_paths",
        lambda *args: {source: tmp_path / "sword.md"},
    )

    class Registry:
        def __init__(self):
            self.calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    registry = Registry()
    result = item.index(assets_root, registry)

    assert result["items"] == [item_obj]
    assert isinstance(result["asset_references"], IndexedAssetReferences)
    assert (
        result["asset_references"].resolve({"ObjectPath": "/Game/Unknown.Unknown"})
        is None
    )
    assert registry.calls[0][0][0].as_posix() == (
        "Bellwright/Content/Mist/Data/Items/Sword.json"
    )
    assert registry.calls[0][1]["authoritative"] is True


def test_item_indexer_resolves_all_rendered_external_references(
    monkeypatch,
    tmp_path,
):
    source = tmp_path / "Sword.json"

    effect_path = tmp_path / "HealingEffect.json"
    knowledge_path = tmp_path / "KnowledgeEffect.json"
    food_path = tmp_path / "FoodEffect.json"
    ingredient_path = tmp_path / "Ingredient.json"
    unlock_path = tmp_path / "Unlock.json"
    loot_path = tmp_path / "LootItem.json"

    references = {
        "/Game/Effects/Healing.Healing": effect_path,
        "/Game/Effects/Knowledge.Knowledge": knowledge_path,
        "/Game/Effects/Food.Food": food_path,
        "/Game/Items/Ingredient.Ingredient": ingredient_path,
        "/Game/Unlocks/Book.Book": unlock_path,
        "/Game/Items/LootItem.LootItem": loot_path,
    }

    properties_by_path = {
        effect_path: {"HealingValue": 20, "Duration": 10},
        knowledge_path: {"Skill": "ESkill::Hunting", "SkillExpToGain": 25},
        food_path: {
            "ActionType": "EActionType::HealthRegenerationModifier",
            "ModifierType": "EModifierType::AccumulativeMultiplier",
            "Value": 0.1,
        },
        ingredient_path: {"Name": "Iron Ingot"},
        unlock_path: {"Name": "Smithing Knowledge"},
        loot_path: {"Name": "Iron Ore"},
    }

    item_obj = type(
        "Item",
        (),
        {
            "path": source,
            "name": "Sword",
            "stem": "Sword",
            "category_key": "weapons",
            "properties": {
                "StatusEffects": [{"ObjectPath": "/Game/Effects/Healing.Healing"}],
                "KnowledgeItemStatusEffect": {
                    "ObjectPath": "/Game/Effects/Knowledge.Knowledge"
                },
                "ActiveFoodStatusEffects": [{"ObjectPath": "/Game/Effects/Food.Food"}],
                "InstancedRecipes": [
                    {
                        "Inputs": [
                            {
                                "Key": {
                                    "ObjectPath": "/Game/Items/Ingredient.Ingredient"
                                },
                                "Value": 2,
                            }
                        ],
                        "RequiredUnlockable": {"ObjectPath": "/Game/Unlocks/Book.Book"},
                    }
                ],
                "Loot": {
                    "Outputs": [
                        {
                            "ItemClass": {
                                "ObjectPath": "/Game/Items/LootItem.LootItem"
                            },
                            "LowerBoundMinQuantity": 1,
                            "UpperBoundMaxQuantity": 3,
                        }
                    ]
                },
            },
        },
    )()

    class Cache:
        def __init__(self, root):
            self.root = root

        def game_object(self, object_path):
            return references.get(object_path)

        def properties(self, path):
            return properties_by_path.get(path, {})

    class Categories:
        nodes = {}

        @classmethod
        def from_assets(cls, cache):
            return cls()

    monkeypatch.setattr(item, "AssetCache", Cache)
    monkeypatch.setattr(item, "CategoryIndex", Categories)
    monkeypatch.setattr(item, "discover_items", lambda *args: [item_obj])
    monkeypatch.setattr(item, "load_broken_relationships", lambda cache: {})
    monkeypatch.setattr(
        "generator.indexer.item.item_output_paths",
        lambda *args: {source: tmp_path / "sword.md"},
    )

    class Registry:
        def register(self, *args, **kwargs):
            pass

    result = item.index(tmp_path, Registry())
    indexed = result["asset_references"]

    assert isinstance(indexed, IndexedAssetReferences)

    for object_path, asset_path in references.items():
        reference = indexed.resolve({"ObjectPath": object_path})
        assert reference.asset_path == asset_path
        assert dict(reference.properties) == properties_by_path[asset_path]

    assert indexed.resolve({"ObjectPath": "/Game/NotFound.NotFound"}) is None


def test_indexed_asset_reference_records_are_shallowly_immutable(tmp_path):
    indexed = IndexedAssetReferences(
        [
            IndexedAssetReference(
                "/Game/Effects/Effect.Effect",
                tmp_path / "Effect.json",
                {"Value": 1, "Nested": {"Values": [1, 2]}},
            )
        ]
    )

    reference = indexed.resolve({"ObjectPath": "/Game/Effects/Effect.Effect"})

    reference.properties["Value"] = 2
    reference.properties["Nested"]["Value"] = 3
    reference.properties["Nested"]["Values"].append(4)

    assert reference.properties["Value"] == 2
    assert reference.properties["Nested"]["Value"] == 3
    assert reference.properties["Nested"]["Values"] == [1, 2, 4]
