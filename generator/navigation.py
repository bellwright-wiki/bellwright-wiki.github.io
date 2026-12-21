"""Navigation helpers for generated Jekyll pages."""


def breadcrumb_include() -> list[str]:
    """Return the standard breadcrumb include."""
    return [
        "",
        "{% include breadcrumbs.html %}",
        "",
    ]
