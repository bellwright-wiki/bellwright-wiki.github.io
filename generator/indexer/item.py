"""Item indexing, category construction, and authoritative entity registration."""

from __future__ import annotations

import logging
from collections import defaultdict
from pathlib import Path

from ..cache.item import AssetCache
from .item_category import CategoryIndex
from .item_paths import item_output_paths
from .item_references import index_item_references
from .item_scanner import discover_items, load_broken_relationships

logger = logging.getLogger(__name__)


def index(assets_root: Path, registry):
    cache = AssetCache(assets_root)

    category_index = CategoryIndex.from_assets(cache)
    unresolved: list[str] = []
    items = list(discover_items(cache, category_index, unresolved))

    relationships = load_broken_relationships(cache)
    by_parent: dict[str, str] = {}
    by_broken: dict[str, str] = {}

    for broken, (damaged, parent) in relationships.items():
        damaged = damaged or broken

        if parent:
            by_parent[parent] = damaged

        by_broken[damaged] = parent

    for item in items:
        item.damaged_item = by_parent.get(item.stem, "")
        item.unbroken_parent = by_broken.get(item.stem, "")

    by_category = defaultdict(list)

    for item in items:
        by_category[item.category_key].append(item)

    populated_categories = {
        node.key: tuple(
            category_index.nodes[key]
            for key in node.descendant_categories
            if by_category.get(key)
        )
        for node in category_index.nodes.values()
        if node.is_group
    }

    item_outputs = item_output_paths(
        category_index,
        by_category,
        populated_categories,
        assets_root.parent / "docs",
    )

    for item in items:
        # Register the asset-relative path, not the host filesystem path.
        # Quest and other cross-domain references use Unreal /Game paths,
        # which normalize to the same Bellwright/Content/... identifier.
        registry.register(
            item.path.relative_to(assets_root),
            "item",
            item.name or item.stem,
            item_outputs.get(item.path),
            authoritative=True,
        )

    # Resolve all cross-asset references before the rendering phase.
    asset_references = index_item_references(cache, items)

    logger.info("Item definitions indexed: %s", len(items))

    if unresolved:
        logger.warning(
            "Skipped %s item definitions due to invalid or unresolved categories",
            len(unresolved),
        )

        for path in unresolved:
            logger.warning("  %s", path)

    return {
        "category_index": category_index,
        "items": items,
        "by_category": by_category,
        "populated_categories": populated_categories,
        "item_outputs": item_outputs,
        "unresolved": unresolved,
        # The renderer receives only pre-resolved, read-only reference records.
        "asset_references": asset_references,
    }
