import pytest

from generator.renderer.common import (
    _front_matter_value,
    _markdown_text,
    page_front_matter,
    render_parent_link,
    write_index_page,
)

pytestmark = pytest.mark.unit


def test_common_renderer_front_matter_and_markdown_escaping():
    lines = page_front_matter("A Page", "A description")
    assert _front_matter_value(lines, "title") == "A Page"
    assert _front_matter_value(lines, "description") == "A description"
    assert r"\*" in _markdown_text("a*b")


def test_render_parent_link_with_destination():
    assert render_parent_link("Weapons", "../weapons.md") == (
        "[← Weapons](../weapons.md)"
    )


def test_render_parent_link_without_destination():
    assert render_parent_link("Weapons") == "← Weapons"


def test_render_parent_link_escapes_markdown():
    assert (
        render_parent_link(
            "Weapons [One-Handed]",
            "../weapons.md",
        )
        == r"[← Weapons \[One-Handed\]](../weapons.md)"
    )


def test_index_page_uses_version_supplied_by_orchestrator(tmp_path):
    output = tmp_path / "docs" / "index.md"

    write_index_page(output, [], "0.0.56170")

    content = output.read_text(encoding="utf-8")
    assert "Game%20Version-0.0.56170" in content
