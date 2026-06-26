"""HTML rewriter to replace CDN URLs with local paths."""

import re
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse, unquote

from bs4 import BeautifulSoup

from config import Config, get_asset_type_from_extension


def rewrite_html(html_content: str, url_map: Dict[str, str]) -> Tuple[str, int]:
    """Rewrite HTML content, replacing CDN URLs with local paths.

    Returns the rewritten HTML and count of replacements made.
    """
    soup = BeautifulSoup(html_content, "lxml")
    replacements = 0

    # Rewrite img src
    for img in soup.find_all("img"):
        src = img.get("src")
        if src and src in url_map:
            img["src"] = url_map[src]
            replacements += 1

    # Rewrite img srcset
    for img in soup.find_all("img"):
        srcset = img.get("srcset")
        if srcset:
            new_srcset = _rewrite_srcset(srcset, url_map)
            if new_srcset != srcset:
                img["srcset"] = new_srcset
                replacements += 1

    # Rewrite script src
    for script in soup.find_all("script"):
        src = script.get("src")
        if src and src in url_map:
            script["src"] = url_map[src]
            replacements += 1

    # Rewrite link href (CSS, icons)
    for link in soup.find_all("link"):
        href = link.get("href")
        if href and href in url_map:
            link["href"] = url_map[href]
            replacements += 1

    # Rewrite source src
    for source in soup.find_all("source"):
        src = source.get("src")
        if src and src in url_map:
            source["src"] = url_map[src]
            replacements += 1

        srcset = source.get("srcset")
        if srcset:
            new_srcset = _rewrite_srcset(srcset, url_map)
            if new_srcset != srcset:
                source["srcset"] = new_srcset
                replacements += 1

    # Rewrite video src and poster
    for video in soup.find_all("video"):
        src = video.get("src")
        if src and src in url_map:
            video["src"] = url_map[src]
            replacements += 1

        poster = video.get("poster")
        if poster and poster in url_map:
            video["poster"] = url_map[poster]
            replacements += 1

    # Rewrite audio src
    for audio in soup.find_all("audio"):
        src = audio.get("src")
        if src and src in url_map:
            audio["src"] = url_map[src]
            replacements += 1

    # Rewrite style attribute URLs
    for element in soup.find_all(style=True):
        style = element.get("style", "")
        new_style = _rewrite_style_urls(style, url_map)
        if new_style != style:
            element["style"] = new_style
            replacements += 1

    # Rewrite data-video-urls
    for element in soup.find_all(attrs={"data-video-urls": True}):
        video_urls = element.get("data-video-urls", "")
        new_urls = _rewrite_data_urls(video_urls, url_map)
        if new_urls != video_urls:
            element["data-video-urls"] = new_urls
            replacements += 1

    # Rewrite data-poster-url
    for element in soup.find_all(attrs={"data-poster-url": True}):
        poster_url = element.get("data-poster-url", "")
        if poster_url in url_map:
            element["data-poster-url"] = url_map[poster_url]
            replacements += 1

    return str(soup), replacements


def _rewrite_srcset(srcset: str, url_map: Dict[str, str]) -> str:
    """Rewrite URLs in srcset attribute."""
    parts = []
    for item in srcset.split(","):
        item = item.strip()
        if not item:
            continue
        # Split into URL and descriptor (e.g., "image.png 1x")
        segments = item.split()
        if segments:
            original_url = segments[0]
            if original_url in url_map:
                segments[0] = url_map[original_url]
            parts.append(" ".join(segments))
    return ", ".join(parts)


def _rewrite_style_urls(style: str, url_map: Dict[str, str]) -> str:
    """Rewrite URLs in style attribute."""
    def replace_url(match):
        original_url = match.group(1)
        if original_url in url_map:
            return f"url('{url_map[original_url]}')"
        return match.group(0)

    pattern = r'url\(["\']?([^)"\']+)["\']?\)'
    return re.sub(pattern, replace_url, style)


def _rewrite_data_urls(data_urls: str, url_map: Dict[str, str]) -> str:
    """Rewrite comma-separated URLs in data attributes."""
    urls = [url.strip() for url in data_urls.split(",")]
    rewritten = []
    for url in urls:
        if url in url_map:
            rewritten.append(url_map[url])
        else:
            rewritten.append(url)
    return ", ".join(rewritten)