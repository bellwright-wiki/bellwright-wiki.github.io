import pytest

from generator.cache.quest import QuestCache

pytestmark = pytest.mark.unit


def test_quest_cache_discovers_files_and_caches_path_list(tmp_path):
    root = tmp_path / "Bellwright/Content/Mist/Data/Quests/Story"
    root.mkdir(parents=True)
    (root / "Quest.json").write_text(
        '{"Name":"Quest","Type":"Quest",'
        '"Properties":{"Subquests":[],"Title":"A Quest"}}'
    )
    cache = QuestCache(tmp_path)
    paths = cache.paths()
    assert len(paths) == 1
    assert cache.paths() is paths
    assert cache.quest_titles() == {"quest": "A Quest"}


def test_quest_cache_missing_root_is_empty(tmp_path):
    assert QuestCache(tmp_path).paths() == ()
