"""Data models for the validation pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


class EvidenceType(str, Enum):
    SCREENSHOT = "screenshot"
    CONSOLE_LOG = "console_log"
    NETWORK_REQUEST = "network_request"
    DOM_SNAPSHOT = "dom_snapshot"
    ACCESSIBILITY = "accessibility"


class Evidence(BaseModel):
    """A piece of validation evidence."""
    type: EvidenceType
    path: str = ""
    content: str = ""
    timestamp: datetime = Field(default_factory=datetime.now)
    description: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class ValidationStep(BaseModel):
    """A single validation step in the pipeline."""
    id: str
    name: str
    description: str = ""
    url: str = ""
    action: str = ""
    selector: str = ""
    expected: str = ""
    timeout_ms: int = 30000
    capture_screenshot: bool = True
    capture_console: bool = True
    status: StepStatus = StepStatus.PENDING
    evidence: list[Evidence] = Field(default_factory=list)
    error_message: str = ""
    duration_ms: float = 0.0
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ValidationSuite(BaseModel):
    """A collection of validation steps for a feature."""
    name: str
    description: str = ""
    base_url: str = ""
    steps: list[ValidationStep] = Field(default_factory=list)
    viewport_width: int = 1280
    viewport_height: int = 720
    headless: bool = True
    slow_mo: int = 0
    evidence_dir: str = "evidence"

    @property
    def total_steps(self) -> int:
        return len(self.steps)

    @property
    def passed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == StepStatus.PASSED)

    @property
    def failed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == StepStatus.FAILED)


class ValidationReport(BaseModel):
    """Complete report from a validation run."""
    suite_name: str
    total_steps: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    steps: list[ValidationStep] = Field(default_factory=list)
    evidence_paths: list[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: datetime | None = None
    duration_seconds: float = 0.0
    success: bool = False
    browser_version: str = ""
    console_errors: list[str] = Field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total_steps if self.total_steps > 0 else 0.0
