from pathlib import Path

import pytest

from generator.indexer.animal_scanner import (
    _trait_effects,
    discover_horse_breeds,
    discover_livestock,
)

pytestmark = pytest.mark.unit


class Cache:
    def __init__(self, entries):
        self.entries = entries

    def animal_templates(self):
        return tuple(Path(k) for k in self.entries)

    def horse_breeds(self):
        return tuple(Path(k) for k in self.entries)

    def properties(self, path):
        return self.entries[str(path)]


def test_livestock_scanner_uses_localized_names_and_fallbacks():
    cache = Cache(
        {"CowTemplate": {"Name": {"LocalizedString": " Dairy Cow "}, "ManureAmount": 2}}
    )
    (item,) = discover_livestock(cache)
    assert item.name == "Dairy Cow"
    assert item.manure_amount == 2


def test_horse_breed_scanner_resolves_traits_and_standard_stats():
    cache = Cache(
        {
            "ArabianBreed": {
                "Standard": {"Speed": 4},
                "Traits": ["/Game/Trait/BraveHorseTrait.BraveHorseTrait_C"],
            }
        }
    )
    (breed,) = discover_horse_breeds(cache)
    assert breed.stats == {"Speed": 4}
    assert breed.default_traits == ("Brave",)


def test_trait_effects_ignores_malformed_modifiers_and_formats_values():
    effects = _trait_effects(
        {
            "StatModifiers": [
                {"Key": "Stats::Speed", "Value": {"Multiplier": 1.2, "Additive": 2}},
                None,
            ],
            "Heritability": 0.25,
        },
        {},
    )
    assert "Speed: ×1.2 +2" in effects
    assert "Heritability: 25%" in effects
