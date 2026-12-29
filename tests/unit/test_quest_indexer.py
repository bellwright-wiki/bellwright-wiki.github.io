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


def test_quest_indexer_registers_rendered_quest_destinations(monkeypatch, tmp_path):
    from generator.indexer import quest as quest_indexer

    source = tmp_path / "assets" / "Quest.json"
    value = Quest(
        "Quest",
        "Story",
        source,
        ("Bandit Camp", "Final Quest"),
        "Final Quest",
        required_npcs=("Charles Reinold",),
        required_npc_asset_paths=("/Game/Characters/Charles.Charles_C",),
        giver="Charles Reinold",
        giver_asset_path="/Game/Characters/Charles.Charles_C",
    )

    class Cache:
        def __init__(self, assets_root):
            pass

    class AssetCache:
        def __init__(self, assets_root):
            pass

    class Registry:
        calls = []

        def register(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    monkeypatch.setattr(quest_indexer, "QuestCache", Cache)
    monkeypatch.setattr(quest_indexer, "AssetCache", AssetCache)
    monkeypatch.setattr(
        quest_indexer,
        "discover_quests",
        lambda assets_root, cache, asset_cache: {"Story": [value]},
    )
    registry = Registry()

    quest_indexer.index(tmp_path / "assets", registry)

    assert registry.calls == [
        (
            (
                source,
                "quest",
                "Final Quest",
                (
                    tmp_path
                    / "docs"
                    / "quests"
                    / "story"
                    / "bandit-camp"
                    / "final-quest.md"
                ),
            ),
            {"authoritative": True},
        ),
        (("/Game/Characters/Charles.Charles_C", "npc", "Charles Reinold"), {}),
    ]
