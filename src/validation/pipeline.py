"""Core validation pipeline: define steps, run against live pages, collect evidence."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Awaitable

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from .config import ValidationConfig
from .evidence import EvidenceCollector, EvidenceReport

console = Console()


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class StepResult:
    """Result of executing a single validation step."""

    step_name: str
    status: StepStatus
    duration_ms: float = 0.0
    error: str = ""
    screenshot_path: str = ""
    evidence_description: str = ""


@dataclass(frozen=True)
class ValidationStep:
    """A single step in a validation pipeline.

    Each step defines a name, a URL path to navigate to, an async action
    to perform on the page, and an async assertion to verify the result.
    """

    name: str
    path: str = "/"
    action: Callable[..., Awaitable[None]] | None = None
    assertion: Callable[..., Awaitable[bool]] | None = None
    screenshot: bool = True
    description: str = ""
    depends_on: list[str] = field(default_factory=list)


class ValidationPipeline:
    """Orchestrates validation steps against a live application.

    Uses Playwright (via async API) to navigate pages, perform actions,
    take screenshots, and verify assertions. Produces an EvidenceReport
    with all screenshots and pass/fail results.
    """

    def __init__(self, name: str, config: ValidationConfig) -> None:
        self.name = name
        self.config = config
        self._steps: list[ValidationStep] = []
        self._results: list[StepResult] = []
        self._collector = EvidenceCollector(config.evidence_dir)

    @property
    def steps(self) -> list[ValidationStep]:
        return list(self._steps)

    @property
    def results(self) -> list[StepResult]:
        return list(self._results)

    def add_step(self, step: ValidationStep) -> "ValidationPipeline":
        """Add a validation step to the pipeline."""
        return self._with_steps([*self._steps, step])

    def add_steps(self, steps: list[ValidationStep]) -> "ValidationPipeline":
        """Add multiple validation steps."""
        return self._with_steps([*self._steps, *steps])

    def _with_steps(self, steps: list[ValidationStep]) -> "ValidationPipeline":
        """Return a new pipeline with updated steps."""
        new_pipeline = ValidationPipeline(self.name, self.config)
        new_pipeline._steps = steps
        new_pipeline._results = list(self._results)
        new_pipeline._collector = self._collector
        return new_pipeline

    async def run(self) -> EvidenceReport:
        """Execute all validation steps and return an evidence report.

        Requires playwright to be installed: pip install playwright && playwright install
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            console.print("[red]playwright not installed. Run: pip install playwright && playwright install[/red]")
            raise

        console.print(f"\n[bold cyan]Validation Pipeline: {self.name}[/bold cyan]")
        console.print(f"  Base URL: {self.config.base_url}")
        console.print(f"  Steps: {len(self._steps)}\n")

        passed = 0
        failed = 0
        results: list[StepResult] = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self.config.headless,
                slow_mo=self.config.slow_mo,
            )
            context = await browser.new_context(
                viewport={
                    "width": self.config.viewport_width,
                    "height": self.config.viewport_height,
                },
            )
            page = await context.new_page()

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("Validating", total=len(self._steps))

                for step in self._steps:
                    progress.update(task, description=step.name)
                    start = time.time()

                    try:
                        url = f"{self.config.base_url}{step.path}"
                        await page.goto(url, timeout=self.config.timeout_ms)

                        if step.action is not None:
                            await step.action(page)

                        assertion_passed = True
                        if step.assertion is not None:
                            assertion_passed = await step.assertion(page)

                        duration = (time.time() - start) * 1000

                        screenshot_path = ""
                        if step.screenshot:
                            ss_path = self.config.evidence_path(step.name)
                            await page.screenshot(path=str(ss_path))
                            screenshot_path = str(ss_path)
                            self._collector.record_screenshot(
                                step_name=step.name,
                                file_path=ss_path,
                                passed=assertion_passed,
                                description=step.description,
                                viewport=f"{self.config.viewport_width}x{self.config.viewport_height}",
                            )

                        if assertion_passed:
                            status = StepStatus.PASSED
                            passed += 1
                            console.print(f"  [green]PASS[/green] {step.name} ({duration:.0f}ms)")
                        else:
                            status = StepStatus.FAILED
                            failed += 1
                            console.print(f"  [red]FAIL[/red] {step.name} ({duration:.0f}ms)")

                        results.append(StepResult(
                            step_name=step.name,
                            status=status,
                            duration_ms=duration,
                            screenshot_path=screenshot_path,
                            evidence_description=step.description,
                        ))

                    except Exception as e:
                        duration = (time.time() - start) * 1000
                        failed += 1

                        screenshot_path = ""
                        if self.config.screenshot_on_failure:
                            ss_path = self.config.evidence_path(f"{step.name}-failure")
                            try:
                                await page.screenshot(path=str(ss_path))
                                screenshot_path = str(ss_path)
                                self._collector.record_screenshot(
                                    step_name=step.name,
                                    file_path=ss_path,
                                    passed=False,
                                    description=f"FAILURE: {str(e)[:200]}",
                                )
                            except Exception:
                                pass

                        console.print(f"  [red]ERROR[/red] {step.name}: {e}")
                        results.append(StepResult(
                            step_name=step.name,
                            status=StepStatus.FAILED,
                            duration_ms=duration,
                            error=str(e)[:500],
                            screenshot_path=screenshot_path,
                        ))

                    progress.advance(task)

            await browser.close()

        self._results = results

        report = self._collector.build_report(
            pipeline_name=self.name,
            base_url=self.config.base_url,
            total_steps=len(self._steps),
            passed_steps=passed,
            failed_steps=failed,
        )

        self._collector.save_report(report)
        _print_summary(report)
        return report

    def run_sync(self) -> EvidenceReport:
        """Synchronous wrapper for run()."""
        return asyncio.run(self.run())


def _print_summary(report: EvidenceReport) -> None:
    """Print validation summary."""
    from rich.table import Table

    table = Table(title="Validation Summary")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")
    table.add_row("Pipeline", report.pipeline_name)
    table.add_row("URL", report.base_url)
    table.add_row("Total steps", str(report.total_steps))
    table.add_row("Passed", str(report.passed_steps))
    table.add_row("Failed", str(report.failed_steps))
    table.add_row("Pass rate", f"{report.pass_rate:.0%}")
    table.add_row("Screenshots", str(len(report.screenshots)))
    status = "[green]ALL PASSED[/green]" if report.all_passed else "[red]FAILURES[/red]"
    table.add_row("Status", status)
    console.print(table)
