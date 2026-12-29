"""Read-only renderer-facing contracts for item category indexing."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol


class CategoryNode(Protocol):
    @property
    def key(self) -> str: ...

    @property
    def class_name(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def is_group(self) -> bool: ...

    @property
    def group_ancestors(self) -> tuple[str, ...]: ...


class CategoryIndex(Protocol):
    @property
    def nodes(self) -> Mapping[str, CategoryNode]: ...

    def children(
        self,
        node: CategoryNode,
        categories_only: bool = True,
    ) -> list[CategoryNode]: ...

    def roots(self) -> list[CategoryNode]: ...

    @staticmethod
    def slug(title: str) -> str: ...
