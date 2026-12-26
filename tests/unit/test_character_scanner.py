import pytest

pytestmark = pytest.mark.unit

from generator.indexer.character_scanner import (
    asset_name,
    discover_character_data,
    enum_value,
    reference_name,
    reference_path,
    text_value,
)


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
