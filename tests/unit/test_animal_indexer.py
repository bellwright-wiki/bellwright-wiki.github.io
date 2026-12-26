import pytest

from generator.indexer import animal

pytestmark = pytest.mark.unit


def test_animal_indexer_registers_all_discovered_source_paths(monkeypatch, tmp_path):
    class Cache:
        def __init__(self, root):
            pass

        def animal_skill_templates(self):
            return (tmp_path / "skill.json",)

        def animal_equipment_templates(self):
            return ()

        def husbandry_facilities(self):
            return ()

        def animal_templates(self):
            return ()

        def horse_breeds(self):
            return ()

        def horse_tiers(self):
            return ()

        def horse_traits(self):
            return ()

        def quest_animals(self):
            return ()

        def objects(self, path):
            return []

    monkeypatch.setattr(animal, "AnimalCache", Cache)
    monkeypatch.setattr(animal.animal_scanner, "discover_livestock", lambda c: [])
    monkeypatch.setattr(animal.animal_scanner, "discover_horse_breeds", lambda c: [])
    monkeypatch.setattr(animal.animal_scanner, "discover_horse_tiers", lambda c: [])
    monkeypatch.setattr(animal.animal_scanner, "discover_horse_traits", lambda c: [])
    monkeypatch.setattr(animal.animal_scanner, "discover_quest_animals", lambda c: [])

    class Registry:
        calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    registry = Registry()
    result = animal.index(tmp_path, registry)
    assert result["skills"] == (tmp_path / "skill.json",)
    assert registry.calls[0][0][:3] == (tmp_path / "skill.json", "animal", "skill")
