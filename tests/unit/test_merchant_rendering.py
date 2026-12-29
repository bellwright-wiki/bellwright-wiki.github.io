import pytest

from generator.renderer.merchant import (
    _cell,
    _profession_slug,
    render_merchant_profession_page,
)

pytestmark = pytest.mark.unit


def test_merchant_renderer_escapes_cells_and_generates_profession_page():
    assert _cell("a|b\nc") == r"a\|b<br>c"
    assert _cell(False) == "No"
    assert _profession_slug("  Master Smith ") == "master-smith"
    page = render_merchant_profession_page(
        "smith",
        [
            {
                "profession_title": "Smiths",
                "title": "A Smith",
                "location": "Town",
                "npc": "NPC",
                "offers": [],
            }
        ],
    )
    assert "# Smiths" in page and "## A Smith" in page


def test_merchant_offers_use_canonical_registry_names_and_links(tmp_path):
    from pathlib import Path

    from generator.entity import EntityRegistry

    asset_path = Path("/assets/Bellwright/Content/Items/IronIngot.json")
    source = tmp_path / "docs" / "merchants" / "smith.md"
    target = tmp_path / "docs" / "items" / "iron-ingot.md"
    registry = EntityRegistry()
    registry.register(asset_path, "item", "Iron Ingot", target, authoritative=True)

    page = render_merchant_profession_page(
        "smith",
        [
            {
                "profession_title": "Smiths",
                "title": "A Smith",
                "location": "Town",
                "npc": "NPC",
                "offers": [{"item": "Old Name", "asset_path": asset_path}],
            }
        ],
        registry,
        source,
    )

    assert "[Iron Ingot](../items/iron-ingot.md)" in page


def test_merchant_rendering_does_not_mutate_indexed_offers(tmp_path, monkeypatch):
    from copy import deepcopy

    from generator.renderer import merchant

    indexed = {
        "merchants": [
            {
                "profession": "smith",
                "profession_title": "Smiths",
                "title": "A Smith",
                "location": "Town",
                "npc": "NPC",
                "offers": [{"item": "Iron Ingot", "icon_properties": {"Name": "Iron"}}],
            }
        ],
        "unresolved": [],
    }
    original = deepcopy(indexed)
    monkeypatch.setattr(merchant, "find_icon", lambda *_: None)

    merchant.render(indexed, tmp_path / "docs", tmp_path / "icons", object(), None)

    assert indexed == original
    assert "icon" not in indexed["merchants"][0]["offers"][0]


def test_merchant_npc_name_uses_canonical_registry_name(tmp_path):
    from generator.entity import EntityRegistry

    npc_path = tmp_path / "assets" / "Bellwright" / "Content" / "NPC" / "Charles.json"
    source = tmp_path / "docs" / "merchants" / "smith.md"
    registry = EntityRegistry()
    registry.register(npc_path, "merchant", "Charles Reinold")

    page = render_merchant_profession_page(
        "smith",
        [
            {
                "profession_title": "Smiths",
                "title": "Blackridgepool Merchant",
                "location": "Blackridgepool",
                "npc": "Old NPC Name",
                "source": npc_path,
                "offers": [],
            }
        ],
        registry,
        source,
    )

    assert "**NPC:** Charles Reinold" in page
    assert "Old NPC Name" not in page
