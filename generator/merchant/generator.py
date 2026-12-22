from collections import Counter
from pathlib import Path
from typing import Any

from .. import icon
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
    unresolved_professions: list[str] = []

    merchants = discover_merchants(
        MerchantCache(assets),
        unresolved_professions,
    )

    copied_icons: dict[Path, Path] = {}

    for merchant in merchants:
        for offer in merchant["offers"]:
            properties = offer.get("icon_properties", {})
            icon_path = icon.find_icon(properties, icon_index)

            if icon_path is None:
                offer["icon"] = ""
                continue

            destination = copied_icons.get(icon_path)

            if destination is None:
                destination = icon.copy_icon(icon_path, icon_out)
                copied_icons[icon_path] = destination

            offer["icon"] = (
                f'<img src="../assets/icons/{destination.name}" '
                f'alt="{offer["item"]}" width="48">'
            )

    if unresolved_professions:
        print(
            "WARNING: Unresolved merchant profession references: "
            f"{len(unresolved_professions)}"
        )

        for reference in unresolved_professions:
            print(f"WARNING:   {reference}")

    pages = write_merchant_pages(docs, merchants)
    merchant_counts = Counter(merchant["profession"] for merchant in merchants)

    print(f"INFO: Merchants indexed: {len(merchants)} across {len(pages)} professions")

    for page in pages:
        profession = page["title"]
        count = merchant_counts.get(profession, 0)
        print(f"INFO: Generated {page['slug']}.md ({count} merchants)")

    return {
        "title": "Merchants",
        "pages": pages,
    }
