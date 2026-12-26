from __future__ import annotations

from pathlib import Path

import pytest

from generator.entity import EntityRegistry
from generator.indexer import animal, character, item, merchant, quest

pytestmark = [pytest.mark.integration, pytest.mark.assets]


@pytest.fixture(scope="module")
def indexed_domains(assets_root: Path):
    registry = EntityRegistry()
    results = {}
    for name, indexer in (
        ("animals", animal.index),
        ("characters", character.index),
        ("items", item.index),
        ("merchants", merchant.index),
        ("quests", quest.index),
    ):
        results[name] = indexer(assets_root, registry)
    return results, registry


def test_real_game_assets_are_discovered_across_domains(indexed_domains):
    results, registry = indexed_domains

    assert len(results["animals"]["livestock"]) >= 5
    assert len(results["animals"]["breeds"]) >= 4
    assert len(results["animals"]["traits"]) >= 30
    assert len(results["characters"]["data"]) >= 4
    assert len(results["items"]["items"]) >= 900
    assert len(results["items"]["by_category"]) >= 20
    assert sum(map(len, results["quests"]["quests"].values())) >= 200
    assert results["merchants"]["unresolved"] == []
    assert len(registry.values()) > 2_000


def test_merchant_index_discovers_real_npc_profiles_and_offers(indexed_domains):
    results, _ = indexed_domains
    merchants = results["merchants"]["merchants"]
    by_title = {entry["title"]: entry for entry in merchants}

    assert len(merchants) >= 50
    assert results["merchants"]["unresolved"] == []

    animal_merchant = by_title["Crasmere Animal Mechant"]
    assert animal_merchant["npc"] == "Charles Reinold"
    assert animal_merchant["profession"] == "Animal Merchant"
    assert animal_merchant["location"] == "Crasmere"
    assert {offer["item"] for offer in animal_merchant["offers"]} >= {
        "Chicken",
        "Goose",
    }
    assert all(offer["action"] == "Sells" for offer in animal_merchant["offers"])

    herbalist = by_title["Aleks Amanita Herbalist Hermit"]
    assert herbalist["npc"] == "Aleks Amanita"
    assert herbalist["profession"] == "Herbalist"
    assert herbalist["location"] == "Hermit"
    garlic_offer = next(
        offer for offer in herbalist["offers"] if offer["item"] == "Garlic"
    )
    assert garlic_offer["action"] == "Buys"
    assert garlic_offer["quantity"] == "3–10"
    assert garlic_offer["price"] == 10


def test_item_index_registers_every_discovered_item_as_authoritative(
    indexed_domains,
):
    results, registry = indexed_domains
    items = results["items"]["items"]

    assert len(results["items"]["item_outputs"]) == len(items)
    for item_data in items:
        entity = registry.get(item_data.path)
        assert entity is not None
        assert entity.authoritative is True
        assert entity.display_name == (item_data.name or item_data.stem)
        assert entity.destination == results["items"]["item_outputs"][item_data.path]


def test_quest_index_resolves_required_quest_titles(indexed_domains):
    results, _ = indexed_domains
    quests_by_category = results["quests"]["quests"]
    quests = [quest for values in quests_by_category.values() for quest in values]
    titles = {quest.title for quest in quests}

    assert len(quests) >= 200
    assert any(quest.steps for quest in quests)
    assert any(quest.rewards for quest in quests)
    requirements = [required for quest in quests for required in quest.required_quests]
    resolved = [required for required in requirements if required in titles]

    assert len(requirements) >= 150
    assert len(resolved) >= 150


def test_indexer_registration_is_independent_of_execution_order(assets_root):
    indexers = (animal.index, character.index, item.index, merchant.index, quest.index)
    registries = []

    for order in (indexers, tuple(reversed(indexers))):
        registry = EntityRegistry()
        for indexer in order:
            indexer(assets_root, registry)
        registries.append(
            {
                entity.asset_path: (
                    entity.entity_type,
                    entity.display_name,
                    entity.destination,
                    entity.authoritative,
                )
                for entity in registry.values()
            }
        )

    assert registries[0] == registries[1]


def test_cross_domain_item_references_resolve_to_authoritative_item_entities(
    indexed_domains,
):
    results, registry = indexed_domains
    quests_by_category = results["quests"]["quests"]
    references = {
        reference
        for quests in quests_by_category.values()
        for quest in quests
        for step in quest.steps
        for item in step.items
        if (reference := item.asset_path)
    }
    references.update(
        reward.asset_path
        for quests in quests_by_category.values()
        for quest in quests
        for reward in quest.rewards
        if reward.asset_path
    )

    assert len(references) >= 100
    assert all(registry.get(reference) is not None for reference in references)
    assert all(registry.get(reference).authoritative for reference in references)


def test_cross_domain_character_effects_resolve_to_indexed_status_effects(
    indexed_domains,
):
    results, _ = indexed_domains
    character_data = results["characters"]["data"]
    status_effects = character_data["status_effects"]
    linked_effects = [
        effect
        for trait in character_data["traits"]
        for effect in trait["status_effects"]
    ]

    assert linked_effects
    assert all(effect["source"] in status_effects for effect in linked_effects)


def test_item_output_destinations_are_unique_and_categories_are_indexed(
    indexed_domains,
):
    results, _ = indexed_domains
    item_data = results["items"]
    category_index = item_data["category_index"]
    items = item_data["items"]
    destinations = tuple(item_data["item_outputs"].values())

    assert len(destinations) == len(items)
    assert len(set(destinations)) == len(destinations)
    assert all(item.category_key in category_index.nodes for item in items)
    assert all(item.path in item_data["item_outputs"] for item in items)
