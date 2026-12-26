from pathlib import Path

import pytest

from generator.entity import EntityRegistry, normalize_asset_path


@pytest.mark.unit
def test_normalize_asset_path_handles_unreal_and_windows_references():
    expected = "bellwright/content/mist/data/items/weapons/sword"

    assert (
        normalize_asset_path("\\Game\\Mist\\Data\\Items\\Weapons\\Sword.Sword_C")
        == expected
    )
    assert (
        normalize_asset_path("Class'/Game/Mist/Data/Items/Weapons/Sword.Sword_C'")
        == expected
    )
    assert (
        normalize_asset_path(
            "D:/Exports/Bellwright/Content/Mist/Data/Items/Weapons/Sword.json"
        )
        == expected
    )


@pytest.mark.unit
def test_normalize_asset_path_preserves_dots_in_absolute_checkout_directories():
    path = (
        "/home/runner/work/bellwright-wiki.github.io/"
        "bellwright-wiki.github.io/assets/Bellwright/Content/"
        "Mist/Data/Items/SimpleBackpackBasket.json"
    )

    expected = "bellwright/content/mist/data/items/simplebackpackbasket"
    assert normalize_asset_path(path) == expected

    registry = EntityRegistry()
    registry.register(
        "Bellwright/Content/Mist/Data/Items/SimpleBackpackBasket.json",
        "item",
        "Simple Backpack Basket",
        authoritative=True,
    )
    entity = registry.get(path)

    assert entity is not None
    assert entity.display_name == "Simple Backpack Basket"
    assert entity.authoritative is True


@pytest.mark.unit
def test_normalize_asset_path_preserves_dots_in_asset_directories():
    path = "Bellwright/Content/Mist.v2/Data/Items/Sword.json"

    assert normalize_asset_path(path) == ("bellwright/content/mist.v2/data/items/sword")


@pytest.mark.unit
def test_normalize_asset_path_strips_only_the_final_filesystem_extension():
    path = "Bellwright/Content/Mist/Data/Items/Sword.v2.json"

    assert normalize_asset_path(path) == ("bellwright/content/mist/data/items/sword.v2")


@pytest.mark.unit
def test_normalize_asset_path_rejects_empty_and_parent_traversal():
    assert normalize_asset_path("") == ""
    assert normalize_asset_path("/../../outside.json") == ""


@pytest.mark.unit
def test_authoritative_registration_replaces_fallback_and_cannot_be_replaced():
    registry = EntityRegistry()
    fallback = registry.register("/Game/Items/Sword.Sword", "item", "Fallback")
    authoritative = registry.register(
        "/Game/Items/Sword.Sword",
        "item",
        "Iron Sword",
        "docs/items/iron-sword.md",
        authoritative=True,
    )
    later_fallback = registry.register(
        "/Game/Items/Sword.Sword", "item", "Incorrect name", "other.md"
    )

    assert fallback.display_name == "Fallback"
    assert authoritative.display_name == "Iron Sword"
    assert later_fallback == authoritative
    assert registry.resolve_name("/Game/Items/Sword.Sword") == "Iron Sword"
    assert registry.get("/Game/Items/Sword.Sword").destination == Path(
        "docs/items/iron-sword.md"
    )


@pytest.mark.unit
def test_fallback_registration_is_independent_of_registration_order():
    registrations = [
        ("/Game/Items/Unknown.Unknown", "item", "Zebra", None),
        ("/Game/Items/Unknown.Unknown", "item", "Alpha", None),
        ("/Game/Items/Unknown.Unknown", "item", "Beta", "docs/beta.md"),
    ]

    results = []
    for values in (registrations, list(reversed(registrations))):
        registry = EntityRegistry()
        for asset, kind, name, destination in values:
            registry.register(asset, kind, name, destination)
        entity = registry.get("/Game/Items/Unknown.Unknown")
        results.append((entity.display_name, entity.destination))

    assert results[0] == results[1] == ("Beta", Path("docs/beta.md"))


@pytest.mark.unit
def test_resolve_link_is_relative_to_source_page():
    registry = EntityRegistry()
    registry.register("/Game/Items/Sword.Sword", "item", "Sword", "docs/items/sword.md")

    assert (
        registry.resolve_link(
            "/Game/Items/Sword.Sword", Path("docs/quests/story/quest.md")
        )
        == "../../items/sword.md"
    )
    assert (
        registry.resolve_link("/Game/Items/Missing.Missing", Path("docs/q.md"), "")
        == ""
    )
