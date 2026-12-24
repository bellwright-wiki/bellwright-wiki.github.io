"""Read exported Unreal JSON objects."""

from pathlib import Path

from ..cache import load_json


def read_objects(path: Path) -> list[dict]:
    """Read and normalize objects from an exported JSON file."""
    value = load_json(path)

    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]

    if isinstance(value, dict):
        objects = value.get("Objects")

        if isinstance(objects, list):
            return [item for item in objects if isinstance(item, dict)]

        return [value]

    return []
