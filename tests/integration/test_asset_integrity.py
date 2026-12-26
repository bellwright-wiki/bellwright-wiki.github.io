from pathlib import Path

import pytest

from generator.cache.json import JsonCache, discover_json

pytestmark = [pytest.mark.integration, pytest.mark.assets]


def test_all_extracted_game_json_files_are_valid(content_root: Path):
    paths = tuple(discover_json(content_root))
    cache = JsonCache()
    invalid = [path for path in paths if cache.load(path) is None]

    assert len(paths) >= 8_000
    assert not invalid, "Invalid game JSON files:\n" + "\n".join(map(str, invalid[:50]))
