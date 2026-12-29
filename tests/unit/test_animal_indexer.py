from pathlib import Path

import pytest

from generator.indexer import animal
from generator.indexer.animal_model import (
    HorseBreed,
    HorseTier,
    HorseTrait,
    Livestock,
    QuestAnimal,
)

pytestmark = pytest.mark.unit


def test_animal_indexer_registers_sources_and_prepares_render_data(
    monkeypatch,
    tmp_path,
):
    skill_path = tmp_path / "skills" / "Cow" / "CowSkills.json"
    equipment_path = tmp_path / "equipment" / "CowEquipment.json"
    facility_path = tmp_path / "facilities" / "CowHusbandryFacility.json"
    animal_path = tmp_path / "animals" / "CowTemplate.json"

    skill_properties = {
        "SkillLevels": [
            {
                "Key": "Skills::Herding",
                "Value": {"Min": 1, "Max": 3},
            }
        ],
        "PotentialMaxSkillLevels": [
            {
                "Key": "Skills::Herding",
                "Value": 5,
            }
        ],
    }
    equipment_properties = {
        "InventoryItems": [
            {
                "ItemTemplate": "/Game/Items/Meat.Meat_C",
                "Chance": 0.5,
                "AmountRange": {"Min": 1, "Max": 3},
            }
        ]
    }
    facility_properties = {
        "FacilityName": "Cow Barn",
        "ConsumedItem": "/Game/Items/Straw.Straw_C",
        "PossibleOutputs": [
            {
                "Key": "/Game/Items/Manure.Manure_C",
                "Value": 2,
            }
        ],
        "InvestmentCost": 10,
        "ConstructionPointsCost": 4,
    }
    animal_properties = {
        "Icon": {
            "ObjectPath": "/Game/Icons/Cow.Cow",
        }
    }

    class Cache:
        def __init__(self, root):
            self.animals_root = tmp_path / "animals"
            self.properties_by_path = {
                skill_path: skill_properties,
                equipment_path: equipment_properties,
                facility_path: facility_properties,
                animal_path: animal_properties,
            }
            self.registered_objects = []

        def animal_skill_templates(self):
            return (skill_path,)

        def animal_equipment_templates(self):
            return (equipment_path,)

        def husbandry_facilities(self):
            return (facility_path,)

        def animal_templates(self):
            return (animal_path,)

        def horse_breeds(self):
            return ()

        def horse_tiers(self):
            return ()

        def horse_traits(self):
            return ()

        def quest_animals(self):
            return ()

        def properties(self, path):
            return self.properties_by_path.get(path, {})

        def objects(self, path):
            self.registered_objects.append(path)
            return []

    monkeypatch.setattr(animal, "AnimalCache", Cache)
    monkeypatch.setattr(
        animal.animal_scanner,
        "discover_livestock",
        lambda cache: [
            Livestock(
                name="Cow",
                price=100,
                properties=animal_properties,
            )
        ],
    )
    monkeypatch.setattr(
        animal.animal_scanner,
        "discover_horse_breeds",
        lambda cache: [HorseBreed(name="Arabian")],
    )
    monkeypatch.setattr(
        animal.animal_scanner,
        "discover_horse_tiers",
        lambda cache: [HorseTier(breed="Arabian", tier="1")],
    )
    monkeypatch.setattr(
        animal.animal_scanner,
        "discover_horse_traits",
        lambda cache: [
            HorseTrait(
                name="Brave",
                description="A brave horse.",
                effects=("Speed: ×1.2",),
                properties={
                    "Icon": {"ObjectPath": "/Game/Icons/Brave.Brave"},
                    "Polarity": "TraitPolarity::Positive",
                    "IncompatibleTraits": [
                        "/Game/Traits/Fearful.FearfulHorseTrait_C",
                        "/Game/Traits/Fearful.FearfulHorseTrait_C",
                    ],
                },
            )
        ],
    )
    monkeypatch.setattr(
        animal.animal_scanner,
        "discover_quest_animals",
        lambda cache: [QuestAnimal(name="Quest Cow")],
    )

    class Registry:
        def __init__(self):
            self.calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    registry = Registry()
    result = animal.index(tmp_path, registry)

    assert result["livestock"][0].name == "Cow"
    assert result["livestock_icons"] == {
        "Cow": animal_properties["Icon"] and {"Icon": animal_properties["Icon"]}
    }

    assert result["breeds"][0].name == "Arabian"
    assert result["tiers"][0].tier == "1"
    assert result["quest_animals"][0].name == "Quest Cow"

    assert result["livestock_facilities"] == [
        {
            "Facility": "Cow Barn",
            "Consumed item": "Straw",
            "Consumed item asset_path": "/Game/Items/Straw",
            "Configured possible outputs": "Manure × 2",
            "Configured possible outputs references": [
                {"name": "Manure", "asset_path": "/Game/Items/Manure", "amount": 2}
            ],
            "Investment cost": 10,
            "Construction points": 4,
        }
    ]

    assert result["skill_rows"] == [
        {
            "Icon properties": {"Icon": animal_properties["Icon"]},
            "Animal": "Cow",
            "Skill template": "CowSkills",
            "Skills": "Herding: 1–3 max 5",
        }
    ]
    assert result["skills_count"] == 1

    assert result["inventory_equipment_rows"] == [
        {
            "Equipment template": "CowEquipment",
            "Item": "Meat",
            "Item asset_path": "/Game/Items/Meat",
            "Chance": "50%",
            "Amount": "1–3",
        }
    ]
    assert result["horse_equipment_rows"] == []
    assert result["equipment_count"] == 1

    assert result["trait_rows"] == [
        {
            "Icon properties": {"Icon": {"ObjectPath": "/Game/Icons/Brave.Brave"}},
            "Trait": "Brave",
            "Polarity": "Positive",
            "Description": "A brave horse.",
            "Effects": "Speed: ×1.2",
            "Incompatible traits": "Fearful",
        }
    ]

    registered_paths = {args[0] for args, _ in registry.calls}
    assert registered_paths == {
        skill_path,
        equipment_path,
        facility_path,
        animal_path,
    }
    assert all(kwargs == {"authoritative": True} for _, kwargs in registry.calls)


