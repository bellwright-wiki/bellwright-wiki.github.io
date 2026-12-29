import pytest

from generator.renderer.item_markdown import (
    _add_markdown_extension,
    render_item_page,
    render_table,
)


@pytest.mark.unit
def test_render_table_escapes_pipe_and_line_breaks():
    rendered = render_table(
        [{"Name": "Sword | Shield", "Details": "first\nsecond"}],
        ["Name", "Details"],
    )

    assert rendered == [
        "| Name | Details |",
        "| --- | --- |",
        r"| Sword \| Shield | first<br>second |",
    ]


@pytest.mark.unit
def test_render_item_page_includes_properties_recipe_and_parent_destination():
    rendered = render_item_page(
        "Iron Sword",
        parent="Weapons [One-Handed]",
        parent_link="../weapons.md",
        rows=[
            {"Property": "Damage", "Value": 12},
            {
                "Property": "Crafting Recipe",
                "Value": [
                    {
                        "ingredients": [{"name": "Iron Ingot", "quantity": 2}],
                        "output": "Iron Sword",
                    }
                ],
            },
        ],
    )

    assert "# Iron Sword" in rendered
    assert "| Damage | 12 |" in rendered
    assert "Iron Ingot" in rendered
    assert "PARENT_NAVIGATION" in rendered
    assert '"parent": "Weapons [One-Handed]"' in rendered
    assert '"link": "../weapons.md"' in rendered
    assert "{: .parent-navigation}" not in rendered


@pytest.mark.unit
def test_add_markdown_extension_only_changes_link_target():
    assert _add_markdown_extension("- [Items](items)") == "- [Items](items.md)"
    assert _add_markdown_extension("- [Items](items.md)") == "- [Items](items.md)"
    assert _add_markdown_extension("- plain text") == "- plain text"
