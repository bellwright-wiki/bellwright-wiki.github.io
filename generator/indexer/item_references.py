from __future__ import annotations

from pathlib import Path
from typing import Any

from ..cache.item import game_path


class IndexedAssetReferences:
    """Read-only lookup of referenced assets resolved during indexing."""

    def __init__(self) -> None:
        self._paths: dict[str, Path | None] = {}
        self._properties: dict[Path, dict[str, Any]] = {}

    def register(
        self,
        object_path: str,
        asset_path: Path | None,
        properties: dict[str, Any] | None = None,
    ) -> None:
        self._paths[object_path] = asset_path

        if asset_path is not None:
            self._properties[asset_path] = properties or {}

    def game_object(self, object_path: str) -> Path | None:
        """Return a path resolved during indexing, without searching assets."""
        return self._paths.get(object_path)

    def properties(self, asset_path: Path) -> dict[str, Any]:
        """Return properties loaded during indexing, without reading files."""
        return self._properties.get(asset_path, {})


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
    indexed = IndexedAssetReferences()

    for item in items:
        for reference in _references(item.properties):
            object_path = game_path(reference)

            if not object_path or object_path in indexed._paths:
                continue

            asset_path = cache.game_object(object_path)

            if asset_path is None:
                indexed.register(object_path, None)
                continue

            indexed.register(
                object_path,
                asset_path,
                cache.properties(asset_path),
            )

    return indexed
