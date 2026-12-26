"""Character-domain indexing."""

from ..cache.character import CharacterCache
from .character_scanner import discover_character_data


def index(assets_root, registry):
    cache = CharacterCache(assets_root)
    data = discover_character_data(cache)
    for path in cache.loaded_paths():
        registry.register(path, "character-data", path.stem)
    return {"data": data}
