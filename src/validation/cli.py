"""CLI entry point for the validation pipeline."""

from __future__ import annotations

import asyncio
from pathlib import Path

import click
from rich.console import Console

from .config import ValidationConfig
from .pipeline import ValidationPipeline, ValidationStep

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli() -> None:
    """Playwright-driven functional validation pipeline."""


@cli.command()
@click.argument("url")
@click.option("--evidence-dir", "-e", type=click.Path(path_type=Path), default=Path("./evidence"))
@click.option("--headless/--headed", default=True, help="Run browser in headless mode")
@click.option("--timeout", type=int, default=30000, help="Navigation timeout in ms")
@click.option("--viewport", type=str, default="1280x720", help="Viewport WxH")
def smoke(url: str, evidence_dir: Path, headless: bool, timeout: int, viewport: str) -> None:
    """Run a smoke test: navigate to URL and capture a screenshot.

    URL is the full URL to validate (e.g., http://localhost:3000).
    """
    width, height = (int(x) for x in viewport.split("x"))
    config = ValidationConfig(
        base_url=url.rstrip("/"),
        evidence_dir=evidence_dir,
        headless=headless,
        timeout_ms=timeout,
        viewport_width=width,
        viewport_height=height,
    )

    pipeline = ValidationPipeline("smoke-test", config)
    pipeline = pipeline.add_step(ValidationStep(
        name="homepage-loads",
        path="/",
        description="Verify the homepage loads and renders",
    ))

    report = asyncio.run(pipeline.run())

    if not report.all_passed:
        raise SystemExit(1)


@cli.command()
@click.argument("evidence_dir", type=click.Path(exists=True, path_type=Path))
def report(evidence_dir: Path) -> None:
    """Display an evidence report from a previous run."""
    import json

    json_path = evidence_dir / "evidence-report.json"
    if not json_path.exists():
        console.print(f"[red]No report found at {json_path}[/red]")
        raise SystemExit(1)

    data = json.loads(json_path.read_text())
    console.print(f"\n[bold]Pipeline:[/bold] {data.get('pipeline_name', 'unknown')}")
    console.print(f"[bold]URL:[/bold] {data.get('base_url', '')}")
    console.print(f"[bold]Result:[/bold] {'PASSED' if data.get('failed_steps', 1) == 0 else 'FAILED'}")
    console.print(f"[bold]Steps:[/bold] {data.get('passed_steps', 0)}/{data.get('total_steps', 0)} passed")
    console.print(f"[bold]Screenshots:[/bold] {len(data.get('screenshots', []))}")


if __name__ == "__main__":
    cli()
