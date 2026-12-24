from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

from .cache import (
    AssetCache,
    game_path,
    reference_name,
    string_value,
)
from .category import CategoryIndex
from .model import Item


def template_name(
    cdo: dict[str, Any],
) -> str:
    value = cdo.get("Template")

    if isinstance(value, dict):
        value = (
            value.get("ObjectName")
            or value.get("ObjectPath")
            or value.get("AssetPathName")
        )

    if not isinstance(value, str):
        return ""

    match = re.search(
        r"'([^']+)'",
        value,
    )

    value = match.group(1) if match else value

    return (
        value.rsplit("/", 1)[-1]
        .split(".", 1)[0]
        .removeprefix("Default__")
        .removesuffix("_C")
    )


def _object_class_name(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    raw = value.get("ObjectName")

    if not isinstance(raw, str):
        raw = value.get("ObjectPath")

    if not isinstance(raw, str):
        return ""

    match = re.search(r"'([^']+)'", raw)
    name = match.group(1) if match else raw

    return name.rsplit("/", 1)[-1].split(".", 1)[0]


def _blueprint_class(
    path,
    assets: AssetCache,
    class_name: str | None = None,
) -> dict[str, Any] | None:
    return next(
        (
            obj
            for obj in assets.objects(path)
            if obj.get("Type") == "BlueprintGeneratedClass"
            and isinstance(obj.get("Name"), str)
            and (class_name is None or obj["Name"] == class_name)
        ),
        None,
    )


def _inherits_item_template(
    path,
    assets: AssetCache,
    class_name: str | None = None,
    seen: set[tuple] | None = None,
) -> bool:
    if seen is None:
        seen = set()

    key = (path, class_name)

    if key in seen:
        return False

    seen.add(key)

    class_obj = _blueprint_class(
        path,
        assets,
        class_name,
    )

    if class_obj is None:
        return False

    base_name = _object_class_name(class_obj.get("SuperStruct"))

    if base_name.endswith("ItemTemplate"):
        return True

    parent = class_obj.get("Super")
    parent_path = game_path(parent)

    if not parent_path:
        return False

    resolved_parent = assets.game_object(parent_path)

    if resolved_parent is None:
        return False

    parent_class = _object_class_name(parent)

    return _inherits_item_template(
        resolved_parent,
        assets,
        parent_class or None,
        seen,
    )


def is_item_asset(
    path,
    assets: AssetCache,
) -> bool:
    class_obj = _blueprint_class(path, assets)

    if class_obj is None:
        return False

    if "CLASS_Abstract" in str(class_obj.get("ClassFlags", "")):
        return False

    return _inherits_item_template(
        path,
        assets,
        str(class_obj["Name"]),
    )


def discover_items(
    assets: AssetCache,
    index: CategoryIndex,
    unresolved: list[str],
) -> Iterator[Item]:
    for path in assets.item_paths():
        if not is_item_asset(path, assets):
            continue

        cdo = assets.cdo(path)
        props = cdo.get("Properties")

        if not isinstance(props, dict):
            continue

        node = index.resolve_ref(props.get("Category"))

        if node is None:
            current = path
            seen: set = set()

            while current not in seen:
                seen.add(current)

                current_cdo = assets.cdo(current)
                current_props = current_cdo.get("Properties")

                if not isinstance(current_props, dict):
                    break

                node = index.resolve_ref(current_props.get("Category"))

                if node:
                    break

                current = assets.template_path(current)

                if current is None:
                    break

        if node is None:
            unresolved.append(path.relative_to(assets.assets_root).as_posix())
            continue

        if node.is_group:
            unresolved.append(path.relative_to(assets.assets_root).as_posix())
            continue

        group = index.group_for(node)

        yield Item(
            path=path,
            template=template_name(cdo),
            category_key=node.key,
            category=node.title,
            category_group_key=(group.key if group else None),
            category_group=(group.title if group else None),
            name=string_value(props.get("Name")),
            properties=props,
        )


def load_broken_relationships(
    assets: AssetCache,
) -> dict[str, tuple[str, str]]:
    result: dict[
        str,
        tuple[str, str],
    ] = {}

    for path in assets.broken_item_paths():
        props = assets.properties(path)

        damaged = reference_name(props.get("DamagedItem"))
        parent = reference_name(props.get("UnbrokenParentItem"))

        if damaged or parent:
            result[path.stem] = (
                damaged,
                parent,
            )

    return result
