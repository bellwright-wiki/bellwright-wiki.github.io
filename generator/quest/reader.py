"""Read exported Unreal JSON objects."""

from pathlib import Path

from ..json import load_json, normalize_objects


def read_objects(path: Path) -> list[dict]:
    """Read and normalize objects from an exported JSON file."""
    return normalize_objects(load_json(path))
