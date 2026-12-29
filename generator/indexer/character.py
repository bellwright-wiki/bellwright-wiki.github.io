"""Character-domain indexing."""

from ..cache.character import CharacterCache
from .character_scanner import discover_character_data


def index(assets_root, registry):
    cache = CharacterCache(assets_root)
    data = discover_character_data(cache)
    docs = assets_root.parent / "docs" / "characters"

    for effect in data.get("status_effects", {}).values():
        registry.register(
            effect["asset_path"],
            "status-effect",
            effect["name"],
            docs / "status-effects.md",
            authoritative=True,
        )

    for trait in data.get("traits", []):
        registry.register(
            trait["asset_path"],
            "character-trait",
            trait["name"],
            None,
            authoritative=True,
        )

    for factor in data.get("morale", []):
        registry.register(
            factor["asset_path"],
            "morale-factor",
            factor["name"],
            docs / "morale.md",
            authoritative=True,
        )

    for path in cache.loaded_paths():
        registry.register(path, "character-data", path.stem)

    return {"data": data}
