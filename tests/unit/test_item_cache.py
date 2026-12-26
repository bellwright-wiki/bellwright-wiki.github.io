import pytest

from generator.cache.item import game_path, reference_name, string_value

pytestmark = pytest.mark.unit


def test_item_cache_reference_helpers_accept_unreal_shapes():
    assert (
        game_path({"ObjectPath": "'/Game/Items/Sword.Sword_C'"})
        == "/Game/Items/Sword.Sword_C"
    )
    assert string_value({"LocalizedString": " Sword "}) == "Sword"
    assert reference_name("/Game/Items/Sword.Sword_C") == "Sword"


def test_asset_cache_memoizes_json_and_properties(monkeypatch, tmp_path):
    from generator.cache import item as item_cache

    calls = []
    monkeypatch.setattr(
        item_cache,
        "load_json",
        lambda path: (
            calls.append(path) or [{"Name": "CDO", "Properties": {"Name": "Sword"}}]
        ),
    )
    monkeypatch.setattr(item_cache, "discover_json", lambda root: iter(()))
    monkeypatch.setattr(
        item_cache,
        "asset_path_index",
        lambda root: type("Index", (), {"resolve": lambda self, value: None})(),
    )
    cache = item_cache.AssetCache(tmp_path)
    source = tmp_path / "Sword.json"
    assert cache.properties(source) == {"Name": "Sword"}
    assert cache.properties(source) == {"Name": "Sword"}
    assert calls == [source]
