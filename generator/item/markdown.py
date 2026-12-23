from __future__ import annotations

from pathlib import Path

from ..navigation import page_front_matter


def markdown_value(value):
    if value is None:
        return ""

    return str(value).replace("|", r"\|").replace("\r\n", "\n").replace("\n", "<br>")


def render_table(
    rows,
    headers,
):
    if not headers:
        return []

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]

    lines += [
        "| "
        + " | ".join(
            markdown_value(
                row.get(
                    header,
                    "",
                )
            )
            for header in headers
        )
        + " |"
        for row in rows
    ]

    return lines


def _description(
    title: str,
    parent: str | None = None,
) -> str:
    if parent:
        return (
            f"Browse {title} in {parent} for Bellwright, including "
            "item stats, properties, and related game data."
        )

    return (
        f"Browse {title} items in Bellwright, including "
        "in-game stats, properties, and related data."
    )


def _group_description(title: str) -> str:
    return (
        f"Explore {title} item categories in Bellwright "
        "and browse their available game data."
    )


def render_page(
    title,
    *,
    rows=None,
    headers=None,
    links=None,
    parent=None,
):
    lines = [
        *page_front_matter(title, _description(title, parent)),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
    ]

    if links:
        lines.extend(f"- [{title}]({url})" for title, url in links)
        lines.append("")

    if rows is not None and headers:
        lines.extend(render_table(rows, headers))
        lines.append("")

    return "\n".join(lines)


def write_page(
    output: Path,
    title: str,
    *,
    rows=None,
    headers=None,
    links=None,
    parent=None,
):
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        render_page(
            title,
            rows=rows,
            headers=headers,
            links=links,
            parent=parent,
        ),
        encoding="utf-8",
    )


def render_tree_page(
    title: str,
    tree: list[str],
) -> str:
    lines = [
        *page_front_matter(title, _group_description(title)),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *tree,
        "",
    ]

    return "\n".join(lines)


def write_tree_page(
    output: Path,
    title: str,
    tree: list[str],
):
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        render_tree_page(title, tree),
        encoding="utf-8",
    )
