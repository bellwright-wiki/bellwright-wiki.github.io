import pytest

pytestmark = pytest.mark.unit

from generator.indexer import item


def test_item_indexer_registers_items_as_authoritative(monkeypatch, tmp_path):
    source = tmp_path / "Sword.json"

    class Cache:
        def __init__(self, root):
            self.root = root

    class Categories:
        nodes = {}

        @classmethod
        def from_assets(cls, cache):
            return cls()

    item_obj = type(
        "Item",
        (),
        {"path": source, "name": "Sword", "stem": "Sword", "category_key": "weapons"},
    )()
    monkeypatch.setattr(item, "AssetCache", Cache)
    monkeypatch.setattr(item, "CategoryIndex", Categories)
    monkeypatch.setattr(item, "discover_items", lambda *a: [item_obj])
    monkeypatch.setattr(item, "load_broken_relationships", lambda c: {})
    monkeypatch.setattr(
        "generator.indexer.item_paths.item_output_paths",
        lambda *a: {source: tmp_path / "sword.md"},
    )

    class Registry:
        calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    registry = Registry()
    result = item.index(tmp_path, registry)
    assert result["items"] == [item_obj]
    assert registry.calls[0][1]["authoritative"] is True
