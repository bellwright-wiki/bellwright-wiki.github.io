import pytest

from generator.cache.merchant import MerchantCache

pytestmark = pytest.mark.unit


def test_merchant_cache_handles_empty_asset_tree_and_unresolvable_refs(tmp_path):
    cache = MerchantCache(tmp_path)
    assert cache.npc_templates() == ()
    assert cache.referenced_asset("/NotGame/SomeAsset") is None
    assert cache.table_rows(tmp_path / "missing.json") == {}


def test_merchant_cache_extracts_and_caches_offer_table_rows(monkeypatch, tmp_path):
    from generator.cache import merchant as merchant_cache

    source = tmp_path / "Offers.json"
    rows = {"RowA": {"Item": "Sword"}}
    monkeypatch.setattr(
        merchant_cache,
        "asset_path_index",
        lambda root: type("Index", (), {"paths": ()})(),
    )
    cache = MerchantCache(tmp_path)
    monkeypatch.setattr(
        cache,
        "objects",
        lambda path: [
            {
                "Type": "DataTable",
                "Properties": {
                    "RowStruct": {
                        "ObjectPath": "/Game/Structs/MistTraderRandomOfferRow."
                        "MistTraderRandomOfferRow"
                    }
                },
                "Rows": rows,
            }
        ],
    )
    assert cache.table_rows(source) == rows
    assert cache.table_rows(source) is rows
