from pathlib import Path

import pytest

from generator.indexer.quest_model import Quest, QuestItem, QuestReward, QuestStep
from generator.renderer.quest import (
    _build_tree,
    _format_item_list,
    _format_rewards,
    _write_quest_page,
    _write_tree,
    write_category,
)


@pytest.mark.unit
def test_quest_item_list_formats_fixed_and_variable_quantities():
    items = (
        QuestItem("Iron Ingot", 2, 2),
        QuestItem("Wood", 3, 5),
    )

    assert _format_item_list(items) == "Iron Ingot x 2<br>Wood x 3-5"


@pytest.mark.unit
def test_reward_formatter_separates_guaranteed_and_random_rewards():
    guaranteed, random = _format_rewards(
        (
            QuestReward("Coin", 10, 10),
            QuestReward("Rare Sword", 1, 1, chance=0.1),
        )
    )

    assert guaranteed == ["Coin x 10"]
    assert random == ["Rare Sword x 1"]


@pytest.mark.unit
def test_quest_page_writes_optional_steps_and_rewards(tmp_path):
    quest = Quest(
        name="TestQuest",
        category="Main",
        source=Path("quest.json"),
        relative_path=("TestQuest",),
        title="Test Quest",
        steps=(
            QuestStep(
                name="Collect supplies",
                source=Path("step.json"),
                summary="Collect materials",
                optional=True,
                items=(QuestItem("Iron Ingot", 2, 2),),
            ),
        ),
        rewards=(QuestReward("Coin", 5, 5),),
    )
    output = tmp_path / "quest.md"

    _write_quest_page(output, quest)
    rendered = output.read_text(encoding="utf-8")

    assert "# Test Quest" in rendered
    assert "Collect supplies (Optional)" in rendered
    assert "Iron Ingot x 2" in rendered
    assert "Coin x 5" in rendered


@pytest.mark.unit
def test_quest_item_references_use_canonical_registry_names_and_links(tmp_path):
    from generator.entity import EntityRegistry

    asset_path = "/Game/Items/IronIngot.IronIngot"
    source = tmp_path / "docs" / "quests" / "main" / "quest.md"
    target = tmp_path / "docs" / "items" / "iron-ingot.md"
    registry = EntityRegistry()
    registry.register(
        "Bellwright/Content/Items/IronIngot.json",
        "item",
        "Iron Ingot",
        target,
        authoritative=True,
    )

    result = _format_item_list(
        (QuestItem("Old Name", 2, 2, asset_path),),
        registry,
        source,
    )

    assert result == "[Iron Ingot](../../items/iron-ingot.md) x 2"


@pytest.mark.unit
def test_quest_page_links_step_items_and_direct_item_rewards(tmp_path):
    from generator.entity import EntityRegistry

    assets_item_path = "Bellwright/Content/Mist/Data/Items/IronIngot.json"
    unreal_item_path = "/Game/Mist/Data/Items/IronIngot.IronIngot"
    source = tmp_path / "docs" / "quests" / "main" / "quest.md"
    target = tmp_path / "docs" / "items" / "iron-ingot.md"
    registry = EntityRegistry()
    registry.register(
        assets_item_path,
        "item",
        "Iron Ingot",
        target,
        authoritative=True,
    )
    quest = Quest(
        name="CollectIron",
        category="Main",
        source=Path("quest.json"),
        relative_path=("CollectIron",),
        title="Collect Iron",
        steps=(
            QuestStep(
                name="Gather materials",
                source=Path("step.json"),
                items=(QuestItem("IronIngot", 2, 2, unreal_item_path),),
            ),
        ),
        rewards=(QuestReward("IronIngot", 1, 1, asset_path=unreal_item_path),),
    )

    _write_quest_page(source, quest, registry)
    rendered = source.read_text(encoding="utf-8")

    expected_link = "[Iron Ingot](../../items/iron-ingot.md)"
    assert f"{expected_link} x 2" in rendered
    assert f"- {expected_link} x 1" in rendered


