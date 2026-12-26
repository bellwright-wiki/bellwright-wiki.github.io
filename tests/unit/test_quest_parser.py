import pytest

pytestmark = pytest.mark.unit

from pathlib import Path

from generator.indexer.quest_parser import (
    _float,
    _int,
    _text,
    parse_quest,
    quest_name_and_title,
)


def test_quest_parser_extracts_identity_and_localized_text():
    objects = [
        {
            "Name": "BanditQuest_C",
            "Type": "Quest",
            "Properties": {
                "Subquests": [],
                "Title": {"SourceString": "Clear the camp"},
            },
        }
    ]
    assert quest_name_and_title(objects, "fallback") == (
        "BanditQuest",
        "Clear the camp",
    )
    assert _text({"LocalizedString": " Find the scout "}) == "Find the scout"
    assert _int("12") == 12
    assert _float("1.5") == 1.5


def test_quest_parser_returns_none_for_non_quest_objects():
    assert (
        quest_name_and_title([{"Name": "Other", "Properties": {}}], "fallback") is None
    )
    assert (
        parse_quest(Path("q.json"), Path("Story/q.json"), "Story", [], {}, {}) is None
    )


def test_quest_parser_builds_root_quest_with_requirements_and_rewards():
    path = Path("assets/Story/RescueQuest.json")
    objects = [
        {
            "Name": "RescueQuest_C",
            "Type": "Quest",
            "Properties": {
                "Subquests": [],
                "Title": {"SourceString": "Rescue the villager"},
                "Summary": "Find the missing villager",
                "Difficulty": "EQuestDifficulty::Medium",
                "MoneyReward": "25",
                "RequiredQuests": [],
            },
        }
    ]
    quest = parse_quest(path, Path("Story/RescueQuest.json"), "Story", objects, {}, {})
    assert quest is not None
    assert quest.name == "RescueQuest"
    assert quest.title == "Rescue the villager"
    assert quest.summary == "Find the missing villager"
    assert quest.difficulty == "Medium"
    assert quest.money_reward == 25
