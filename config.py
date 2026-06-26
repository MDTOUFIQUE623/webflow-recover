"""Configuration for webflow-recover."""

from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Config:
    """Recovery configuration."""
    # Input sources
    input_html: Optional[Path] = None
    input_har: Optional[Path] = None
    url: Optional[str] = None

    # Output settings
    output_dir: Path = field(default_factory=lambda: Path("output"))

    # Asset extensions by type
    image_extensions: tuple = ("png", "jpg", "jpeg", "svg", "webp", "gif", "ico")
    video_extensions: tuple = ("mp4", "webm", "mov", "avi", "wmv")
    font_extensions: tuple = ("woff", "woff2", "ttf", "otf", "eot")

    # Concurrency
    max_concurrent_downloads: int = 50

    # User agent for requests
    user_agent: str = "Mozilla/5.0 (compatible; webflow-recover/1.0)"


def get_asset_type_from_extension(extension: str) -> str:
    """Determine asset subdirectory based on extension."""
    ext = extension.lower()

    if ext in ("png", "jpg", "jpeg", "svg", "webp", "gif", "ico"):
        return "images"
    elif ext in ("mp4", "webm", "mov", "avi", "wmv"):
        return "videos"
    elif ext in ("woff", "woff2", "ttf", "otf", "eot"):
        return "fonts"
    elif ext == "css":
        return "css"
    elif ext == "js":
        return "js"
    elif ext == "json":
        return "json"
    else:
        return "assets"