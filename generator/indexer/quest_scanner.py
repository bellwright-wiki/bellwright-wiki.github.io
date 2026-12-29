"""Discover root quests and resolve their ordered subquests."""

from dataclasses import replace
from pathlib import Path

from ..asset_reference import game_path
from ..cache.quest import QUEST_ROOT, QuestCache
from .quest_model import Quest, QuestReward
from .quest_parser import (
    ObjectIndex,
    _float,
    _int,
    _reward_name,
    parse_quest,
    quest_name_and_title,
)

CATEGORY_BLACKLIST = {"BaseBringItemQuest"}


def _categories(assets: Path) -> dict[str, str]:
    """Discover quest categories and build a case-insensitive lookup."""
    root = assets / QUEST_ROOT

    if not root.is_dir():
        return {}

    return {
        path.name.casefold(): path.name
        for path in root.iterdir()
        if path.is_dir() and path.name not in CATEGORY_BLACKLIST
    }


def _category(
    relative: Path,
    categories: dict[str, str],
) -> str | None:
    for part in relative.parts:
        category = categories.get(part.casefold())

        if category:
            return category

    return None


def _sort_quests(
    quests_by_category: dict[str, list[Quest]],
) -> None:
    for quests in quests_by_category.values():
        quests.sort(
            key=lambda quest: (
                tuple(part.casefold() for part in quest.relative_path),
                quest.title.casefold(),
                quest.name.casefold(),
                quest.source.as_posix().casefold(),
            )
        )


def _resolve_path_collisions(
    quests_by_category: dict[str, list[Quest]],
) -> None:
    """Give root quests sharing a source directory distinct tree paths."""
    for quests in quests_by_category.values():
        counts: dict[tuple[str, ...], int] = {}

        for quest in quests:
            counts[quest.relative_path] = (
                counts.get(
                    quest.relative_path,
                    0,
                )
                + 1
            )

        for index, quest in enumerate(quests):
            if counts[quest.relative_path] < 2:
                continue

            quests[index] = replace(
                quest,
                relative_path=quest.relative_path + (quest.source.stem,),
            )


def _directory_indexes(
    cache: QuestCache,
) -> tuple[dict[Path, ObjectIndex], dict[str, str]]:
    """Build quest-step object indexes and canonical root quest titles."""
    indexes: dict[Path, ObjectIndex] = {}
    quest_titles: dict[str, str] = {}

    for path in cache.paths():
        objects = cache.objects(path)
        quest_identity = quest_name_and_title(objects, path.stem)

        if quest_identity is not None:
            name, title = quest_identity
            quest_titles[name.casefold()] = title

        for obj in objects:
            value = obj.get("Name")

            if not isinstance(value, str):
                continue

            name = value.strip()

            if not name or name.startswith("Default__"):
                continue

            if name.endswith("_C"):
                name = name[:-2]

            name = name.strip()

            if name:
                indexes.setdefault(path.parent, {})[name] = (path, objects)
                break

    return indexes, quest_titles


def _quest_properties(objects: list[dict]) -> dict:
    """Return the root quest properties from exported objects."""
    for obj in objects:
        properties = obj.get("Properties")

        if not isinstance(properties, dict):
            continue

        object_type = obj.get("Type", "")

        if (
            isinstance(object_type, str) and "quest" in object_type.casefold()
        ) or isinstance(properties.get("Subquests"), list):
            return properties

    return {}


def _resolve_table_rewards(
    quest: Quest,
    quest_objects: list[dict],
    asset_cache,
) -> Quest:
    """Expand quest loot-table rewards into their actual item rows."""
    if asset_cache is None:
        return quest

    properties = _quest_properties(quest_objects)
    item_reward = properties.get("ItemReward")

    if not isinstance(item_reward, dict):
        return quest

    outputs = item_reward.get("Outputs")
    output_count = (
        sum(
            isinstance(output, dict) and bool(_reward_name(output.get("ItemClass")))
            for output in outputs
        )
        if isinstance(outputs, list)
        else 0
    )

    tables = item_reward.get("Tables")

    if not isinstance(tables, list):
        return quest

    rewards = list(quest.rewards)
    resolved_rewards = rewards[:output_count]
    reward_index = output_count

    for table in tables:
        if not isinstance(table, dict):
            continue

        table_path = game_path(table.get("Table"))

        if not table_path:
            continue

        if reward_index >= len(rewards):
            break

        fallback = rewards[reward_index]
        reward_index += 1
        table_file = asset_cache.game_object(table_path)

        if table_file is None:
            resolved_rewards.append(fallback)
            continue

        table_objects = asset_cache.objects(table_file)
        rows = next(
            (
                obj.get("Rows")
                for obj in table_objects
                if isinstance(obj.get("Rows"), dict)
            ),
            None,
        )

        if not isinstance(rows, dict):
            resolved_rewards.append(fallback)
            continue

        row_rewards = []

        for row in rows.values():
            if not isinstance(row, dict):
                continue

            item_reference = row.get("Item")
            name = _reward_name(item_reference)
            asset_path = game_path(item_reference)

            if not name or not asset_path:
                continue

            row_min = _int(row.get("MinQuantity"), 1)
            row_max = _int(row.get("MaxQuantity"), row_min)

            min_amount = (
                fallback.min_amount * row_min
                if fallback.min_amount is not None
                else None
            )
            max_amount = (
                fallback.max_amount * row_max
                if fallback.max_amount is not None
                else None
            )

            row_chance = _float(row.get("Chance"), 100.0) / 100.0
            chance = (
                fallback.chance * row_chance if fallback.chance is not None else None
            )

            row_rewards.append(
                QuestReward(
                    name=name,
                    min_amount=min_amount,
                    max_amount=max_amount,
                    chance=chance,
                    per_roll=fallback.per_roll,
                    asset_path=asset_path,
                )
            )

        resolved_rewards.extend(row_rewards or [fallback])

    resolved_rewards.extend(rewards[reward_index:])

    return replace(quest, rewards=tuple(resolved_rewards))


def discover_quests(
    assets: Path,
    cache: QuestCache | None = None,
    asset_cache=None,
) -> dict[str, list[Quest]]:
    """Discover quests belonging to all discovered categories."""
    categories = _categories(assets)
    quests_by_category = {category: [] for category in categories.values()}

    cache = cache or QuestCache(assets)
    directory_indexes, quest_titles = _directory_indexes(cache)

    for path in cache.paths():
        try:
            relative = path.relative_to(assets)
        except ValueError:
            continue

        category = _category(
            relative,
            categories,
        )

        if category is None:
            continue

        objects = cache.objects(path)

        quest = parse_quest(
            path=path,
            relative_path=relative,
            category=category,
            objects=objects,
            directory_objects=directory_indexes.get(
                path.parent,
                {},
            ),
            quest_titles=quest_titles,
        )

        if quest is not None:
            quest = _resolve_table_rewards(quest, objects, asset_cache)
            quests_by_category[category].append(quest)

    _sort_quests(quests_by_category)
    _resolve_path_collisions(quests_by_category)
    _sort_quests(quests_by_category)

    return quests_by_category
