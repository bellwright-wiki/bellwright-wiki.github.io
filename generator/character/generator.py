from pathlib import Path

from .. import icon
from .cache import CharacterCache
from .markdown import (
    write_injuries_page,
    write_morale_page,
    write_status_effects_page,
    write_traits_page,
)
from .scanner import discover_character_data

TITLE = "Characters"


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: icon.IconCache,
) -> dict:
    """Generate character morale, injury, status-effect, and trait pages."""
    cache = CharacterCache(assets)
    character_docs = docs / "characters"
    character_docs.mkdir(parents=True, exist_ok=True)

    data = discover_character_data(cache)

    write_morale_page(
        character_docs / "morale.md",
        data["morale"],
    )
    write_injuries_page(
        character_docs / "injuries.md",
        data["injuries"],
    )
    write_status_effects_page(
        character_docs / "status-effects.md",
        data["status_effects"],
        data["food_usage"],
    )
    write_traits_page(
        character_docs / "traits.md",
        data["traits"],
        icon_index,
        icon_out,
    )

    print(
        "INFO: Characters: "
        f"morale factors={len(data['morale'])}, "
        f"injuries={len(data['injuries'])}, "
        f"status effects={len(data['status_effects'])}, "
        f"traits={len(data['traits'])}, "
        f"food effect links={sum(len(items) for items in data['food_usage'].values())}"
    )

    return {
        "title": TITLE,
        "pages": [
            {"title": "Morale", "slug": "characters/morale"},
            {"title": "Injuries", "slug": "characters/injuries"},
            {"title": "Status Effects", "slug": "characters/status-effects"},
            {"title": "Traits", "slug": "characters/traits"},
        ],
    }
