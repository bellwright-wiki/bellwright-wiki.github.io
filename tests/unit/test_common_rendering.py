import pytest

from generator.renderer.common import (
    _front_matter_value,
    _markdown_text,
    page_front_matter,
)

pytestmark = pytest.mark.unit


def test_common_renderer_front_matter_and_markdown_escaping():
    lines = page_front_matter("A Page", "A description")
    assert _front_matter_value(lines, "title") == "A Page"
    assert _front_matter_value(lines, "description") == "A description"
    assert r"\*" in _markdown_text("a*b")
