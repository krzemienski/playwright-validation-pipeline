"""Example: Validate a Next.js app with multi-step pipeline."""

import asyncio
from pathlib import Path

from validation.config import ValidationConfig
from validation.pipeline import ValidationPipeline, ValidationStep


async def check_title(page):
    """Assert that the page has a non-empty title."""
    title = await page.title()
    return len(title) > 0


async def click_nav_link(page):
    """Click the first navigation link."""
    await page.click("nav a:first-child")
    await page.wait_for_load_state("networkidle")


config = ValidationConfig(
    base_url="http://localhost:3000",
    evidence_dir=Path("./evidence"),
    headless=True,
)

pipeline = ValidationPipeline("nextjs-validation", config)
pipeline = pipeline.add_steps([
    ValidationStep(
        name="homepage-renders",
        path="/",
        assertion=check_title,
        description="Homepage loads with valid title",
    ),
    ValidationStep(
        name="navigation-works",
        path="/",
        action=click_nav_link,
        description="Navigation links are clickable and lead to valid pages",
    ),
    ValidationStep(
        name="about-page-loads",
        path="/about",
        description="About page renders without errors",
    ),
])

if __name__ == "__main__":
    report = asyncio.run(pipeline.run())
    print(f"\nResult: {'PASSED' if report.all_passed else 'FAILED'}")
    print(f"Evidence saved to: {config.evidence_dir}")
