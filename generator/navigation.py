"""Shared helpers for generated Jekyll pages."""

import json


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
