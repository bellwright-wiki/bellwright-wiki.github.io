from __future__ import annotations

import pytest

from generator import main as generator_main

pytestmark = pytest.mark.unit


class FakeIconCache:
    def __init__(self, assets_root, output_dir):
        self.assets_root = assets_root
        self.output_dir = output_dir
        self.copied = False

    def copy_pending(self):
        events.append("copy-icons")
        self.copied = True


events: list[str] = []


def _patch_pipeline(monkeypatch, *, fail_at: str | None = None):
    events.clear()
    monkeypatch.setattr(generator_main, "configure_logging", lambda: None)
    monkeypatch.setattr(
        generator_main.entity.registry, "clear", lambda: events.append("clear")
    )
    monkeypatch.setattr(generator_main, "IconCache", FakeIconCache)
    monkeypatch.setattr(
        generator_main,
        "copy_site_assets",
        lambda *_: events.append("copy-site-assets"),
    )

    indexers = ("animals", "characters", "items", "merchants", "quests")
    renderers = ("animals", "characters", "items", "merchants", "quests")

    indexer_modules = {
        "animals": generator_main.animal,
        "characters": generator_main.character,
        "items": generator_main.item,
        "merchants": generator_main.merchant,
        "quests": generator_main.quest,
    }
    for name in indexers:

        def indexer(*_args, _name=name):
            events.append(f"index:{_name}")
            if fail_at == f"index:{_name}":
                raise RuntimeError(_name)
            return {"domain": _name}

        monkeypatch.setattr(indexer_modules[name], "index", indexer)

    renderer_modules = {
        "animals": generator_main.animal_renderer,
        "characters": generator_main.character_renderer,
        "items": generator_main.item_renderer,
        "merchants": generator_main.merchant_renderer,
        "quests": generator_main.quest_renderer,
    }
    for name in renderers:

        def render(data, *_args, _name=name):
            events.append(f"render:{_name}")
            assert data == {"domain": _name}
            assert all(f"index:{domain}" in events for domain in indexers)
            if fail_at == f"render:{_name}":
                raise RuntimeError(_name)
            return [_name]

        monkeypatch.setattr(renderer_modules[name], "render", render)

    monkeypatch.setattr(
        generator_main.common,
        "write_index_page",
        lambda *_: events.append("index-page"),
    )
    monkeypatch.setattr(
        generator_main.common,
        "add_page_navigation",
        lambda *_: events.append("navigation"),
    )


def test_main_completes_indexing_before_rendering_and_copies_assets_last(monkeypatch):
    _patch_pipeline(monkeypatch)

    generator_main.main()

    domains = ("animals", "characters", "items", "merchants", "quests")
    index_positions = [events.index(f"index:{name}") for name in domains]
    render_positions = [events.index(f"render:{name}") for name in domains]
    assert max(index_positions) < min(render_positions)
    assert events.index("index-page") < events.index("navigation")
    assert events.index("navigation") < events.index("copy-icons")
    assert events.index("copy-icons") < events.index("copy-site-assets")


@pytest.mark.parametrize("failure", ["index:items", "render:items"])
def test_main_does_not_copy_assets_when_content_generation_fails(monkeypatch, failure):
    _patch_pipeline(monkeypatch, fail_at=failure)

    with pytest.raises(RuntimeError, match="items"):
        generator_main.main()

    assert "copy-icons" not in events
    assert "copy-site-assets" not in events
