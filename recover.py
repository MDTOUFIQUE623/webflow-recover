#!/usr/bin/env python3
"""Webflow site recovery tool - recovers a locally editable copy of a published Webflow site."""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from config import Config
from parser import extract_assets_from_html, extract_assets_from_html_content
from css_parser import extract_urls_from_css, rewrite_css_urls
from downloader import Downloader
from html_rewriter import rewrite_html
from manifest import save_manifest, build_url_map
from models.asset import Asset, RecoveryResult

console = Console()


async def recover_from_html(input_path: Path, output_dir: Path, url: str = "") -> RecoveryResult:
    """Recover assets from a local HTML file."""
    config = Config(
        input_html=input_path,
        output_dir=output_dir,
    )

    # Extract assets from HTML
    assets = extract_assets_from_html(input_path, url)

    console.print(f"[blue]Found {len(assets)} asset references in HTML[/blue]")

    # Download assets
    async with Downloader(config) as downloader:
        result = await downloader.download_all(assets)

    # Build URL map for rewriting
    url_map = build_url_map(assets)

    # Read and rewrite HTML
    html_content = input_path.read_text(encoding="utf-8")
    rewritten_html, replacements = rewrite_html(html_content, url_map)

    # Save rewritten HTML
    output_html = output_dir / "index.html"
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(rewritten_html, encoding="utf-8")

    result.rewritten = replacements
    console.print(f"[green]Rewrote {replacements} URLs in HTML[/green]")

    # Parse and rewrite CSS files
    css_dir = output_dir / "css"
    if css_dir.exists():
        for css_file in css_dir.glob("*.css"):
            css_content = css_file.read_text(encoding="utf-8", errors="ignore")
            rewritten_css = rewrite_css_urls(css_content, url_map)
            css_file.write_text(rewritten_css, encoding="utf-8")

    # Save manifest
    save_manifest(result, output_dir)

    return result


async def recover_from_url(url: str, output_dir: Path) -> RecoveryResult:
    """Recover assets from a live URL (fetch HTML first)."""
    import aiohttp

    config = Config(url=url, output_dir=output_dir)

    async with aiohttp.ClientSession(headers={"User-Agent": config.user_agent}) as session:
        async with session.get(url) as response:
            if response.status != 200:
                console.print(f"[red]Failed to fetch {url}: HTTP {response.status}[/red]")
                return RecoveryResult()
            html_content = await response.text()

    # Extract base URL for resolving relative paths
    from urllib.parse import urlparse
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"

    assets = extract_assets_from_html_content(html_content, base_url)

    console.print(f"[blue]Found {len(assets)} asset references[/blue]")

    async with Downloader(config) as downloader:
        result = await downloader.download_all(assets)

    url_map = build_url_map(assets)
    rewritten_html, replacements = rewrite_html(html_content, url_map)

    output_html = output_dir / "index.html"
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(rewritten_html, encoding="utf-8")

    result.rewritten = replacements
    console.print(f"[green]Rewrote {replacements} URLs in HTML[/green]")

    save_manifest(result, output_dir)

    return result


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Recover a locally editable copy of a published Webflow site"
    )
    parser.add_argument(
        "input",
        help="Input HTML file path or URL",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("output"),
        help="Output directory (default: output)",
    )
    parser.add_argument(
        "--concurrent", "-c",
        type=int,
        default=50,
        help="Max concurrent downloads (default: 50)",
    )

    args = parser.parse_args()

    input_path = Path(args.input)

    if input_path.exists() and input_path.suffix == ".html":
        # Recover from local HTML file
        result = asyncio.run(recover_from_html(input_path, args.output))
    elif input_path.exists() and input_path.suffix == ".har":
        console.print("[yellow]HAR support coming soon[/yellow]")
        result = RecoveryResult()
    elif args.input.startswith("http"):
        # Recover from URL
        result = asyncio.run(recover_from_url(args.input, args.output))
    else:
        console.print(f"[red]Unknown input format: {args.input}[/red]")
        sys.exit(1)

    # Print summary
    table = Table(title="Recovery Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green")
    table.add_row("Downloaded", str(result.downloaded))
    table.add_row("Failed", str(result.failed))
    table.add_row("Rewritten", str(result.rewritten))
    table.add_row("Duplicates", str(result.duplicates))
    console.print(table)

    if result.failed > 0:
        console.print("[yellow]Some assets failed to download. Check the log for details.[/yellow]")


if __name__ == "__main__":
    main()