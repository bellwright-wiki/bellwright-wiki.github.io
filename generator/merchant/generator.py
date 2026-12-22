from pathlib import Path
from typing import Any

from .cache import MerchantCache
from .markdown import write_merchant_pages
from .scanner import discover_merchants


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: dict,
) -> dict[str, Any]:
    """Generate documentation pages for merchant professions."""
    merchants = discover_merchants(MerchantCache(assets))
    pages = write_merchant_pages(docs, merchants)

    print(f"INFO: Merchants indexed: {len(merchants)} across {len(pages)} professions")

    return {
        "title": "Merchants",
        "pages": pages,
    }
