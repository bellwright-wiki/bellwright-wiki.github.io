import json

import pytest

from generator.cache.json import AssetPathIndex, JsonCache, normalize_objects


@pytest.mark.unit
def test_json_cache_loads_once_and_returns_cached_value(tmp_path, monkeypatch):
    path = tmp_path / "data.json"
    path.write_text('{"value": 1}', encoding="utf-8")
    cache = JsonCache()
    original = type(path).read_text
    calls = 0

    def counted_read_text(self, *args, **kwargs):
        nonlocal calls
        calls += 1
        return original(self, *args, **kwargs)

    monkeypatch.setattr(type(path), "read_text", counted_read_text)

    assert cache.load(path) == {"value": 1}
    assert cache.load(path) == {"value": 1}
    assert calls == 1


@pytest.mark.unit
def test_json_cache_caches_invalid_json_as_missing(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{invalid", encoding="utf-8")
    cache = JsonCache()

    assert cache.load(path) is None
    path.write_text('{"fixed": true}', encoding="utf-8")
    assert cache.load(path) is None


@pytest.mark.unit
def test_normalize_objects_handles_wrapped_and_mixed_data():
    value = {"Objects": [{"Name": "one"}, "invalid", {"Name": "two"}]}

    assert normalize_objects(value) == [{"Name": "one"}, {"Name": "two"}]
    assert normalize_objects(value, unwrap_objects=False) == [value]
    assert normalize_objects([{"Name": "one"}, None]) == [{"Name": "one"}]
    assert normalize_objects(None) == []


@pytest.mark.unit
def test_asset_path_index_resolves_case_insensitively_and_rejects_ambiguous_paths(
    tmp_path,
):
    root = tmp_path / "Content"
    (root / "Items").mkdir(parents=True)
    (root / "Items" / "Sword.json").write_text("{}", encoding="utf-8")
    (root / "Items" / "Shield.json").write_text("{}", encoding="utf-8")
    (root / "items").mkdir()
    (root / "items" / "sword.json").write_text("{}", encoding="utf-8")
    index = AssetPathIndex(root)

    assert index.resolve("Items/Shield.json") == root / "Items" / "Shield.json"
    assert index.resolve("ITEMS/SWORD.JSON") is None
    assert index.resolve("missing.json") is None


@pytest.mark.unit
def test_json_fixture_is_valid_json(tmp_path):
    path = tmp_path / "valid.json"
    path.write_text(json.dumps({"Objects": []}), encoding="utf-8")
    assert JsonCache().load(path) == {"Objects": []}
