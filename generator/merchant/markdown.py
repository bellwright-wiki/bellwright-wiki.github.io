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


def _render_table(
    headers: list[str],
    rows: list[dict[str, Any]],
) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]

    for row in rows:
        cells = [_cell(row.get(header, "")) for header in headers]
        lines.append("| " + " | ".join(cells) + " |")

    return lines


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

    headers = [
        "Item",
        "Action",
        "Quantity",
        "Package",
        "Price",
        "Unlock requirements",
    ]
    entries = sorted(
        merchants,
        key=lambda merchant: (
            merchant["location"].casefold(),
            merchant["title"].casefold(),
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

        lines.append("")

        rows = [
            {
                "Item": offer["item"],
                "Action": offer["action"],
                "Quantity": offer["quantity"],
                "Package": offer["package"],
                "Price": offer["price"],
                "Unlock requirements": offer["unlock"],
            }
            for offer in merchant["offers"]
        ]
        lines.extend(_render_table(headers, rows))
        lines.append("")

    if not entries:
        lines.extend(["*No merchants found.*", ""])

    return "\n".join(lines).rstrip() + "\n"


def write_merchant_type_page(
    output: Path,
    merchant_type: str,
    merchants: list[dict[str, Any]],
) -> None:
    """Write one generated page for a merchant type."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        render_merchant_type_page(merchant_type, merchants),
        encoding="utf-8",
    )


def write_merchant_pages(
    docs: Path,
    merchants: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Write all merchant-type pages and return their index entries."""
    grouped: dict[str, list[dict[str, Any]]] = {}

    for merchant in merchants:
        grouped.setdefault(merchant["type"], []).append(merchant)

    pages = []
    for merchant_type in sorted(grouped, key=str.casefold):
        entries = grouped[merchant_type]
        slug = merchant_type_slug(merchant_type)

        write_merchant_type_page(
            docs / "merchants" / f"{slug}.md",
            merchant_type,
            entries,
        )
        pages.append(
            {
                "title": entries[0]["type_title"],
                "slug": f"merchants/{slug}",
            }
        )

    return pages
