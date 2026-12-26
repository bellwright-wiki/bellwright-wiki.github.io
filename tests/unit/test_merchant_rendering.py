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
