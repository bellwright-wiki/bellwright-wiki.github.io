"""Render quest documentation to Markdown."""

from pathlib import Path

from ..model.quest import Quest, QuestItem, QuestNode, QuestReward, QuestStep
from ..slug import slugify
from .common import page_front_matter


def _entity_name(name: str, asset_path: str, registry, source: Path) -> str:
    if registry is None or not asset_path:
        return name

    entity = registry.get(asset_path)

    if entity is None:
        return name

    link = registry.resolve_link(asset_path, source)

    if not link:
        return entity.display_name

    label = (
        entity.display_name.replace("\\", r"\\")
        .replace("[", r"\[")
        .replace("]", r"\]")
        .replace("|", r"\|")
    )
    return f"[{label}]({link})"


def _format_reward(
    reward: QuestReward,
    registry=None,
    source: Path | None = None,
) -> str:
    value = reward.name

    if source is not None:
        value = _entity_name(value, reward.asset_path, registry, source)

    if reward.min_amount is not None and reward.max_amount is not None:
        if reward.min_amount == reward.max_amount:
            amount = str(reward.min_amount)
        else:
            amount = f"{reward.min_amount}–{reward.max_amount}"

        value = f"{value} x {amount}"

    return value


def _format_rewards(
    rewards: tuple[QuestReward, ...],
    registry=None,
    source: Path | None = None,
) -> tuple[list[str], list[str]]:
    guaranteed = []
    random = []

    for reward in rewards:
        value = _format_reward(reward, registry, source)

        if reward.chance is None:
            guaranteed.append(value)
        else:
            random.append(value)

    return guaranteed, random


def _format_requirements(
    quest: Quest,
    registry=None,
    source: Path | None = None,
) -> list[str]:
    required_npcs = [
        _entity_name(name, quest.required_npc_asset_paths[index], registry, source)
        if source is not None and index < len(quest.required_npc_asset_paths)
        else name
        for index, name in enumerate(quest.required_npcs)
    ]
    required_quests = [
        _entity_name(name, quest.required_quest_asset_paths[index], registry, source)
        if source is not None and index < len(quest.required_quest_asset_paths)
        else name
        for index, name in enumerate(quest.required_quests)
    ]
    requirements = [
        *(f"NPC: {npc}" for npc in required_npcs),
        *(f"Quest: {required_quest}" for required_quest in required_quests),
    ]

    if quest.village_trust_requirement:
        requirements.append(f"Village Trust: {quest.village_trust_requirement}")

    if quest.village_liberation_requirement:
        requirements.append("Village: Liberated")

    return requirements


def _quest_rewards(
    quest: Quest,
    registry=None,
    source: Path | None = None,
) -> tuple[list[str], list[str]]:
    guaranteed = []

    if quest.village_trust_reward > 0:
        guaranteed.append(f"Village Trust x {quest.village_trust_reward}")

    if quest.village_prosperity_reward > 0:
        guaranteed.append(f"Village Prosperity x {quest.village_prosperity_reward}")

    if quest.money_reward > 0:
        guaranteed.append(f"Money x {quest.money_reward}")

    if quest.renown_reward > 0:
        guaranteed.append(f"Renown x {quest.renown_reward}")

    reward_guaranteed, random = _format_rewards(quest.rewards, registry, source)
    guaranteed.extend(reward_guaranteed)

    return guaranteed, random


def _quest_description(quest: Quest) -> str:
    objective = " ".join(quest.summary.split())

    if not objective:
        objective = next(
            (
                " ".join(step.summary.split())
                for step in quest.steps
                if step.summary.strip()
            ),
            "",
        )

    description = f"{quest.title} is a Bellwright quest."

    if objective:
        description = f"{description} {objective}"

    return description


def _category_description(title: str) -> str:
    return (
        f"Browse {title} quests in Bellwright, including "
        "quest objectives, requirements, NPCs, and rewards."
    )


def _write_quest_overview(
    lines: list[str],
    quest: Quest,
    registry=None,
    source: Path | None = None,
) -> None:
    requirements = _format_requirements(quest, registry, source)

    if not quest.giver and not quest.difficulty and not requirements:
        return

    difficulty = _escape_table_cell(quest.difficulty)
    giver_name = (
        _entity_name(quest.giver, quest.giver_asset_path, registry, source)
        if source is not None
        else quest.giver
    )
    giver = _escape_table_cell(giver_name)
    requirements_text = _escape_table_cell("<br>".join(requirements))

    lines.extend(
        [
            "## Quest Overview",
            "",
            "| Difficulty | Giver | Requirements |",
            "|---|---|---|",
            f"| {difficulty} | {giver} | {requirements_text} |",
            "",
        ]
    )


def _write_rewards(
    lines: list[str],
    quest: Quest,
    registry=None,
    source: Path | None = None,
) -> None:
    guaranteed, random = _quest_rewards(quest, registry, source)

    if not guaranteed and not random:
        return

    lines.extend(
        [
            "### Rewards",
            "",
        ]
    )

    lines.extend(f"- {reward}" for reward in guaranteed)

    if random:
        if guaranteed:
            lines.append("- **Random:**")
        else:
            lines.append("**Random:**")

        lines.extend(f"  - {reward}" for reward in random)

    lines.append("")


def _escape_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", "<br>")


