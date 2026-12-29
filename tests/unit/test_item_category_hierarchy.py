from pathlib import Path

import pytest

from generator.indexer.item_category import CategoryIndex, CategoryNode

pytestmark = pytest.mark.unit


def test_category_index_tracks_nested_groups_and_leaf_descendants():
    root = CategoryNode(
        "root",
        "Group",
        "Equipment",
        Path("root.json"),
        None,
        True,
        children=("weapons",),
    )
    weapons = CategoryNode(
        "weapons",
        "Group",
        "Weapons",
        Path("weapons.json"),
        "root",
        True,
        children=("swords", "bows"),
    )
    swords = CategoryNode(
        "swords", "Category", "Swords", Path("swords.json"), "weapons", False
    )
    bows = CategoryNode("bows", "Category", "Bows", Path("bows.json"), "weapons", False)

    index = CategoryIndex({node.key: node for node in (root, weapons, swords, bows)})

    assert [node.key for node in index.roots()] == ["root"]
    assert root.descendant_categories == ("swords", "bows")
    assert weapons.descendant_categories == ("swords", "bows")
    assert swords.group_ancestors == ("root", "weapons")
    assert index.group_for(swords) is weapons
    assert [node.key for node in index.children(weapons)] == ["bows", "swords"]
    assert [node.key for node in index.children(root, categories_only=False)] == [
        "weapons"
    ]


def test_category_reference_rejects_ambiguous_class_names():
    first = CategoryNode("one", "Weapon_C", "Weapons A", Path("one.json"), None, False)
    second = CategoryNode("two", "Weapon", "Weapons B", Path("two.json"), None, False)
    index = CategoryIndex({"one": first, "two": second})

    reference = {"ObjectName": "BlueprintGeneratedClass'Weapon_C'"}
    assert index.resolve_ref(reference) is None
