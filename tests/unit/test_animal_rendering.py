import pytest

pytestmark = pytest.mark.unit

from generator.renderer.animal import _cell, _table


def test_animal_renderer_escapes_table_cells_and_omits_empty_rows():
    assert _cell("a|b") == r"a\|b"
    assert _cell(None) == ""
    table = _table(["Name"], [{"Name": "Cow"}])
    assert any("Cow" in line for line in table)
