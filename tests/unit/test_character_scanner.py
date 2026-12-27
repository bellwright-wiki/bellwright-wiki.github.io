import pytest

from generator.indexer.character_scanner import (
    asset_name,
    discover_character_data,
    enum_value,
    reference_name,
    reference_path,
    text_value,
)

pytestmark = pytest.mark.unit


def test_character_scanner_normalizes_text_references_and_enums():
    assert text_value({"SourceString": "  Hope "}) == "Hope"
    assert (
        reference_path({"ObjectPath": "/Game/NPC/BraveTrait.BraveTrait"})
        == "/Game/NPC/BraveTrait"
    )
    assert (
        reference_name({"ObjectPath": "/Game/NPC/BraveTrait.BraveTrait"})
        == "BraveTrait"
    )
    assert enum_value("EStatus::Happy") == "Happy"
    assert asset_name("BraveTrait") == "Brave"


def test_character_data_scanner_handles_empty_cache():
    class Cache:
        def morale_categories(self):
            return ()

        def morale_factors(self):
            return ()

        def status_effects(self):
            return ()

        def injuries(self):
            return ()

        def traits(self):
            return ()

        def food_items(self):
            return ()

    result = discover_character_data(Cache())
    assert result == {
        "morale": [],
        "injuries": [],
        "status_effects": {},
        "traits": [],
        "food_usage": {},
    }


def test_food_effect_usage_preserves_item_asset_paths(tmp_path):
    from generator.indexer.character_scanner import discover_food_effect_usage

    item_path = (
        tmp_path / "Bellwright" / "Content" / "Mist" / "Data" / "Items" / "Bread.json"
    )

    class Cache:
        def food_items(self):
            return (item_path,)

        def properties(self, path):
            assert path == item_path
            return {
                "Name": "Bread",
                "ActiveFoodStatusEffects": [
                    {"ObjectPath": "/Game/NPC/StatusEffects/Food/FoodEffect.FoodEffect"}
                ],
            }

    assert discover_food_effect_usage(Cache()) == {
        "FoodEffect": [{"name": "Bread", "asset_path": str(item_path)}]
    }
