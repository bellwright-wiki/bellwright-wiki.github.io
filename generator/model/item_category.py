"""Renderer-facing contract for the completed item category index."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol


class CategoryNode(Protocol):
    key: str
    class_name: str
    title: str
    is_group: bool
    group_ancestors: tuple[str, ...]


class CategoryIndex(Protocol):
    nodes: Mapping[str, CategoryNode]

    def children(
        self,
        node: CategoryNode,
        categories_only: bool = True,
    ) -> list[CategoryNode]: ...

    def roots(self) -> list[CategoryNode]: ...

    @staticmethod
    def slug(title: str) -> str: ...
