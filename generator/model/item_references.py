"""Immutable item-reference records shared between indexing and rendering."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..asset_reference import game_path


@dataclass(frozen=True, slots=True)
class IndexedAssetReference:
    """An asset reference resolved and loaded during indexing."""

    object_path: str
    asset_path: Path | None
    properties: Mapping[str, Any]


@dataclass(frozen=True, slots=True, init=False)
class IndexedAssetReferences:
    """Lookup for pre-indexed references; resolving never performs I/O."""

    _references: Mapping[str, IndexedAssetReference] = field(repr=False)

    def __init__(self, references: Iterable[IndexedAssetReference] = ()) -> None:
        object.__setattr__(
            self,
            "_references",
            {reference.object_path: reference for reference in references},
        )

    def resolve(self, reference: Any) -> IndexedAssetReference | None:
        """Return a pre-indexed record for a serialized asset reference."""
        object_path = game_path(reference)
        return self._references.get(object_path) if object_path else None
