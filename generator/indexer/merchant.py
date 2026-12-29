"""Merchant-domain indexing."""

from ..cache.merchant import MerchantCache
from ..slug import slugify
from .merchant_scanner import discover_merchants


def index(assets_root, registry):
    cache = MerchantCache(assets_root)
    unresolved = []
    merchants = discover_merchants(cache, unresolved)

    for merchant in merchants:
        source = merchant.get("source")
        if source:
            display_name = merchant.get("name") or merchant.get(
                "profession", "Merchant"
            )
            profession = merchant.get("profession", "")
            if profession:
                destination = (
                    assets_root.parent
                    / "docs"
                    / "merchants"
                    / f"{slugify(profession, 'unknown')}.md"
                )
                registry.register(
                    source,
                    "merchant",
                    display_name,
                    destination,
                    authoritative=True,
                )
            else:
                registry.register(source, "merchant", display_name, authoritative=True)
        for offer in merchant.get("offers", []):
            asset_path = offer.get("asset_path")
            if asset_path:
                registry.register(asset_path, "item", offer.get("item", "Item"))
    return {"merchants": merchants, "unresolved": unresolved}
