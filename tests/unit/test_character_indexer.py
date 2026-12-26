import pytest

from generator.indexer import character

pytestmark = pytest.mark.unit


def test_character_indexer_registers_loaded_character_sources(monkeypatch, tmp_path):
    source = tmp_path / "Trait.json"

    class Cache:
        def __init__(self, root):
            self._objects = {source: []}

        def loaded_paths(self):
            return tuple(self._objects)

    monkeypatch.setattr(character, "CharacterCache", Cache)
    monkeypatch.setattr(
        character, "discover_character_data", lambda cache: {"traits": []}
    )

    class Registry:
        calls = []

        def register(self, *args):
            self.calls.append(args)

    registry = Registry()
    result = character.index(tmp_path, registry)
    assert result == {"data": {"traits": []}}
    assert "cache" not in result
    assert registry.calls == [(source, "character-data", "Trait")]
