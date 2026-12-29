"""Quest-domain indexing."""

import logging
from pathlib import Path

from ..cache.item import AssetCache
from ..cache.quest import QuestCache
from ..slug import slugify
from .quest_scanner import discover_quests


def index(assets_root, registry):
    cache = QuestCache(assets_root)
    asset_cache = AssetCache(assets_root)
    quests = discover_quests(
        assets_root,
        cache=cache,
        asset_cache=asset_cache,
    )
    _resolve_required_quests(quests)
    logging.getLogger(__name__).info(
        "Quests indexed: %s", sum(len(values) for values in quests.values())
    )
    docs = Path(assets_root).parent / "docs" / "quests"
    for category, values in quests.items():
        for quest in values:
            destination = docs / category.lower()
            slugs = [slugify(part) for part in quest.relative_path]
            slugs = [slug for slug in slugs if slug]
            if slugs:
                destination = destination.joinpath(*slugs).with_suffix(".md")
            else:
                destination = destination.with_suffix(".md")
            registry.register(
                quest.source,
                "quest",
                quest.title,
                destination,
                authoritative=True,
            )
            npc_references = dict(
                (asset_path, name)
                for name, asset_path in zip(
                    quest.required_npcs,
                    quest.required_npc_asset_paths,
                )
                if asset_path
            )
            if quest.giver_asset_path:
                npc_references.setdefault(quest.giver_asset_path, quest.giver)
            for step in quest.steps:
                if step.npc_asset_path:
                    npc_references.setdefault(step.npc_asset_path, step.npc)
            for asset_path, name in npc_references.items():
                registry.register(asset_path, "npc", name)
    return {"quests": quests}


def _resolve_required_quests(quests_by_category):
    from dataclasses import replace

    titles = {
        quest.name.casefold(): quest.title
        for quests in quests_by_category.values()
        for quest in quests
    }
    for quests in quests_by_category.values():
        for index, quest in enumerate(quests):
            quests[index] = replace(
                quest,
                required_quests=tuple(
                    titles.get(name.casefold(), name) for name in quest.required_quests
                ),
            )
