import pytest

from generator.cache.character import CharacterCache

pytestmark = pytest.mark.unit


def test_character_cache_recursive_discovery_is_sorted_and_cached(tmp_path):
    root = tmp_path / "traits"
    (root / "nested").mkdir(parents=True)
    (root / "z.json").write_text("{}")
    (root / "nested/a.json").write_text("{}")
    cache = CharacterCache(tmp_path)
    first = cache._json_files(root)
    assert [p.name for p in first] == ["a.json", "z.json"]
    assert cache._json_files(root) is first


def test_character_cache_missing_directory_is_empty(tmp_path):
    assert CharacterCache(tmp_path)._json_files(tmp_path / "missing") == ()


def test_character_cache_memoizes_properties(monkeypatch, tmp_path):
    from generator.cache import character as character_cache

    calls = []
    monkeypatch.setattr(
        character_cache,
        "load_json",
        lambda path: calls.append(path) or [{"Properties": {"Name": "Brave"}}],
    )
    cache = CharacterCache(tmp_path)
    source = tmp_path / "Brave.json"
    assert cache.properties(source) == {"Name": "Brave"}
    assert cache.properties(source) == {"Name": "Brave"}
    assert calls == [source]
