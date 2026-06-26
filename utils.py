"""Utility functions for webflow-recover."""

import hashlib
import re
from urllib.parse import urlparse, unquote
from pathlib import Path
from typing import Optional


def get_filename_from_url(url: str) -> str:
    """Extract filename from URL, unquoting encoded characters."""
    parsed = urlparse(url)
    filename = unquote(parsed.path.split("/")[-1].split("?")[0])
    return filename or "asset"


def get_file_hash(file_path: Path) -> str:
    """Calculate SHA256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def is_webflow_cdn_url(url: str) -> bool:
    """Check if URL is from Webflow CDN."""
    return "cdn.prod.website-files.com" in url


def clean_url(url: str) -> str:
    """Clean URL by removing query parameters and fragments if needed."""
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def extract_svg_from_style(style_content: str) -> Optional[str]:
    """Extract SVG filename from style attribute content."""
    # Match base64 encoded or URL referenced SVGs
    match = re.search(r'background-image:\s*url\(["\']?(data:image/svg\+xml[^"\']+)["\']?\)', style_content)
    if match:
        return match.group(1)
    return None


def ensure_dir(path: Path) -> None:
    """Ensure directory exists."""
    path.mkdir(parents=True, exist_ok=True)