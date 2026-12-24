from pathlib import Path
from time import perf_counter

from . import icon, renderer
from .animal import generator as animal_generator
from .character import generator as character_generator
from .item import generator as item_generator
from .merchant import generator as merchant_generator
from .quest import generator as quest_generator

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
ICON_OUT = DOCS / "assets" / "icons"


def clean_output() -> None:
    """Remove generated documentation and assets."""
    DOCS.mkdir(parents=True, exist_ok=True)

    for path in DOCS.rglob("*.md"):
        path.unlink()

    if ICON_OUT.exists():
        for path in ICON_OUT.iterdir():
            if path.is_file():
                path.unlink()


def main() -> None:
    clean_output()
    icon_index = icon.build_icon_index(ASSETS)

    icon.copy_site_assets(
        ASSETS,
        DOCS,
    )
    generators = (
        animal_generator.generate,
        character_generator.generate,
        item_generator.generate,
        merchant_generator.generate,
        quest_generator.generate,
    )

    page_groups = []

    for generator in generators:
        started = perf_counter()

        try:
            page_groups.append(generator(ASSETS, DOCS, ICON_OUT, icon_index))
        finally:
            elapsed = perf_counter() - started
            print(f"TIMING: {generator.__module__}: {elapsed:.3f}s")

    renderer.write_index_page(
        DOCS / "index.md",
        page_groups,
        ASSETS / "T_Logo.webp",
    )


if __name__ == "__main__":
    main()
