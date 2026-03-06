"""Configuration models for the validation pipeline."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class ValidationConfig(BaseModel):
    """Configuration for a validation pipeline run."""

    base_url: str = "http://localhost:3000"
    evidence_dir: Path = Field(default=Path("./evidence"))
    screenshot_on_failure: bool = True
    screenshot_on_success: bool = True
    timeout_ms: int = Field(default=30000, ge=1000)
    viewport_width: int = Field(default=1280, ge=320)
    viewport_height: int = Field(default=720, ge=240)
    headless: bool = True
    slow_mo: int = Field(default=0, ge=0)
    retries: int = Field(default=1, ge=0, le=5)
    parallel: bool = False

    def evidence_path(self, step_name: str, suffix: str = ".png") -> Path:
        """Generate an evidence file path for a step."""
        safe_name = step_name.replace(" ", "-").lower()
        return self.evidence_dir / f"{safe_name}{suffix}"
