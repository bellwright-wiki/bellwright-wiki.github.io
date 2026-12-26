import pytest

from generator.cache.icon import IconCache, copy_site_assets, find_icon


@pytest.mark.unit
def test_icon_cache_resolves_unreal_references_and_caches_missing_icons(tmp_path):
    assets = tmp_path / "assets"
    content = assets / "Bellwright" / "Content" / "Icons"
    content.mkdir(parents=True)
    icon = content / "Sword.webp"
    icon.write_bytes(b"image")
    cache = IconCache(assets, tmp_path / "docs" / "assets" / "icons")

    assert cache.get("/Game/Icons/Sword.Sword") == icon
    assert cache.get("Game/Icons/Missing") is None
    assert cache.get("../../outside") is None


@pytest.mark.unit
def test_icon_cache_defers_and_deduplicates_file_copies(tmp_path):
    source = tmp_path / "source" / "icon.webp"
    source.parent.mkdir()
    source.write_bytes(b"icon-bytes")
    output = tmp_path / "docs" / "icons"
    cache = IconCache(tmp_path / "assets", output)

    first = cache.queue_copy(source, output)
    second = cache.queue_copy(source, output)

    assert first == second
    assert not first.exists()
    cache.copy_pending()
    assert first.read_bytes() == b"icon-bytes"


@pytest.mark.unit
def test_find_icon_checks_supported_reference_fields(tmp_path):
    assets = tmp_path / "assets"
    icon_dir = assets / "Bellwright" / "Content" / "UI"
    icon_dir.mkdir(parents=True)
    (icon_dir / "Food.ico").write_bytes(b"icon")
    cache = IconCache(assets, tmp_path / "docs" / "icons")

    assert find_icon({"Icon": {"ObjectPath": "/Game/UI/Food.Food"}}, cache) == (
        icon_dir / "Food.ico"
    )
    assert find_icon({"Icon": "invalid"}, cache) is None


@pytest.mark.unit
def test_copy_site_assets_copies_only_existing_files(tmp_path):
    assets = tmp_path / "assets"
    docs = tmp_path / "docs"
    assets.mkdir()
    (assets / "T_Logo.webp").write_bytes(b"logo")

    copy_site_assets(assets, docs)

    assert (docs / "assets" / "T_Logo.webp").read_bytes() == b"logo"
    assert not (docs / "assets" / "icons" / "favicon.ico").exists()
