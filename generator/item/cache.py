from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ITEMS_ROOT = Path("Bellwright") / "Content" / "Mist" / "Data" / "Items"

IGNORED_ITEM_FOLDERS = frozenset({"BrokenItems"})
JSON_EXTENSIONS = {".json"}


def discover_json(assets_root: Path) -> Iterator[Path]:
    """Recursively yield JSON files under the specified asset directory."""
    for path in assets_root.rglob("*"):
        if path.is_file() and path.suffix.lower() in JSON_EXTENSIONS:
            yield path


class AssetCache:
    """Discover JSON assets within a configurable root and cache parsed data."""

    def __init__(
        self,
        assets_root: Path,
        discovery_root: Path | None = None,
    ):
        self.assets_root = assets_root
        self.items_root = assets_root / ITEMS_ROOT
        self.categories_root = self.items_root / "Categories"

        self.discovery_root = (
            discovery_root if discovery_root is not None else self.items_root
        )
        self.paths = tuple(discover_json(self.discovery_root))

        self._objects: dict[Path, list[dict[str, Any]]] = {}
        self._cdos: dict[Path, dict[str, Any]] = {}
        self._properties: dict[Path, dict[str, Any]] = {}
        self._template_paths: dict[Path, Path | None] = {}
        self._game_objects: dict[str, Path | None] = {}

    def objects(self, path: Path) -> list[dict[str, Any]]:
        if path not in self._objects:
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                objects: list[dict[str, Any]] = []
            else:
                if isinstance(raw, list):
                    objects = [value for value in raw if isinstance(value, dict)]
                elif isinstance(raw, dict):
                    objects = [raw]
                else:
                    objects = []

            self._objects[path] = objects

        return self._objects[path]

    def cdo(self, path: Path) -> dict[str, Any]:
        if path not in self._cdos:
            self._cdos[path] = next(
                (
                    obj
                    for obj in self.objects(path)
                    if isinstance(obj.get("Properties"), dict)
                ),
                {},
            )

        return self._cdos[path]

    def properties(self, path: Path) -> dict[str, Any]:
        if path not in self._properties:
            value = self.cdo(path).get("Properties")
            self._properties[path] = value if isinstance(value, dict) else {}

        return self._properties[path]

    def game_object(self, object_path: str) -> Path | None:
        if object_path not in self._game_objects:
            if not object_path.startswith("/Game/"):
                result = None
            else:
                relative = object_path.removeprefix("/Game/").split(".", 1)[0]
                path = (
                    self.assets_root / "Bellwright" / "Content" / (relative + ".json")
                )
                result = path if path.exists() else None

            self._game_objects[object_path] = result

        return self._game_objects[object_path]

    def template_path(self, path: Path) -> Path | None:
        if path not in self._template_paths:
            template = self.cdo(path).get("Template")
            object_path = game_path(template)
            self._template_paths[path] = (
                self.game_object(object_path) if object_path else None
            )

        return self._template_paths[path]

    def item_paths(self):
        for path in self.paths:
            try:
                relative = path.relative_to(self.items_root)
            except ValueError:
                continue

            if not relative.parts or relative.parts[0] in IGNORED_ITEM_FOLDERS:
                continue

            try:
                path.relative_to(self.categories_root)
            except ValueError:
                yield path

    def broken_item_paths(self):
        for path in self.paths:
            try:
                relative = path.relative_to(self.items_root)
            except ValueError:
                continue

            if relative.parts and relative.parts[0] == "BrokenItems":
                yield path


def game_path(value: Any) -> str:
    if isinstance(value, str):
        candidates = (value,)
    elif isinstance(value, dict):
        candidates = tuple(
            nested
            for key in (
                "ObjectPath",
                "AssetPathName",
                "ObjectName",
            )
            if isinstance(
                nested := value.get(key),
                str,
            )
            and nested
        )
    else:
        return ""

    for candidate in candidates:
        match = re.search(
            r"(/Game/[^']+)",
            candidate,
        )

        if match:
            return match.group(1)

        match = re.search(
            r"'([^']+)'",
            candidate,
        )

        if match:
            return match.group(1)

        if candidate.startswith("/Game/"):
            return candidate

    return ""


def string_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "LocalizedString",
            "CultureInvariantString",
            "SourceString",
            "Value",
            "ObjectName",
            "AssetPathName",
            "ObjectPath",
        ):
            nested = value.get(key)

            if isinstance(nested, str) and nested.strip():
                return nested.strip()

    return ""


def reference_name(value: Any) -> str:
    reference = game_path(value)

    if reference:
        return reference.rsplit("/", 1)[-1].split(".", 1)[0].removesuffix("_C")

    return ""
