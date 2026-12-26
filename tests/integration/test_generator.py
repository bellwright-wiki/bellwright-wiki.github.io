from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

from generator import main as generator_main

pytestmark = [
    pytest.mark.integration,
    pytest.mark.assets,
    pytest.mark.slow,
]

_LINK_PATTERN = re.compile(r"!?(?:\[[^\]]*\])\(([^)]+)\)")


@pytest.fixture(scope="module")
def generated_docs(tmp_path_factory, assets_root: Path, monkeypatch_module):
    root = tmp_path_factory.mktemp("full-generator")
    assets_link = root / "assets"
    assets_link.symlink_to(assets_root.resolve(), target_is_directory=True)
    docs = root / "docs"

    monkeypatch_module.setattr(generator_main, "ROOT", root)
    monkeypatch_module.setattr(generator_main, "ASSETS", assets_link)
    monkeypatch_module.setattr(generator_main, "DOCS", docs)
    monkeypatch_module.setattr(generator_main, "ICON_OUT", docs / "assets" / "icons")

    generator_main.main()
    first_snapshot = _snapshot(docs)
    generator_main.main()
    second_snapshot = _snapshot(docs)

    assert first_snapshot == second_snapshot
    return docs


@pytest.fixture(scope="module")
def monkeypatch_module():
    """Provide one monkeypatch context for the module-scoped generation fixture."""
    from _pytest.monkeypatch import MonkeyPatch

    patch = MonkeyPatch()
    yield patch
    patch.undo()


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file()
    }


def test_full_generator_creates_expected_documentation(generated_docs: Path):
    pages = tuple(generated_docs.rglob("*.md"))

    assert len(pages) > 1_000
    assert (generated_docs / "index.md").is_file()
    assert (generated_docs / "items" / "armors.md").is_file()
    assert (generated_docs / "quests" / "sidequests.md").is_file()
    assert (generated_docs / "animals" / "livestock.md").is_file()
    assert (generated_docs / "characters" / "traits.md").is_file()
    assert (generated_docs / "assets" / "T_Logo.webp").is_file()
    assert (generated_docs / "assets" / "icons").is_dir()


def test_generated_markdown_links_resolve_to_generated_files(generated_docs: Path):
    broken = []

    for page in generated_docs.rglob("*.md"):
        content = page.read_text(encoding="utf-8")
        for match in _LINK_PATTERN.finditer(content):
            target = match.group(1).split(" ", 1)[0].strip("<>")
            if not target or target.startswith(("https://", "http://", "mailto:", "#")):
                continue
            target_path = target.partition("#")[0]
            if not target_path:
                continue
            resolved = (page.parent / target_path).resolve()
            if not resolved.is_file():
                broken.append(f"{page.relative_to(generated_docs)} -> {target}")

    assert not broken, "Broken generated Markdown links:\n" + "\n".join(broken[:100])


def test_generation_is_deterministic(generated_docs: Path):
    assert _snapshot(generated_docs)


def test_generated_pages_contain_real_item_and_quest_content(generated_docs: Path):
    pages = tuple(generated_docs.rglob("*.md"))
    contents = [page.read_text(encoding="utf-8") for page in pages]
    combined = "\n".join(contents)

    assert "Simple Backpack Basket" in combined
    assert "A Banquet of Gold" in combined
    assert "Character Traits" in combined
