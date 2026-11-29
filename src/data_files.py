"""Fetch the app's data files from the GitHub Release when no local copy exists."""

import hashlib
from collections.abc import Callable
from pathlib import Path

import requests

from src.config import DATA_RELEASE_FILES, DATA_RELEASE_URL


def sha256(content: bytes) -> str:
    """Hex SHA-256 digest of some bytes."""
    return hashlib.sha256(content).hexdigest()


def _download(url: str) -> bytes:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    return response.content


def ensure_data_files(
    files: dict[str, tuple[Path, str]] = DATA_RELEASE_FILES,
    base_url: str = DATA_RELEASE_URL,
    download: Callable[[str], bytes] = _download,
) -> list[Path]:
    """Download any missing data file and verify its hash; return paths fetched.

    Files already on disk are left alone, so a local build is never replaced.
    """
    fetched = []
    for name, (path, expected) in files.items():
        if path.exists():
            continue
        content = download(base_url + name)
        if sha256(content) != expected:
            raise ValueError(f"{name} from {base_url} failed its SHA-256 check")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        fetched.append(path)
    return fetched
