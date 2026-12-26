from pathlib import Path

import pytest

from generator.indexer.quest_model import Quest
from generator.indexer.quest_scanner import (
    _categories,
    _category,
    _directory_indexes,
    _resolve_path_collisions,
)

pytestmark = pytest.mark.unit


def test_quest_scanner_filters_blacklisted_categories_and_matches_case_insensitively(
    tmp_path,
):
    root = tmp_path / "Bellwright/Content/Mist/Data/Quests"
    (root / "Story").mkdir(parents=True)
    (root / "BaseBringItemQuest").mkdir()
    categories = _categories(tmp_path)
    assert categories == {"story": "Story"}
    assert _category(Path("quests/story/act1"), categories) == "Story"


def test_quest_scanner_resolves_duplicate_output_paths():
    source = Path("quest.json")
    first = Quest("A", "Story", source, ("Act",), "A")
    second = Quest("B", "Story", Path("other.json"), ("Act",), "B")
    values = {"Story": [first, second]}
    _resolve_path_collisions(values)
    assert values["Story"][0].relative_path == ("Act", "quest")
    assert values["Story"][1].relative_path == ("Act", "other")


def test_quest_scanner_builds_directory_indexes_and_root_titles(tmp_path):
    from generator.cache.quest import QuestCache

    root = tmp_path / "Bellwright/Content/Mist/Data/Quests/Story"
    root.mkdir(parents=True)
    (root / "Quest.json").write_text(
        '{"Name":"Quest","Type":"Quest",'
        '"Properties":{"Subquests":[],"Title":"A Quest"}}',
        encoding="utf-8",
    )

    indexes, titles = _directory_indexes(QuestCache(tmp_path))

    assert titles == {"quest": "A Quest"}
    assert indexes[root]["Quest"][0] == root / "Quest.json"
