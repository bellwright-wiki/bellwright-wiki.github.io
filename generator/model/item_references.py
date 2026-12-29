"""Immutable item-reference records shared between indexing and rendering."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..asset_reference import game_path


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
