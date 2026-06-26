"""Asset data models for webflow-recover."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class AssetType(Enum):
    IMAGE = "image"
    CSS = "css"
    JS = "js"
    FONT = "font"
    VIDEO = "video"
    JSON = "json"
    OTHER = "other"
    AUDIO = "audio"

@dataclass
class Asset:
    """Represents a downloadable asset."""
    url: str
    asset_type: AssetType
    original_path: str  # Path where the asset was referenced (img, link, etc.)

    # Computed fields
    local_path: Optional[str] = None
    filename: Optional[str] = None
    download_status: str = "pending"  # pending, downloading, downloaded, failed
    error_message: Optional[str] = None
    is_duplicate: bool = False

    def __post_init__(self):
        if self.filename is None:
            # Extract filename from URL
            from urllib.parse import urlparse, unquote
            parsed = urlparse(self.url)
            self.filename = unquote(parsed.path.split("/")[-1].split("?")[0])

    @property
    def extension(self) -> str:
        """Get file extension without dot."""
        if "." in self.filename:
            return self.filename.rsplit(".", 1)[-1].lower()
        return ""


@dataclass
class RecoveryResult:
    """Result of recovery operation."""
    downloaded: int = 0
    failed: int = 0
    rewritten: int = 0
    duplicates: int = 0
    skipped: int = 0

    @property
    def total(self) -> int:
        return self.downloaded + self.failed

    def to_dict(self) -> dict:
        return {
            "downloaded": self.downloaded,
            "failed": self.failed,
            "rewritten": self.rewritten,
            "duplicates": self.duplicates,
            "skipped": self.skipped,
            "total": self.total,
        }