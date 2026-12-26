import pytest

pytestmark = pytest.mark.unit

from pathlib import Path

from generator.indexer.item_category import CategoryIndex, CategoryNode
from generator.indexer.item_model import Item
from generator.indexer.item_paths import index_slug, item_output_paths


def test_item_paths_generate_stable_unique_slugged_outputs(tmp_path):
    node = CategoryNode(
        "tools", "MistItemCategory", "Hand Tools", Path("tools.json"), None, False
    )
    index = CategoryIndex({"tools": node})
    items = [
        Item(Path("a.json"), "", "tools", "Hand Tools", None, None, "Iron Axe"),
        Item(Path("b.json"), "", "tools", "Hand Tools", None, None, "Iron Axe"),
    ]
    outputs = item_output_paths(index, {"tools": items}, {}, tmp_path)
    assert outputs[Path("a.json")].name == "iron-axe.md"
    assert outputs[Path("b.json")].name == "iron-axe-b.md"
    assert len(set(outputs.values())) == 2
    assert index_slug("  A & B! ") == "a-b"