def _format_item_list(
    items: tuple[QuestItem, ...],
    registry=None,
    source: Path | None = None,
) -> str:
    values = []

    for item in items:
        if item.min_amount == item.max_amount:
            amount = str(item.min_amount)
        else:
            amount = f"{item.min_amount}-{item.max_amount}"

        name = item.name
        if source is not None:
            name = _entity_name(name, item.asset_path, registry, source)
        values.append(f"{name} x {amount}")

    return "<br>".join(values)


def _format_step_name(step: QuestStep) -> str:
    name = step.name

    if step.optional:
        name = f"{name} (Optional)"

    return name


def _write_steps(
    lines: list[str],
    steps: tuple[QuestStep, ...],
    registry=None,
    source: Path | None = None,
) -> None:
    lines.extend(
        [
            "## Steps",
            "",
            "| # | Step | Summary | NPC | Bring | Completion |",
            "|---|---|---|---|---|---|",
        ]
    )

    number = 1
    index = 0

    while index < len(steps):
        step = steps[index]

        if not step.group_next:
            group = [step]
        else:
            group = [step]

            while index + 1 < len(steps) and steps[index].group_next:
                index += 1
                group.append(steps[index])

        for offset, grouped_step in enumerate(group, start=1):
            if len(group) == 1:
                step_number = str(number)
            else:
                step_number = f"{number}.{offset}"

            summary = _escape_table_cell(grouped_step.summary)
            npc_name = (
                _entity_name(
                    grouped_step.npc,
                    grouped_step.npc_asset_path,
                    registry,
                    source,
                )
                if source is not None
                else grouped_step.npc
            )
            npc = _escape_table_cell(npc_name)
            items = _escape_table_cell(
                _format_item_list(grouped_step.items, registry, source)
            )
            completion = _escape_table_cell(grouped_step.completion_text)

            lines.append(
                f"| {step_number} "
                f"| {_escape_table_cell(_format_step_name(grouped_step))} "
                f"| {summary} "
                f"| {npc} "
                f"| {items} "
                f"| {completion} |"
            )

        number += 1
        index += 1

    lines.append("")


def _write_quest_page(
    path: Path,
    quest: Quest,
    registry=None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *page_front_matter(
            quest.title,
            _quest_description(quest),
        ),
        f"# {quest.title}",
        '{: data-pagefind-meta="title"}',
        "",
    ]

    if quest.summary:
        lines.extend(
            [
                quest.summary,
                "",
            ]
        )

    _write_quest_overview(lines, quest, registry, path)
    _write_rewards(lines, quest, registry, path)

    if quest.steps:
        _write_steps(lines, quest.steps, registry, path)

    path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def _write_page(
    path: Path,
    title: str,
    lines: list[str],
    description: str | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    content = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *lines,
        "",
    ]

    path.write_text(
        "\n".join(content),
        encoding="utf-8",
    )


def _write_directory(
    node: QuestNode,
    directory: Path,
    registry=None,
) -> None:
    """Write quest pages while using tree nodes as directories."""
    if node.quest is not None:
        _write_quest_page(directory.with_suffix(".md"), node.quest, registry)

    if not node.children:
        return

    directory.mkdir(parents=True, exist_ok=True)

    for key, child in sorted(
        node.children.items(),
        key=lambda item: item[1].name.casefold(),
    ):
        _write_directory(child, directory / key, registry)


def _write_tree(
    lines: list[str],
    node: QuestNode,
    prefix: str = "",
    indent: int = 0,
) -> None:
    for key, child in sorted(
        node.children.items(),
        key=lambda item: item[1].name.casefold(),
    ):
        padding = "  " * indent

        if child.quest is not None:
            lines.append(f"{padding}- [{child.quest.title}]({prefix}{key}.md)")
            continue

        lines.append(f"{padding}- {child.name}")

        _write_tree(
            lines,
            child,
            f"{prefix}{key}/",
            indent + 1,
        )


def write_category(
    docs: Path,
    category_slug: str,
    tree: QuestNode,
    registry=None,
) -> None:
    """Write a quest category."""
    directory = docs / category_slug

    _write_directory(tree, directory, registry)

    index_lines: list[str] = []

    _write_tree(
        index_lines,
        tree,
        prefix=f"{category_slug}/",
    )

    _write_page(
        docs / f"{category_slug}.md",
        tree.name,
        index_lines,
        description=_category_description(tree.name),
    )


def _slugify(value: str) -> str:
    return slugify(value)


def _build_tree(category: str, quests: list[Quest]) -> QuestNode:
    root = {
        "name": category,
        "quest": None,
        "children": {},
    }

    for quest in quests:
        node = root

        for part in quest.relative_path:
            key = _slugify(part)

            if key:
                node = node["children"].setdefault(
                    key,
                    {
                        "name": part,
                        "quest": None,
                        "children": {},
                    },
                )

        node["quest"] = quest

    def build_node(node: dict) -> QuestNode:
        return QuestNode(
            name=node["name"],
            quest=node["quest"],
            children={
                key: build_node(child) for key, child in node["children"].items()
            },
        )

    return build_node(root)


def render(indexed, docs: Path, icon_out: Path, icon_index, registry) -> dict:
    quests_by_category = indexed["quests"]
    output = docs / "quests"
    output.mkdir(parents=True, exist_ok=True)
    pages = []
    for category, quests in quests_by_category.items():
        slug = category.lower()
        write_category(output, slug, _build_tree(category, quests), registry)
        pages.append({"title": category, "slug": f"quests/{slug}"})
    return {"title": "Quests", "pages": pages}
