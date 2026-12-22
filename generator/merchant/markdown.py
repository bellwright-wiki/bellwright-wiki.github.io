from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..navigation import breadcrumb_include
from .scanner import merchant_type_slug


def _cell(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return str(value).replace("|", r"\|").replace("\r\n", "\n").replace("\n", "<br>")


def render_merchant_type_page(
    merchant_type: str,
    merchants: list[dict[str, Any]],
) -> str:
    """Render one merchant-type page with one table per merchant."""
    title = merchants[0]["type_title"] if merchants else f"{merchant_type} Merchants"
    description = f"Trading offers and prices for {title.lower()} in Bellwright."

    lines = [
        "---",
        "layout: default",
        f"title: {json.dumps(title)}",
        f"description: {json.dumps(description)}",
        "---",
        "",
        *breadcrumb_include(),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
    ]

    columns = (
        ("Item", "item"),
        ("Action", "action"),
        ("Quantity", "quantity"),
        ("Package", "package"),
        ("Price", "price"),
    )

    entries = sorted(
        merchants,
        key=lambda merchant: (
            merchant["title"].casefold(),
            merchant["location"].casefold(),
            merchant["npc"].casefold(),
        ),
    )

    for merchant in entries:
        lines.extend(
            [
                f"## {_cell(merchant['title'])}",
                "",
            ]
        )

        if merchant["npc"]:
            lines.append(f"**NPC:** {_cell(merchant['npc'])}")

        if merchant["location"]:
            lines.append(f"**Location:** {_cell(merchant['location'])}")

        lines.extend(
            [
                "",
                "| " + " | ".join(label for label, _ in columns) + " |",
                "| " + " | ".join("---" for _ in columns) + " |",
            ]
        )

        for offer in merchant["offers"]:
            lines.append(
                "| "
                + " | ".join(_cell(offer.get(key, "")) for _, key in columns)
                + " |"
            )

        lines.append("")

    if not entries:
        lines.extend(["*No merchants found.*", ""])

    return "\n".join(lines).rstrip() + "\n"


def write_merchant_pages(
    docs: Path,
    merchants: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Write merchant-type pages and return their index entries."""
    grouped: dict[str, list[dict[str, Any]]] = {}

    for merchant in merchants:
        grouped.setdefault(merchant["type"], []).append(merchant)

    output = docs / "merchants"
    pages = []

    for merchant_type in sorted(grouped, key=str.casefold):
        entries = grouped[merchant_type]
        slug = merchant_type_slug(merchant_type)

        page = output / f"{slug}.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(
            render_merchant_type_page(merchant_type, entries),
            encoding="utf-8",
        )

        pages.append(
            {
                "title": entries[0]["type_title"],
                "slug": f"merchants/{slug}",
            }
        )

    return pages
