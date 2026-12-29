"""Index external references required by item rendering schemas."""

from __future__ import annotations

from typing import Any

from ..cache.item import game_path
from ..model.item_references import IndexedAssetReference, IndexedAssetReferences


def _references(properties: dict[str, Any]):
    for key in (
        "StatusEffects",
        "ActiveFoodStatusEffects",
    ):
        values = properties.get(key)

        if isinstance(values, list):
            yield from values

    knowledge_effect = properties.get("KnowledgeItemStatusEffect")

    if knowledge_effect is not None:
        yield knowledge_effect

    recipes = properties.get("InstancedRecipes")

    if isinstance(recipes, list):
        for recipe in recipes:
            if not isinstance(recipe, dict):
                continue

            inputs = recipe.get("Inputs")

            if isinstance(inputs, list):
                for ingredient in inputs:
                    if isinstance(ingredient, dict):
                        yield ingredient.get("Key")

            unlock = recipe.get("RequiredUnlockable")

            if unlock is not None:
                yield unlock

    loot = properties.get("Loot")
    outputs = loot.get("Outputs") if isinstance(loot, dict) else None

    if isinstance(outputs, list):
        for output in outputs:
            if isinstance(output, dict):
                yield output.get("ItemClass")


def index_item_references(cache, items) -> IndexedAssetReferences:
    """Resolve every external asset reference used by item render schemas."""
    indexed: dict[str, IndexedAssetReference] = {}

    for item in items:
        for reference in _references(item.properties):
            object_path = game_path(reference)

            if not object_path or object_path in indexed:
                continue

            asset_path = cache.game_object(object_path)

            if asset_path is None:
                indexed[object_path] = IndexedAssetReference(object_path, None, {})
                continue

            indexed[object_path] = IndexedAssetReference(
                object_path,
                asset_path,
                cache.properties(asset_path),
            )

    return IndexedAssetReferences(indexed.values())
