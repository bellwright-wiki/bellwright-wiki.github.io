from pathlib import Path

import pytest

from generator.indexer.quest import _resolve_required_quests
from generator.indexer.quest_model import Quest

pytestmark = pytest.mark.unit


def test_quest_indexer_resolves_required_quest_names_to_titles():
    first = Quest("First", "Story", Path("a"), (), "First title")
    second = Quest(
        "Second",
        "Story",
        Path("b"),
        (),
        "Second title",
        required_quests=("first", "Missing"),
    )
    values = {"Story": [first, second]}
    _resolve_required_quests(values)
    assert values["Story"][1].required_quests == ("First title", "Missing")
