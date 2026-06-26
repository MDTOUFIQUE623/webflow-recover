"""HTML parser for extracting asset URLs from Webflow sites."""

import re
from pathlib import Path
from typing import List, Set, Tuple
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from models.asset import Asset, AssetType
from config import Config


def extract_assets_from_html(html_path: Path, base_url: str = "") -> List[Asset]:
    """Extract all asset URLs from an HTML file."""
    html_content = html_path.read_text(encoding="utf-8")
    return extract_assets_from_html_content(html_content, base_url)


def extract_assets_from_html_content(html_content: str, base_url: str = "") -> List[Asset]:
    """Extract all asset URLs from HTML string."""
    soup = BeautifulSoup(html_content, "lxml")
    assets: List[Asset] = []

    # Extract from various elements
    assets.extend(_extract_img_assets(soup, base_url))
    assets.extend(_extract_script_assets(soup, base_url))
    assets.extend(_extract_link_assets(soup, base_url))
    assets.extend(_extract_source_assets(soup, base_url))
    assets.extend(_extract_video_assets(soup, base_url))
    assets.extend(_extract_audio_assets(soup, base_url))
    assets.extend(_extract_iframe_assets(soup, base_url))
    assets.extend(_extract_picture_assets(soup, base_url))
    assets.extend(_extract_object_assets(soup, base_url))
    assets.extend(_extract_style_attr_assets(soup, base_url))
    assets.extend(_extract_data_attr_assets(soup, base_url))

    return assets


def _extract_img_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <img> elements."""
    assets = []
    for img in soup.find_all("img"):
        src = img.get("src")
        if src and src.startswith("http"):
            assets.append(Asset(url=src, asset_type=AssetType.IMAGE, original_path=src))

        # Check srcset
        srcset = img.get("srcset")
        if srcset:
            for url in _parse_srcset(srcset):
                if url.startswith("http"):
                    assets.append(Asset(url=url, asset_type=AssetType.IMAGE, original_path=srcset))
    return assets


def _extract_script_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <script> elements."""
    assets = []
    for script in soup.find_all("script"):
        src = script.get("src")
        if src and src.startswith("http"):
            assets.append(Asset(url=src, asset_type=AssetType.JS, original_path=src))
    return assets


def _extract_link_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <link> elements (CSS, favicons, etc.)."""
    assets = []
    for link in soup.find_all("link"):
        rel = link.get("rel", [])
        href = link.get("href")

        if not href or not href.startswith("http"):
            continue

        rel_values = rel if isinstance(rel, list) else [rel]

        # CSS files
        if "stylesheet" in rel_values or link.get("type") == "text/css":
            assets.append(Asset(url=href, asset_type=AssetType.CSS, original_path=href))
        # Favicons
        elif "icon" in rel_values or "shortcut" in rel_values or "apple-touch-icon" in rel_values:
            assets.append(Asset(url=href, asset_type=AssetType.IMAGE, original_path=href))
    return assets


def _extract_source_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <source> elements (video, audio, images)."""
    assets = []
    for source in soup.find_all("source"):
        src = source.get("src")
        if src and src.startswith("http"):
            source_type = source.get("type", "")
            if "video" in source_type:
                assets.append(Asset(url=src, asset_type=AssetType.VIDEO, original_path=src))
            elif "audio" in source_type:
                assets.append(Asset(url=src, asset_type=AssetType.AUDIO, original_path=src))
            else:
                # Could be image in <picture>
                assets.append(Asset(url=src, asset_type=AssetType.IMAGE, original_path=src))

        # Check srcset on source
        srcset = source.get("srcset")
        if srcset:
            for url in _parse_srcset(srcset):
                if url.startswith("http"):
                    assets.append(Asset(url=url, asset_type=AssetType.IMAGE, original_path=srcset))
    return assets


def _extract_video_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <video> elements."""
    assets = []
    for video in soup.find_all("video"):
        src = video.get("src")
        if src and src.startswith("http"):
            assets.append(Asset(url=src, asset_type=AssetType.VIDEO, original_path=src))

        poster = video.get("poster")
        if poster and poster.startswith("http"):
            assets.append(Asset(url=poster, asset_type=AssetType.IMAGE, original_path=poster))

        # Check srcset
        srcset = video.get("srcset")
        if srcset:
            for url in _parse_srcset(srcset):
                if url.startswith("http"):
                    assets.append(Asset(url=url, asset_type=AssetType.IMAGE, original_path=src))
    return assets


def _extract_audio_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <audio> elements."""
    assets = []
    for audio in soup.find_all("audio"):
        src = audio.get("src")
        if src and src.startswith("http"):
            assets.append(Asset(url=src, asset_type=AssetType.AUDIO, original_path=src))
    return assets


def _extract_iframe_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <iframe> elements (for embedded content)."""
    assets = []
    for iframe in soup.find_all("iframe"):
        src = iframe.get("src")
        if src and src.startswith("http"):
            # Note: We typically don't download iframes, but log them
            # For now, we'll skip downloading embedded pages
    return assets


def _extract_picture_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <picture> elements (already handled by img/source inside)."""
    # Assets inside <picture> are extracted by _extract_img_assets and _extract_source_assets
    return []


def _extract_object_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from <object> elements."""
    assets = []
    for obj in soup.find_all("object"):
        data = obj.get("data")
        if data and data.startswith("http"):
            assets.append(Asset(url=data, asset_type=AssetType.OTHER, original_path=data))

        # Check type attribute
        obj_type = obj.get("type", "")
        if "image" in obj_type:
            # Re-classify if we know it's an image
            pass
    return assets


def _extract_style_attr_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from style="" attributes."""
    assets = []
    for element in soup.find_all(style=True):
        style = element.get("style", "")
        urls = _extract_urls_from_css(style)
        for url in urls:
            if url.startswith("http"):
                assets.append(Asset(url=url, asset_type=AssetType.OTHER, original_path=style))
    return assets


def _extract_data_attr_assets(soup: BeautifulSoup, base_url: str) -> List[Asset]:
    """Extract assets from data-* attributes (Webflow-specific)."""
    assets = []

    # data-video-urls attribute (comma-separated list of video URLs)
    for element in soup.find_all(attrs={"data-video-urls": True}):
        video_urls = element.get("data-video-urls", "")
        for url in video_urls.split(","):
            url = url.strip()
            if url and url.startswith("http"):
                assets.append(Asset(url=url, asset_type=AssetType.VIDEO, original_path="data-video-urls"))

    # data-poster-url attribute
    for element in soup.find_all(attrs={"data-poster-url": True}):
        poster_url = element.get("data-poster-url", "")
        if poster_url and poster_url.startswith("http"):
            assets.append(Asset(url=poster_url, asset_type=AssetType.IMAGE, original_path="data-poster-url"))

    return assets


def _parse_srcset(srcset: str) -> List[str]:
    """Parse srcset attribute to extract URLs."""
    urls = []
    for part in srcset.split(","):
        part = part.strip()
        if part:
            # srcset can be "url width" or just "url"
            url = part.split()[0]
            urls.append(url)
    return urls


def _extract_urls_from_css(css: str) -> List[str]:
    """Extract URLs from CSS content."""
    urls = []
    # Match url(...) patterns
    pattern = r'url\(["\']?([^)"\']+)["\']?\)'
    for match in re.finditer(pattern, css):
        url = match.group(1)
        if url.startswith("http"):
            urls.append(url)
        elif url.startswith("data:"):
            # Embedded data URL - skip for now
            pass
        else:
            # Relative URL - could resolve against base_url
            pass
    return urls