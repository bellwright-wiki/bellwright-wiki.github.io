"""Pre-resolved item references shared with the rendering phase."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..cache.item import game_path


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze(item) for item in value)
    return value


@dataclass(frozen=True, slots=True)
class IndexedAssetReference:
    """An asset reference resolved and loaded during indexing."""

    object_path: str
    asset_path: Path | None
    properties: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "properties", _freeze(dict(self.properties)))


class IndexedAssetReferences:
    """Immutable reference records; resolving a reference never performs I/O."""

    def __init__(self, references: Iterable[IndexedAssetReference] = ()) -> None:
        self._references = MappingProxyType(
            {reference.object_path: reference for reference in references}
        )

    def resolve(self, reference: Any) -> IndexedAssetReference | None:
        """Return a pre-indexed record for a serialized asset reference."""
        object_path = game_path(reference)
        return self._references.get(object_path) if object_path else None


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
