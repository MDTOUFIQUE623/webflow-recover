"""Async downloader for Webflow assets."""

import asyncio
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlparse, unquote

import aiofiles
import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from models.asset import Asset, AssetType, RecoveryResult
from config import Config, get_asset_type_from_extension
from utils import ensure_dir


class Downloader:
    """Async downloader with concurrent support and retry logic."""

    def __init__(self, config: Config):
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self.result = RecoveryResult()
        self.downloaded_hashes: Dict[str, str] = {}  # hash -> local_path

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={"User-Agent": self.config.user_agent},
            connector=aiohttp.TCPConnector(limit=self.config.max_concurrent_downloads),
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        reraise=True,
    )
    async def download_asset(self, asset: Asset) -> bool:
        """Download a single asset with retry logic."""
        try:
            async with self.session.get(asset.url) as response:
                if response.status != 200:
                    asset.download_status = "failed"
                    asset.error_message = f"HTTP {response.status}"
                    return False

                content = await response.read()

                # Check for duplicates by hash
                file_hash = hashlib.sha256(content).hexdigest()
                if file_hash in self.downloaded_hashes:
                    asset.local_path = self.downloaded_hashes[file_hash]
                    asset.is_duplicate = True
                    self.result.duplicates += 1
                    return True

                # Determine local path
                asset.local_path = self._get_local_path(asset)
                ensure_dir(asset.local_path.parent)

                # Write file
                async with aiofiles.open(asset.local_path, "wb") as f:
                    await f.write(content)

                self.downloaded_hashes[file_hash] = str(asset.local_path)
                asset.download_status = "downloaded"
                self.result.downloaded += 1
                return True

        except Exception as e:
            asset.download_status = "failed"
            asset.error_message = str(e)
            self.result.failed += 1
            return False

    def _get_local_path(self, asset: Asset) -> Path:
        """Determine the local file path for an asset."""
        asset_type_dir = get_asset_type_from_extension(asset.extension)
        return self.config.output_dir / asset_type_dir / asset.filename

    async def download_all(self, assets: List[Asset]) -> RecoveryResult:
        """Download all assets concurrently."""
        semaphore = asyncio.Semaphore(self.config.max_concurrent_downloads)

        async def download_with_semaphore(asset: Asset):
            async with semaphore:
                await self.download_asset(asset)

        tasks = [download_with_semaphore(asset) for asset in assets]
        await asyncio.gather(*tasks, return_exceptions=True)

        return self.result