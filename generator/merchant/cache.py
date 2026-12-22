from __future__ import annotations

from pathlib import Path
from typing import Any

from ..item.cache import AssetCache, game_path, reference_name

NPC_ROOT = Path("Bellwright") / "Content" / "Mist" / "Characters" / "NPC"
CONTENT_ROOT = Path("Bellwright") / "Content"


class MerchantCache:
    """Provide cached access to merchant-related assets."""

    def __init__(self, assets_root: Path) -> None:
        self.assets = AssetCache(assets_root)
        self.npc_root = assets_root / NPC_ROOT
        self._paths_by_casefold = {
            path.as_posix().casefold(): path for path in self.assets.paths
        }

        self._npc_paths = tuple(
            path for path in self.assets.paths if path.is_relative_to(self.npc_root)
        )
        self._table_rows: dict[Path, dict[str, Any]] = {}

    def npc_templates(self):
        """Yield NPC assets that reference a merchant profile."""
        for path in self._npc_paths:
            if self.properties(path).get("TraderProfileClass"):
                yield path

    def properties(self, path: Path) -> dict[str, Any]:
        return self.assets.properties(path)

    def referenced_asset(self, value: Any) -> Path | None:
        object_path = game_path(value)

        if not object_path.startswith("/Game/"):
            return None

        relative = object_path.removeprefix("/Game/").split(".", 1)[0]
        path = self.assets.assets_root / CONTENT_ROOT / (relative + ".json")

        if path.is_file():
            return path

        return self._paths_by_casefold.get(path.as_posix().casefold())

    def table_rows(self, path: Path) -> dict[str, Any]:
        """Return cached rows from a merchant offer data table."""
        if path not in self._table_rows:
            rows: dict[str, Any] = {}

            for obj in self.assets.objects(path):
                if obj.get("Type") != "DataTable":
                    continue

                properties = obj.get("Properties")
                if not isinstance(properties, dict):
                    continue

                if reference_name(properties.get("RowStruct")) != (
                    "MistTraderRandomOfferRow"
                ):
                    continue

                value = obj.get("Rows")
                rows = value if isinstance(value, dict) else {}
                break

            self._table_rows[path] = rows

        return self._table_rows[path]
