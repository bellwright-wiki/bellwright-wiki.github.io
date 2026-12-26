import pytest

pytestmark = pytest.mark.unit

from generator.renderer.character import (
    _cell,
    _format_category_heading,
    _format_duration,
)


def test_character_renderer_formats_values_and_headings():
    assert _cell("a|b") == r"a\|b"
    assert _format_duration(60) == "60"
    assert _format_category_heading("StatusEffects") == "Status Effects"
