from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CONTENT = ASSETS / "Bellwright" / "Content"


@pytest.fixture(scope="session")
def project_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def assets_root() -> Path:
    if not CONTENT.is_dir():
        pytest.skip(
            "The assets submodule is not initialized; run "
            "`git submodule update --init --recursive`."
        )
    return ASSETS


@pytest.fixture(scope="session")
def content_root(assets_root: Path) -> Path:
    return assets_root / "Bellwright" / "Content"
