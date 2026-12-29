from pathlib import Path

import pytest

from generator.indexer.quest_parser import (
    _float,
    _int,
    _text,
    parse_quest,
    quest_name_and_title,
)

pytestmark = pytest.mark.unit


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


def test_quest_parser_resolves_step_items_and_direct_and_table_rewards():
    step_path = Path("Story/CollectSupplies.json")
    item_ref = {
        "ObjectName": "BlueprintGeneratedClass'IronIngot_C'",
        "ObjectPath": "/Game/Mist/Data/Items/Resources/IronIngot.IronIngot",
    }
    reward_ref = {
        "ObjectName": "BlueprintGeneratedClass'LeatherArmor_C'",
        "ObjectPath": "/Game/Mist/Data/Items/Equipment/LeatherArmor.LeatherArmor",
    }
    objects = [
        {
            "Name": "CraftArmorQuest_C",
            "Type": "Quest",
            "Properties": {
                "Subquests": [
                    {
                        "QuestClass": {
                            "ObjectName": "BlueprintGeneratedClass'CollectSupplies_C'"
                        },
                        "Type": "EMistSubquestType::Optional",
                        "bGroupNext": True,
                    }
                ],
                "Title": "Craft armor",
                "ItemReward": {
                    "Outputs": [
                        {"ItemClass": reward_ref, "MinQuantity": 1, "MaxQuantity": 2}
                    ],
                    "Tables": [
                        {
                            "Table": {"ObjectName": "DataTable'RewardTable'"},
                            "MinQuantityMultiplier": 2,
                            "MaxQuantityMultiplier": 3,
                            "MinIterations": 1,
                            "MaxIterations": 2,
                            "RunChance": 0.5,
                        }
                    ],
                },
            },
        }
    ]
    step_objects = [
        {
            "Name": "CollectSupplies_C",
            "Type": "QuestStep",
            "Properties": {
                "Title": "Collect materials",
                "Summary": "Gather iron.",
                "CompletionText": "Materials collected.",
                "Items": [{"ItemClass": item_ref, "MinAmount": 2, "MaxAmount": 4}],
            },
        }
    ]

    quest = parse_quest(
        Path("assets/Story/CraftArmorQuest.json"),
        Path("Story/CraftArmorQuest.json"),
        "Story",
        objects,
        {"CollectSupplies": (step_path, step_objects)},
        {},
    )

    assert quest is not None
    assert len(quest.steps) == 1
    step = quest.steps[0]
    assert step.name == "Collect materials"
    assert step.optional is True
    assert step.group_next is True
    assert step.items[0].name == "IronIngot"
    assert step.items[0].min_amount == 2
    assert step.items[0].max_amount == 4
    assert step.items[0].asset_path.endswith("IronIngot.IronIngot")
    assert quest.rewards[0].name == "Leather Armor"
    assert quest.rewards[0].min_amount == 1
    assert quest.rewards[0].max_amount == 2
    assert quest.rewards[0].asset_path.endswith("LeatherArmor.LeatherArmor")
    assert quest.rewards[1].min_amount == 2
    assert quest.rewards[1].max_amount == 6
    assert quest.rewards[1].per_roll is True


def test_quest_parser_resolves_inherited_bring_items_subquest():
    root_objects = [
        {
            "Name": "SpearAndIronBludegonForPhysicianQuest_C",
            "Type": "SpearAndIronBludegonForPhysicianQuest_C",
            "Properties": {
                "Subquests": [
                    {
                        "QuestClass": {
                            "ObjectName": (
                                "BlueprintGeneratedClass'"
                                "SpearAndIronBludegonForPhysician_BringItems_C'"
                            )
                        },
                        "Type": "EMistSubquestType::Required",
                        "bGroupNext": False,
                    }
                ],
                "Title": "Experimental Treatment",
            },
        }
    ]
    item_references = [
        {
            "ObjectName": "BlueprintGeneratedClass'SturdyFalchion_C'",
            "ObjectPath": "/Game/Mist/Data/Items/Equipment/SturdyFalchion.0",
        },
        {
            "ObjectName": "BlueprintGeneratedClass'SneakyDagger_C'",
            "ObjectPath": "/Game/Mist/Data/Items/Equipment/SneakyDagger.0",
        },
    ]
    physician_reference = {
        "TalkClass": {
            "ObjectName": "BlueprintGeneratedClass'HorndeanPhysician_Talk_C'",
            "ObjectPath": "/Game/Mist/Data/Quests/HorndeanPhysician_Talk.0",
        }
    }
    step_objects = [
        {
            "Type": "BlueprintGeneratedClass",
            "Name": "SpearAndIronBludegonForPhysician_BringItems_C",
        },
        {
            "Type": "SpearAndIronBludegonForPhysician_BringItems_C",
            "Name": "Default__SpearAndIronBludegonForPhysician_BringItems_C",
            "Template": {
                "ObjectName": "BaseBringItemsQuest_C'Default__BaseBringItemsQuest_C'",
            },
            "Properties": {
                "Items": [
                    {"ItemClass": item, "MinAmount": 1, "MaxAmount": 1}
                    for item in item_references
                ],
                "NpcRef": physician_reference,
                "CompletionText": {
                    "SourceString": "I brought the tools that Calita needed.",
                    "LocalizedString": "I brought the tools that Calita needed.",
                },
            },
        },
    ]

    quest = parse_quest(
        Path("assets/Story/SpearAndIronBludegonForPhysicianQuest.json"),
        Path("Story/SpearAndIronBludegonForPhysicianQuest.json"),
        "Story",
        root_objects,
        {
            "SpearAndIronBludegonForPhysician_BringItems": (
                Path("Story/SpearAndIronBludegonForPhysician_BringItems.json"),
                step_objects,
            )
        },
        {},
    )

    assert quest is not None
    assert len(quest.steps) == 1

    step = quest.steps[0]
    assert step.name == "Bring Items"
    assert step.type == "EMistSubquestType::Required"
    assert step.optional is False
    assert step.group_next is False
    assert [item.name for item in step.items] == ["SturdyFalchion", "SneakyDagger"]
    assert [item.min_amount for item in step.items] == [1, 1]
    assert step.npc == "Horndean Physician"
    assert step.completion_text == "I brought the tools that Calita needed."
