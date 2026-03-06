"""Evidence collection and reporting for validation runs."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class Screenshot(BaseModel):
    """A captured screenshot as validation evidence."""

    step_name: str
    file_path: str
    timestamp: datetime = Field(default_factory=datetime.now)
    viewport: str = ""
    description: str = ""
    passed: bool = True

    @property
    def filename(self) -> str:
        return Path(self.file_path).name


class EvidenceReport(BaseModel):
    """Aggregate evidence report from a validation run."""

    pipeline_name: str
    base_url: str
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: datetime | None = None
    screenshots: list[Screenshot] = Field(default_factory=list)
    total_steps: int = 0
    passed_steps: int = 0
    failed_steps: int = 0
    skipped_steps: int = 0

    @property
    def pass_rate(self) -> float:
        if self.total_steps == 0:
            return 0.0
        return self.passed_steps / self.total_steps

    @property
    def all_passed(self) -> bool:
        return self.failed_steps == 0 and self.total_steps > 0

    def add_screenshot(self, screenshot: Screenshot) -> "EvidenceReport":
        """Return new report with screenshot added."""
        return self.model_copy(
            update={"screenshots": [*self.screenshots, screenshot]}
        )

    def to_markdown(self) -> str:
        """Generate a markdown evidence report."""
        lines = [
            f"# Validation Evidence: {self.pipeline_name}",
            "",
            f"**URL:** {self.base_url}",
            f"**Started:** {self.started_at.isoformat()}",
            f"**Completed:** {self.completed_at.isoformat() if self.completed_at else 'in progress'}",
            f"**Result:** {'PASSED' if self.all_passed else 'FAILED'}",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total steps | {self.total_steps} |",
            f"| Passed | {self.passed_steps} |",
            f"| Failed | {self.failed_steps} |",
            f"| Pass rate | {self.pass_rate:.0%} |",
            "",
            "## Screenshots",
            "",
        ]

        for ss in self.screenshots:
            status = "PASS" if ss.passed else "FAIL"
            lines.append(f"### [{status}] {ss.step_name}")
            lines.append("")
            if ss.description:
                lines.append(f"{ss.description}")
                lines.append("")
            lines.append(f"![{ss.step_name}]({ss.file_path})")
            lines.append("")

        return "\n".join(lines)


class EvidenceCollector:
    """Collects and manages validation evidence."""

    def __init__(self, evidence_dir: Path) -> None:
        self.evidence_dir = evidence_dir
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self._screenshots: list[Screenshot] = []

    @property
    def screenshots(self) -> list[Screenshot]:
        return list(self._screenshots)

    def record_screenshot(
        self,
        step_name: str,
        file_path: Path,
        passed: bool = True,
        description: str = "",
        viewport: str = "",
    ) -> Screenshot:
        """Record a screenshot as evidence."""
        screenshot = Screenshot(
            step_name=step_name,
            file_path=str(file_path),
            passed=passed,
            description=description,
            viewport=viewport,
        )
        self._screenshots = [*self._screenshots, screenshot]
        return screenshot

    def build_report(
        self,
        pipeline_name: str,
        base_url: str,
        total_steps: int,
        passed_steps: int,
        failed_steps: int,
    ) -> EvidenceReport:
        """Build a complete evidence report."""
        return EvidenceReport(
            pipeline_name=pipeline_name,
            base_url=base_url,
            completed_at=datetime.now(),
            screenshots=list(self._screenshots),
            total_steps=total_steps,
            passed_steps=passed_steps,
            failed_steps=failed_steps,
        )

    def save_report(self, report: EvidenceReport, filename: str = "evidence-report.md") -> Path:
        """Save the evidence report to disk."""
        report_path = self.evidence_dir / filename
        report_path.write_text(report.to_markdown())

        # Also save JSON version
        json_path = self.evidence_dir / filename.replace(".md", ".json")
        json_path.write_text(
            json.dumps(report.model_dump(mode="json"), indent=2, default=str)
        )

        return report_path
