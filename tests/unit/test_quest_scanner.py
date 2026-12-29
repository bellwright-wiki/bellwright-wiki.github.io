from pathlib import Path

import pytest

from generator.indexer.quest_model import Quest, QuestReward
from generator.indexer.quest_scanner import (
    _categories,
    _category,
    _directory_indexes,
    _resolve_path_collisions,
    _resolve_table_rewards,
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


def test_quest_scanner_expands_loot_table_rows_to_item_rewards():
    quest = Quest(
        name="ExperimentalTreatment",
        category="SideQuests",
        source=Path("quest.json"),
        relative_path=(),
        title="Experimental Treatment",
        rewards=(
            QuestReward("Coins", 250, 250, chance=1.0),
            QuestReward("Old Coin", 3, 3, chance=1.0),
        ),
    )

    table_paths = {
        "/Game/Mist/Data/Items/Loot/ItemLootTables/Coins.0": Path("Coins.json"),
        "/Game/Mist/Data/Items/Loot/ItemLootTables/OldCoin.0": Path("OldCoin.json"),
    }

    table_objects = {
        Path("Coins.json"): [
            {
                "Rows": {
                    "Coins": {
                        "Item": {
                            "ObjectName": "BlueprintGeneratedClass'Coins_C'",
                            "ObjectPath": (
                                "/Game/Mist/Data/Items/Resources/Tier3/"
                                "Refined/Building/Coins.0"
                            ),
                        },
                        "Chance": 100.0,
                        "MinQuantity": 1,
                        "MaxQuantity": 1,
                    }
                }
            }
        ],
        Path("OldCoin.json"): [
            {
                "Rows": {
                    "Arrow": {
                        "Item": {
                            "ObjectName": "BlueprintGeneratedClass'OldCoin_C'",
                            "ObjectPath": ("/Game/Mist/Data/Items/Special/OldCoin.0"),
                        },
                        "Chance": 100.0,
                        "MinQuantity": 1,
                        "MaxQuantity": 1,
                    }
                }
            }
        ],
    }

    class AssetCache:
        def game_object(self, object_path):
            return table_paths.get(object_path)

        def objects(self, path):
            return table_objects[path]

    quest_objects = [
        {
            "Type": "Quest",
            "Properties": {
                "Subquests": [],
                "ItemReward": {
                    "Tables": [
                        {
                            "Table": {
                                "ObjectPath": (
                                    "/Game/Mist/Data/Items/Loot/ItemLootTables/Coins.0"
                                )
                            }
                        },
                        {
                            "Table": {
                                "ObjectPath": (
                                    "/Game/Mist/Data/Items/Loot/"
                                    "ItemLootTables/OldCoin.0"
                                )
                            }
                        },
                    ]
                },
            },
        }
    ]

    resolved = _resolve_table_rewards(quest, quest_objects, AssetCache())

    assert len(resolved.rewards) == 2

    coins, old_coin = resolved.rewards

    assert coins.name == "Coins"
    assert coins.min_amount == 250
    assert coins.max_amount == 250
    assert coins.asset_path.endswith("/Resources/Tier3/Refined/Building/Coins.0")

    assert old_coin.name == "Old Coin"
    assert old_coin.min_amount == 3
    assert old_coin.max_amount == 3
    assert old_coin.asset_path.endswith("/Items/Special/OldCoin.0")


def test_quest_scanner_expands_multiple_rows_and_applies_row_quantities():
    quest = Quest(
        name="MultiReward",
        category="Story",
        source=Path("quest.json"),
        relative_path=(),
        title="Multi Reward",
        rewards=(
            QuestReward(
                name="Reward Table",
                min_amount=2,
                max_amount=6,
                chance=0.5,
                per_roll=True,
            ),
        ),
    )

    table_path = Path("Rewards.json")

    class AssetCache:
        def game_object(self, object_path):
            return table_path

        def objects(self, path):
            return [
                {
                    "Rows": {
                        "First": {
                            "Item": {
                                "ObjectName": "BlueprintGeneratedClass'FirstItem_C'",
                                "ObjectPath": "/Game/Items/FirstItem.0",
                            },
                            "Chance": 100.0,
                            "MinQuantity": 2,
                            "MaxQuantity": 3,
                        },
                        "Second": {
                            "Item": {
                                "ObjectName": "BlueprintGeneratedClass'SecondItem_C'",
                                "ObjectPath": "/Game/Items/SecondItem.0",
                            },
                            "Chance": 50.0,
                            "MinQuantity": 1,
                            "MaxQuantity": 2,
                        },
                    }
                }
            ]

    quest_objects = [
        {
            "Type": "Quest",
            "Properties": {
                "ItemReward": {
                    "Tables": [{"Table": {"ObjectPath": "/Game/Rewards/RewardTable.0"}}]
                }
            },
        }
    ]

    resolved = _resolve_table_rewards(quest, quest_objects, AssetCache())

    assert [reward.name for reward in resolved.rewards] == [
        "First Item",
        "Second Item",
    ]
    assert resolved.rewards[0].min_amount == 4
    assert resolved.rewards[0].max_amount == 18
    assert resolved.rewards[0].chance == 0.5
    assert resolved.rewards[0].per_roll is True
    assert resolved.rewards[1].min_amount == 2
    assert resolved.rewards[1].max_amount == 12
    assert resolved.rewards[1].chance == 0.25
    assert resolved.rewards[1].asset_path == "/Game/Items/SecondItem.0"
