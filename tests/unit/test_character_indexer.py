import pytest

pytestmark = pytest.mark.unit

from generator.indexer import character


def test_character_indexer_registers_loaded_character_sources(monkeypatch, tmp_path):
    source = tmp_path / "Trait.json"

    class Cache:
        def __init__(self, root):
            self._objects = {source: []}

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
    assert result["data"] == {"traits": []}
    assert registry.calls == [(source, "character-data", "Trait")]
