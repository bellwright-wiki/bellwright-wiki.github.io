from pathlib import Path

from .navigation import seo_description


def _render_group(group: dict) -> list[str]:
    """Render one generator group."""
    lines = [
        '<div class="data-group" markdown="1">',
        "",
        f"## {group['title']}",
        "",
    ]

    lines.extend(
        f"- [{page['title']}]({page['slug']})"
        for page in sorted(
            group["pages"],
            key=lambda page: page["title"].lower(),
        )
    )

    lines.extend(
        [
            "",
            "</div>",
            "",
        ]
    )

    return lines


def _render_data(page_groups: list[dict]) -> list[str]:
    """Render generator groups in a CSS grid."""
    lines = [
        '<div class="data-groups">',
        "",
    ]

    for group in page_groups:
        lines.extend(_render_group(group))

    lines.extend(
        [
            "</div>",
            "",
        ]
    )

    return lines


def write_index_page(
    output: Path,
    page_groups: list[dict],
    logo: Path,
) -> None:
    """Write the root documentation index."""
    output.parent.mkdir(parents=True, exist_ok=True)

    version = (
        (output.parent.parent / "assets" / "version")
        .read_text(encoding="utf-8")
        .strip()
    )

    description = seo_description(
        "Search the Bellwright game database for items, quests, NPCs, "
        "merchants, crafting recipes, resources, weapons, armor, "
        "and gameplay information."
    )

    lines = [
        "---",
        "layout: default",
        "title: Bellwright Wiki",
        f"description: {description}",
        "---",
        '<div class="logo"></div>',
        "",
        "# Bellwright Wiki",
        "",
        "A searchable **Bellwright** database built directly from game assets, "
        "not guesswork.",
        "",
        f"![Game Version](https://img.shields.io/badge/Game%20Version-{version}-black?logo=unrealengine)",
        "[![GitHub](https://img.shields.io/badge/Source%20Code-GitHub-black?logo=github)](https://github.com/r0ute/bw-wiki)",
        *_render_data(page_groups),
    ]

    output.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
