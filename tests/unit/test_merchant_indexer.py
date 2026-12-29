import pytest

from generator.indexer import merchant

pytestmark = pytest.mark.unit


def test_merchant_indexer_registers_merchants_and_offer_items(monkeypatch, tmp_path):
    source = tmp_path / "Trader.json"

    class Cache:
        def __init__(self, root):
            pass

    monkeypatch.setattr(merchant, "MerchantCache", Cache)
    monkeypatch.setattr(
        merchant,
        "discover_merchants",
        lambda cache, unresolved: [
            {
                "source": source,
                "name": "Trader",
                "profession": "Smith",
                "offers": [{"asset_path": "Sword", "item": "Sword"}],
            }
        ],
    )

    class Registry:
        calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    registry = Registry()
    result = merchant.index(tmp_path, registry)
    assert result == {
        "merchants": [
            {
                "source": source,
                "name": "Trader",
                "profession": "Smith",
                "offers": [{"asset_path": "Sword", "item": "Sword"}],
            }
        ],
        "unresolved": [],
    }
    assert "cache" not in result
    assert registry.calls == [
        (
            (
                source,
                "merchant",
                "Trader",
                tmp_path.parent / "docs" / "merchants" / "smith.md",
            ),
            {"authoritative": True},
        ),
        (("Sword", "item", "Sword"), {}),
    ]
