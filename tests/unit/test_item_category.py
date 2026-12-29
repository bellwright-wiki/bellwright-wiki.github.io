from pathlib import Path

import pytest

from generator.indexer.item_category import (
    CategoryIndex,
    CategoryNode,
    name_for,
    normalize_key,
    reference,
)

pytestmark = pytest.mark.unit


def test_category_index_builds_hierarchy_and_resolves_references():
    root = CategoryNode(
        "root",
        "MistItemCategoryGroup",
        "Equipment",
        Path("root.json"),
        None,
        True,
        children=("weapons",),
    )
    child = CategoryNode(
        "weapons", "MistItemCategory", "Weapons", Path("weapons.json"), "root", False
    )
    index = CategoryIndex({"root": root, "weapons": child})
    assert index.roots() == [root]
    assert child.group_ancestors == ("root",)
    assert index.children(root) == [child]
    assert normalize_key("Weapon_C") == "weapon"


def test_category_reference_and_name_helpers_handle_missing_data():
    assert reference({"ObjectPath": "/Game/Categories/Weapons.Weapons"})
    assert name_for({"Properties": {"Name": {"LocalizedString": "Tools"}}}) == "Tools"
