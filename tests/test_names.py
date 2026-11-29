"""Tests for src.names, src.listings and the pure helpers in src.commute."""

import pandas as pd
import pytest

from src.commute import minutes_at
from src.names import neighbourhood_names

MSOA_NAMES = pd.DataFrame(
    {
        "msoa_name": ["Coventry 042", "Warwick 001"],
        "neighbourhood": ["Cannon Park & University", "Kenilworth North"],
    }
)


def test_lsoa_gets_its_msoa_neighbourhood():
    lsoas = pd.DataFrame(
        {"lsoa_code": ["X1", "X2"], "lsoa_name": ["Coventry 042C", "Warwick 001B"]}
    )
    result = neighbourhood_names(lsoas, MSOA_NAMES)
    assert result["neighbourhood"].tolist() == [
        "Cannon Park & University",
        "Kenilworth North",
    ]


def test_missing_neighbourhood_raises():
    lsoas = pd.DataFrame({"lsoa_code": ["X"], "lsoa_name": ["Rugby 004A"]})
    with pytest.raises(ValueError):
        neighbourhood_names(lsoas, MSOA_NAMES)


def test_minutes_at_speed():
    # 1.5 km at 15 km/h is 6 minutes; 800 m at 4.8 km/h is 10 minutes.
    assert minutes_at([1500.0], 15.0)[0] == pytest.approx(6.0)
    assert minutes_at([800.0], 4.8)[0] == pytest.approx(10.0)


def test_listing_links_use_postcode_district():
    from src.listings import listing_links

    links = listing_links(" cv4 ", {"Site": "https://example.com/{district}.html"})
    assert links == {"Site": "https://example.com/CV4.html"}
