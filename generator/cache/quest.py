"""Cached quest asset discovery and JSON parsing."""

from pathlib import Path

from .json import load_json, normalize_objects

QUEST_ROOT = Path("Bellwright/Content/Mist/Data/Quests")


class QuestCache:
    """Discover and cache quest JSON objects."""

    def __init__(self, assets: Path) -> None:
        self.assets = assets
        self.root = assets / QUEST_ROOT
        self._objects: dict[Path, list[dict]] = {}
        self._paths: tuple[Path, ...] | None = None

    def paths(self) -> tuple[Path, ...]:
        """Return all quest JSON paths."""
        if self._paths is None:
            if not self.root.is_dir():
                self._paths = ()
            else:
                self._paths = tuple(
                    path for path in self.root.rglob("*.json") if path.is_file()
                )

        return self._paths

    def objects(self, path: Path) -> list[dict]:
        """Return parsed objects for a quest JSON file."""
        objects = self._objects.get(path)

        if objects is None:
            objects = normalize_objects(load_json(path))
            self._objects[path] = objects

        return objects
