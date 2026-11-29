"""Tests for src.data_files (no network: the download function is faked)."""

import pytest

from src.data_files import ensure_data_files, sha256

CONTENT = b'{"type": "FeatureCollection"}'


def test_missing_file_is_downloaded_and_verified(tmp_path):
    target = tmp_path / "sub" / "areas.geojson"
    files = {"areas.geojson": (target, sha256(CONTENT))}
    urls = []
    fetched = ensure_data_files(
        files, "https://x/", lambda url: urls.append(url) or CONTENT
    )
    assert fetched == [target]
    assert urls == ["https://x/areas.geojson"]
    assert target.read_bytes() == CONTENT


def test_existing_file_is_not_downloaded(tmp_path):
    target = tmp_path / "areas.geojson"
    target.write_bytes(b"local build")
    files = {"areas.geojson": (target, sha256(CONTENT))}
    assert ensure_data_files(files, "https://x/", lambda url: pytest.fail()) == []
    assert target.read_bytes() == b"local build"


def test_hash_mismatch_is_refused_and_nothing_written(tmp_path):
    target = tmp_path / "areas.geojson"
    files = {"areas.geojson": (target, sha256(CONTENT))}
    with pytest.raises(ValueError):
        ensure_data_files(files, "https://x/", lambda url: b"tampered")
    assert not target.exists()
