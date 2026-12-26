import pytest

from generator.renderer.item_markdown import markdown_value, render_table
from generator.renderer.item_schema_common import (
    asset_reference_name,
    enum_value,
    extract_value,
    nested_value,
    nonzero_value,
)

pytestmark = pytest.mark.unit


def test_item_renderer_escapes_markdown_and_table_content():
    assert markdown_value("a|b") == r"a\|b"
    assert "Sword" in "\n".join(render_table([{"Name": "Sword"}], ["Name"]))


def test_item_schema_extractors_handle_nested_and_empty_values():
    assert extract_value({"Name": {"LocalizedString": "Sword"}}, "Name") == "Sword"
    assert nested_value({"A": {"B": 2}}, ["A", "B"]) == 2
    assert asset_reference_name("/Game/Items/Sword.Sword_C") == "Sword"
    assert enum_value("EType::Sword") == "Sword"
    assert nonzero_value(0) == ""


def test_item_renderer_relative_links_are_relative_to_source_page(tmp_path):
    from generator.renderer.item import _relative_link

    source = tmp_path / "items/tools/index.md"
    target = tmp_path / "items/tools/sword.md"
    assert _relative_link(source, target) == "sword"
