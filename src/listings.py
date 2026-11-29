"""Links out to listings sites for an area. Linking only; no scraping."""

from urllib.parse import quote

from src.config import LISTING_URLS


def listing_links(
    district: str, templates: dict[str, str] = LISTING_URLS
) -> dict[str, str]:
    """Return {site name: search URL} for a postcode district such as "CV4"."""
    return {
        site: url.format(district=quote(district.strip().upper()))
        for site, url in templates.items()
    }
