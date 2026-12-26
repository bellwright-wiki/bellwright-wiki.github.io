from __future__ import annotations

import pytest

from generator.cache.icon import IconCache
from generator.cache.json import JsonCache

pytestmark = pytest.mark.unit


def test_json_cache_treats_invalid_encoding_and_missing_files_as_unavailable(tmp_path):
    invalid_encoding = tmp_path / "invalid-encoding.json"
    invalid_encoding.write_bytes(b"\xff\xfe")
    missing = tmp_path / "missing.json"
    cache = JsonCache()

    assert cache.load(invalid_encoding) is None
    assert cache.load(missing) is None
    assert cache.load(invalid_encoding) is None


def test_icon_copy_failure_propagates_without_silently_dropping_asset(tmp_path):
    source = tmp_path / "missing.webp"
    output = tmp_path / "docs" / "icons"
    cache = IconCache(tmp_path / "assets", output)
    destination = cache.queue_copy(source, output)

    with pytest.raises(FileNotFoundError):
        cache.copy_pending()

    assert not destination.exists()


def test_icon_cache_prefers_webp_before_ico_and_caches_resolution(tmp_path):
    assets = tmp_path / "assets"
    icon_dir = assets / "Bellwright" / "Content" / "UI"
    icon_dir.mkdir(parents=True)
    webp = icon_dir / "Food.webp"
    ico = icon_dir / "Food.ico"
    webp.write_bytes(b"webp")
    ico.write_bytes(b"ico")
    cache = IconCache(assets, tmp_path / "docs" / "icons")

    assert cache.get("/Game/UI/Food") == webp
    webp.unlink()
    assert cache.get("/Game/UI/Food") == webp
