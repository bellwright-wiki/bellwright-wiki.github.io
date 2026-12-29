from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from generator.indexer.item_category import CategoryIndex, CategoryNode
from generator.model.animal import (
    HorseBreed,
    HorseTier,
    HorseTrait,
    Livestock,
    QuestAnimal,
)
from generator.model.item_references import (
    IndexedAssetReference,
    IndexedAssetReferences,
)
from generator.model.quest import (
    Quest,
    QuestItem,
    QuestNode,
    QuestReward,
    QuestStep,
)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("model", "attribute"),
    [
        (Livestock(name="Cow"), "name"),
        (HorseBreed(name="Arabian"), "name"),
        (HorseTier(breed="Arabian", tier="1"), "breed"),
        (HorseTrait(name="Brave"), "name"),
        (QuestAnimal(name="Quest Cow"), "name"),
        (QuestItem(name="Iron", min_amount=1, max_amount=1), "name"),
        (
            QuestReward(name="Coins", min_amount=1, max_amount=1),
            "name",
        ),
        (
            QuestStep(name="Collect supplies", source=Path("step.json")),
            "name",
        ),
        (
            Quest(
                name="TestQuest",
                category="Main",
                source=Path("quest.json"),
                relative_path=("TestQuest",),
                title="Test Quest",
            ),
            "name",
        ),
        (QuestNode(name="Main"), "name"),
        (
            IndexedAssetReference(
                object_path="/Game/Items/Iron.Iron",
                asset_path=None,
                properties={},
            ),
            "object_path",
        ),
        (
            IndexedAssetReferences(),
            "_references",
        ),
        (
            CategoryNode(
                key="weapons",
                class_name="MistItemCategory",
                title="Weapons",
                path=Path("weapons.json"),
                parent_key=None,
                is_group=False,
            ),
            "title",
        ),
    ],
)
def test_renderer_models_reject_attribute_reassignment(model, attribute):
    value = getattr(model, attribute)

    with pytest.raises(FrozenInstanceError):
        setattr(model, attribute, value)


@pytest.mark.unit
def test_animal_models_keep_existing_collection_representations():
    livestock = Livestock(name="Cow")
    breed = HorseBreed(name="Arabian")
    trait = HorseTrait(name="Brave")

    assert isinstance(livestock.properties, dict)
    assert isinstance(breed.stats, dict)
    assert isinstance(trait.properties, dict)


@pytest.mark.unit
def test_quest_node_rejects_attribute_reassignment():
    node = QuestNode(name="Main")

    with pytest.raises(FrozenInstanceError):
        node.quest = None

    with pytest.raises(FrozenInstanceError):
        node.children = {}


@pytest.mark.unit
def test_indexed_asset_reference_keeps_nested_properties_shallowly_mutable():
    properties = {"Nested": {"value": 1}}
    reference = IndexedAssetReference(
        object_path="/Game/Items/Iron.Iron",
        asset_path=None,
        properties=properties,
    )

    properties["Nested"]["value"] = 2

    assert reference.properties["Nested"]["value"] == 2


@pytest.mark.unit
def test_category_node_rejects_attribute_reassignment():
    node = CategoryNode(
        key="weapons",
        class_name="MistItemCategory",
        title="Weapons",
        path=Path("weapons.json"),
        parent_key=None,
        is_group=False,
    )

    with pytest.raises(FrozenInstanceError):
        node.title = "Tools"


@pytest.mark.unit
def test_category_index_rejects_attribute_reassignment():
    index = CategoryIndex({})

    with pytest.raises(FrozenInstanceError):
        index.nodes = {}

    with pytest.raises(FrozenInstanceError):
        index.by_class = {}