def test_animal_indexer_separates_horse_husbandry_facilities(
    monkeypatch,
    tmp_path,
):
    horse_facility = tmp_path / "HorseBreedingHusbandryFacility.json"

    class Cache:
        def __init__(self, root):
            self.animals_root = tmp_path
            self.paths = {
                horse_facility: {
                    "FacilityName": "Horse Breeding",
                    "ConsumedItem": "/Game/Items/Feed.Feed_C",
                    "PossibleOutputs": [],
                }
            }

        def animal_skill_templates(self):
            return ()

        def animal_equipment_templates(self):
            return ()

        def husbandry_facilities(self):
            return (horse_facility,)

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

        def properties(self, path):
            return self.paths.get(path, {})

        def objects(self, path):
            return []

    monkeypatch.setattr(animal, "AnimalCache", Cache)

    for name in (
        "discover_livestock",
        "discover_horse_breeds",
        "discover_horse_tiers",
        "discover_horse_traits",
        "discover_quest_animals",
    ):
        monkeypatch.setattr(
            animal.animal_scanner,
            name,
            lambda cache: [],
        )

    class Registry:
        def register(self, *args, **kwargs):
            pass

    result = animal.index(tmp_path, Registry())

    assert result["livestock_facilities"] == []
    assert result["horse_facilities"] == [
        {
            "Facility": "Horse Breeding",
            "Consumed item": "Feed",
            "Consumed item asset_path": "/Game/Items/Feed",
            "Configured possible outputs": "",
            "Configured possible outputs references": [],
            "Investment cost": "",
            "Construction points": "",
        }
    ]


def test_horse_trait_references_resolve_to_canonical_names():
    class Cache:
        def horse_traits(self):
            return (
                Path("HotBloodedHorseTrait.json"),
                Path("ColdBloodedHorseTrait.json"),
            )

    traits = [
        HorseTrait(
            name="Hot-blooded",
            properties={
                "IncompatibleTraits": [
                    {
                        "AssetPathName": (
                            "/Game/Mist/Data/Traits/Horse/"
                            "ColdBloodedHorseTrait.ColdBloodedHorseTrait"
                        )
                    }
                ]
            },
        ),
        HorseTrait(
            name="Cold-blooded",
            properties={
                "IncompatibleTraits": [
                    {
                        "AssetPathName": (
                            "/Game/Mist/Data/Traits/Horse/"
                            "HotBloodedHorseTrait.HotBloodedHorseTrait"
                        )
                    }
                ]
            },
        ),
    ]

    trait_names = animal._trait_name_lookup(Cache(), traits)

    breeds = animal._resolve_default_traits(
        [
            HorseBreed(
                name="Courser",
                default_traits=("HotBlooded", "ColdBlooded"),
            )
        ],
        trait_names,
    )

    rows = animal._trait_rows(traits, trait_names)

    assert breeds[0].default_traits == (
        "Hot-blooded",
        "Cold-blooded",
    )

    assert rows[0]["Incompatible traits"] == "Cold-blooded"
    assert rows[1]["Incompatible traits"] == "Hot-blooded"


def test_horse_trait_resolution_preserves_unknown_references():
    class Cache:
        def horse_traits(self):
            return (Path("HotBloodedHorseTrait.json"),)

    traits = [
        HorseTrait(
            name="Hot-blooded",
            properties={
                "IncompatibleTraits": [
                    "/Game/Traits/Horse/UnknownHorseTrait.UnknownHorseTrait"
                ]
            },
        )
    ]

    trait_names = animal._trait_name_lookup(Cache(), traits)

    breeds = animal._resolve_default_traits(
        [
            HorseBreed(
                name="Courser",
                default_traits=("UnknownTrait",),
            )
        ],
        trait_names,
    )

    rows = animal._trait_rows(traits, trait_names)

    assert breeds[0].default_traits == ("UnknownTrait",)
    assert rows[0]["Incompatible traits"] == "Unknown"
