"""Navigation and SEO helpers for generated Jekyll pages."""


def breadcrumb_include() -> list[str]:
    """Return the standard breadcrumb include."""
    return [
        "",
        "{% include breadcrumbs.html %}",
        "",
    ]


def seo_description(value: str, limit: int = 160) -> str:
    """Normalize and limit a search description."""
    description = " ".join(value.split())

    if len(description) <= limit:
        return description

    truncated = description[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")

    return f"{truncated}…"
