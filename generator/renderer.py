import json
from pathlib import Path


def page_front_matter(title: str, description: str | None = None) -> list[str]:
    """Return standard page frontmatter and breadcrumb markup."""
    lines = [
        "---",
        "layout: default",
        f"title: {json.dumps(title)}",
    ]

    if description:
        lines.append(f"description: {json.dumps(description)}")

    lines.extend(
        [
            "---",
            "",
            "{% include breadcrumbs.html %}",
            "",
        ]
    )

    return lines


def _render_group(group: dict) -> list[str]:
    """Render one generator group."""
    lines = [
        '<div class="data-group" markdown="1">',
        "",
        f"## {group['title']}",
        "",
    ]

    lines.extend(
        f"- [{page['title']}]({page['slug']}.md)"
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

    description = (
        "Bellwright Wiki covering quests, items, characters, animals, "
        "and merchants, with game data for equipment, resources, NPCs, "
        "and quest details."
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
        "A searchable **Bellwright** wiki built directly from game assets.",
        "",
        f"![Game Version](https://img.shields.io/badge/Game%20Version-{version}-black?logo=unrealengine)",
        "[![GitHub](https://img.shields.io/badge/Source%20Code-GitHub-black?logo=github)](https://github.com/r0ute/bw-wiki)",
        *_render_data(page_groups),
    ]

    output.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
