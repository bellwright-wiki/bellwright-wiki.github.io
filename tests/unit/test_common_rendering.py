from pathlib import Path

import pytest

from generator.renderer.common import (
    _front_matter_value,
    _markdown_text,
    add_page_navigation,
    page_front_matter,
    render_parent_link,
    write_index_page,
)

pytestmark = pytest.mark.unit


def _write_page(
    output: Path,
    title: str,
    *,
    parent: str | None = None,
    parent_link: str | None = None,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        *page_front_matter(
            title,
            parent=parent,
            parent_link=parent_link,
        ),
        f"# {title}",
        "",
        "Page content.",
        "",
    ]
    output.write_text("\n".join(lines), encoding="utf-8")


def test_common_renderer_front_matter_and_markdown_escaping():
    lines = page_front_matter("A Page", "A description")
    assert _front_matter_value(lines, "title") == "A Page"
    assert _front_matter_value(lines, "description") == "A description"
    assert r"\*" in _markdown_text("a*b")


def test_render_parent_link_with_destination():
    assert render_parent_link("Weapons", "../weapons.md") == (
        "[[Weapons]](../weapons.md){: .parent-navigation}"
    )


def test_render_parent_link_without_destination():
    assert render_parent_link("Weapons") == "Weapons"


def test_render_parent_link_escapes_markdown():
    assert render_parent_link(
        "Weapons [One-Handed]",
        "../weapons.md",
    ) == (
        r"[[Weapons \[One-Handed\]]]"
        "(../weapons.md){: .parent-navigation}"
    )


def test_page_navigation_uses_nearest_existing_parent_page(tmp_path):
    docs = tmp_path / "docs"
    _write_page(docs / "index.md", "Bellwright Wiki")
    _write_page(docs / "items.md", "Items")
    _write_page(docs / "quests" / "main.md", "Main Quests")

    _write_page(docs / "items" / "food-rations.md", "Food Rations")
    _write_page(docs / "quests" / "main" / "collect-wood.md", "Collect Wood")

    add_page_navigation(docs)

    food_rations = (docs / "items" / "food-rations.md").read_text(encoding="utf-8")
    collect_wood = (docs / "quests" / "main" / "collect-wood.md").read_text(
        encoding="utf-8"
    )

    assert "[[Items]](../items.md){: .parent-navigation}" in food_rations
    assert "[[Main Quests]](../main.md){: .parent-navigation}" in collect_wood


def test_page_navigation_falls_back_to_home_for_top_level_domain_pages(
    tmp_path,
):
    docs = tmp_path / "docs"
    _write_page(docs / "index.md", "Bellwright Wiki")

    pages = [
        "animals/livestock.md",
        "characters/traits.md",
        "merchants/smith.md",
        "quests/main.md",
        "items/food-rations.md",
    ]

    for relative_path in pages:
        output = docs / relative_path
        _write_page(output, output.stem.replace("-", " ").title())

    add_page_navigation(docs)

    for relative_path in pages:
        output = docs / relative_path
        content = output.read_text(encoding="utf-8")
        assert "[[Home]](../index.md){: .parent-navigation}" in content


def test_page_navigation_uses_declared_parent_destination(tmp_path):
    docs = tmp_path / "docs"
    _write_page(docs / "index.md", "Bellwright Wiki")
    _write_page(docs / "items.md", "Items")

    output = docs / "items" / "iron-sword.md"
    _write_page(
        output,
        "Iron Sword",
        parent="Weapons [One-Handed]",
        parent_link="../weapons.md",
    )

    add_page_navigation(docs)

    content = output.read_text(encoding="utf-8")

    expected = (
        r"[[Weapons \[One-Handed\]]]"
        "(../weapons.md){: .parent-navigation}"
    )
    assert content.count(expected) == 1
    assert "[[Items]]" not in content
    assert "[[Home]]" not in content


def test_page_navigation_renders_top_link_without_back_to(tmp_path):
    docs = tmp_path / "docs"
    _write_page(docs / "index.md", "Bellwright Wiki")
    output = docs / "animals" / "livestock.md"
    _write_page(output, "Livestock")

    add_page_navigation(docs)

    content = output.read_text(encoding="utf-8")

    assert "[Top](#top){: .back-to-top}" in content
    assert "Back to Top" not in content


def test_page_navigation_is_idempotent(tmp_path):
    docs = tmp_path / "docs"
    _write_page(docs / "index.md", "Bellwright Wiki")
    _write_page(docs / "animals" / "livestock.md", "Livestock")

    add_page_navigation(docs)
    first = (docs / "animals" / "livestock.md").read_text(encoding="utf-8")

    add_page_navigation(docs)
    second = (docs / "animals" / "livestock.md").read_text(encoding="utf-8")

    assert second == first


def test_index_page_uses_version_supplied_by_orchestrator(tmp_path):
    output = tmp_path / "docs" / "index.md"

    write_index_page(output, [], "0.0.56170")

    content = output.read_text(encoding="utf-8")
    assert "Game%20Version-0.0.56170" in content
