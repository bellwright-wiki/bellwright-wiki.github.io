from pathlib import Path

from .cache import MerchantCache
from .markdown import write_merchant_pages
from .scanner import discover_merchants


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: dict,
) -> dict:
    """Generate one documentation page for each merchant type."""
    del icon_out, icon_index

    merchants = discover_merchants(MerchantCache(assets))
    pages = write_merchant_pages(docs, merchants)

    print(f"INFO: Merchants indexed: {len(merchants)} across {len(pages)} types")

    return {
        "title": "Merchants",
        "pages": pages,
    }