@pytest.mark.unit
def test_quest_tree_links_use_canonical_titles(tmp_path):
    quest = Quest(
        name="BanditQuest01",
        category="Main",
        source=Path("quest.json"),
        relative_path=("BanditQuestFolder",),
        title="The Bandit's Camp",
    )

    tree = _build_tree("Main", [quest])
    lines = []

    _write_tree(lines, tree, prefix="main/")

    assert lines == ["- [The Bandit's Camp](main/banditquestfolder.md)"]


@pytest.mark.unit
def test_nested_quest_tree_links_use_canonical_titles_and_preserve_paths():
    quest = Quest(
        name="BanditQuest01",
        category="Main",
        source=Path("quest.json"),
        relative_path=("BanditCamp", "BanditQuestFolder"),
        title="The Bandit's Camp",
    )

    tree = _build_tree("Main", [quest])
    lines = []

    _write_tree(lines, tree, prefix="main/")

    assert lines == [
        "- BanditCamp",
        "  - [The Bandit's Camp](main/banditcamp/banditquestfolder.md)",
    ]


@pytest.mark.unit
def test_quest_tree_includes_nested_quests_beneath_a_quest_node(tmp_path):
    parent_quest = Quest(
        name="BanditCampQuest",
        category="Main",
        source=Path("parent.json"),
        relative_path=("BanditCamp",),
        title="The Bandit's Camp",
    )
    nested_quest = Quest(
        name="BanditCampFollowUp",
        category="Main",
        source=Path("nested.json"),
        relative_path=("BanditCamp", "FollowUp"),
        title="Clear the Hideout",
    )
    tree = _build_tree("Main", [parent_quest, nested_quest])
    docs = tmp_path / "docs"

    write_category(docs, "main", tree)

    category_page = (docs / "main.md").read_text(encoding="utf-8")

    assert "- [The Bandit's Camp](main/banditcamp.md)" in category_page
    assert "  - [Clear the Hideout](main/banditcamp/followup.md)" in category_page
    assert (docs / "main" / "banditcamp.md").is_file()
    assert (docs / "main" / "banditcamp" / "followup.md").is_file()


@pytest.mark.unit
def test_quest_npc_and_quest_requirements_use_registry_names_and_links(tmp_path):
    from generator.entity import EntityRegistry

    source = tmp_path / "docs" / "quests" / "main" / "quest.md"
    npc_path = "/Game/Characters/NPC/CharlesTemplate.CharlesTemplate_C"
    required_quest_path = "/Game/Quests/Main/PreviousQuest.PreviousQuest_C"
    npc_target = tmp_path / "docs" / "characters" / "charles.md"
    quest_target = tmp_path / "docs" / "quests" / "main" / "previous-quest.md"
    registry = EntityRegistry()
    registry.register(npc_path, "character", "Charles Reinold", npc_target)
    registry.register(required_quest_path, "quest", "Previous Quest", quest_target)
    quest = Quest(
        name="CurrentQuest",
        category="Main",
        source=Path("quest.json"),
        relative_path=("CurrentQuest",),
        title="Current Quest",
        giver="Old NPC Name",
        giver_asset_path=npc_path,
        required_npcs=("Old NPC Name",),
        required_npc_asset_paths=(npc_path,),
        required_quests=("Old Quest Name",),
        required_quest_asset_paths=(required_quest_path,),
        steps=(
            QuestStep(
                name="Speak to NPC",
                source=Path("step.json"),
                npc="Old NPC Name",
                npc_asset_path=npc_path,
            ),
        ),
    )

    _write_quest_page(source, quest, registry)
    rendered = source.read_text(encoding="utf-8")

    assert "[Charles Reinold](../../characters/charles.md)" in rendered
    assert "[Previous Quest](previous-quest.md)" in rendered
    assert "Old NPC Name" not in rendered
    assert "Old Quest Name" not in rendered
