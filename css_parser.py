"""CSS parser for extracting URL references from stylesheets."""

import re
from pathlib import Path
from typing import List, Tuple
from urllib.parse import urljoin

from models.asset import Asset, AssetType


def extract_urls_from_css(css_content: str, base_url: str = "") -> List[str]:
    """Extract all URLs from CSS content."""
    urls = []
    # Match url(...) patterns, excluding data: URLs
    pattern = r'url\(["\']?([^)"\']+)["\']?\)'
    for match in re.finditer(pattern, css_content):
        url = match.group(1)
        if url.startswith("http"):
            urls.append(url)
        elif url.startswith("data:"):
            continue  # Skip embedded data URLs
        elif base_url and url.startswith("/"):
            # Relative URL - resolve against base_url
            urls.append(urljoin(base_url, url))
    return urls


def parse_css_file(css_path: Path, base_url: str = "") -> List[Asset]:
    """Parse a CSS file and extract asset URLs."""
    css_content = css_path.read_text(encoding="utf-8", errors="ignore")
    urls = extract_urls_from_css(css_content, base_url)
    assets = []
    for url in urls:
        assets.append(Asset(url=url, asset_type=AssetType.OTHER, original_path=str(css_path)))
    return assets


def rewrite_css_urls(css_content: str, url_map: dict) -> str:
    """Rewrite URLs in CSS content to local paths."""
    def replace_url(match):
        original_url = match.group(1)
        if original_url in url_map:
            return f"url('{url_map[original_url]}')"
        return match.group(0)

    pattern = r'url\(["\']?([^)"\']+)["\']?\)'
    return re.sub(pattern, replace_url, css_content)