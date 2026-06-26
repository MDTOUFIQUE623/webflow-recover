"""Manifest handling for webflow-recover."""

import orjson
from pathlib import Path

from models.asset import RecoveryResult


def save_manifest(result: RecoveryResult, output_dir: Path) -> None:
    """Save recovery manifest to output directory."""
    manifest_path = output_dir / "manifest.json"
    data = result.to_dict()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_bytes(orjson.dumps(data, option=orjson.OPT_INDENT_2))


def load_manifest(output_dir: Path) -> RecoveryResult:
    """Load recovery manifest from output directory."""
    manifest_path = output_dir / "manifest.json"
    if manifest_path.exists():
        data = orjson.loads(manifest_path.read_bytes())
        return RecoveryResult(**data)
    return RecoveryResult()


def build_url_map(assets: list) -> dict:
    """Build URL to local path mapping for rewriting."""
    url_map = {}
    for asset in assets:
        if asset.local_path and asset.download_status == "downloaded":
            # Create relative path for HTML references
            relative_path = asset.local_path.relative_to(asset.local_path.parent.parent)
            url_map[asset.url] = str(relative_path)
    return url_map