from __future__ import annotations

from pathlib import Path
from typing import Any

from ..item.cache import AssetCache, game_path, reference_name

NPC_ROOT = Path("Bellwright") / "Content" / "Mist" / "Characters" / "NPC"


class MerchantCache:
    """Resolve merchant assets through the shared JSON asset cache."""

    def __init__(self, assets_root: Path) -> None:
        self.assets = AssetCache(assets_root)
        self.npc_root = assets_root / NPC_ROOT

    def npc_templates(self):
        """Yield NPC assets that reference a merchant orders profile."""
        for path in self.assets.paths:
            try:
                path.relative_to(self.npc_root)
            except ValueError:
                continue

            if self.properties(path).get("TraderProfileClass"):
                yield path

    def properties(self, path: Path) -> dict[str, Any]:
        return self.assets.properties(path)

    def objects(self, path: Path) -> list[dict[str, Any]]:
        return self.assets.objects(path)

    def referenced_asset(self, value: Any) -> Path | None:
        object_path = game_path(value)
        return self.assets.game_object(object_path) if object_path else None

    def table_rows(self, path: Path) -> dict[str, Any]:
        """Return rows from a MistTraderRandomOfferRow data table."""
        for obj in self.objects(path):
            if obj.get("Type") != "DataTable":
                continue

            properties = obj.get("Properties")
            if not isinstance(properties, dict):
                continue

            row_struct = reference_name(properties.get("RowStruct"))
            if row_struct != "MistTraderRandomOfferRow":
                continue

            rows = obj.get("Rows")
            return rows if isinstance(rows, dict) else {}

        return {}
