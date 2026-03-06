"""Load validation suites from YAML configuration files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .models import ValidationStep, ValidationSuite


def load_suite(path: Path) -> ValidationSuite:
    """Load a validation suite from a YAML file."""
    if not path.exists():
        raise FileNotFoundError(f"Suite file not found: {path}")

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Suite must be a YAML mapping, got {type(raw).__name__}")

    return _parse_suite(raw)


def _parse_suite(raw: dict[str, Any]) -> ValidationSuite:
    """Parse raw YAML into a ValidationSuite."""
    steps: list[ValidationStep] = []

    for step_data in raw.get("steps", []):
        steps.append(
            ValidationStep(
                id=step_data["id"],
                name=step_data["name"],
                description=step_data.get("description", ""),
                url=step_data.get("url", ""),
                action=step_data.get("action", ""),
                selector=step_data.get("selector", ""),
                expected=step_data.get("expected", ""),
                timeout_ms=step_data.get("timeout_ms", 30000),
                capture_screenshot=step_data.get("capture_screenshot", True),
                capture_console=step_data.get("capture_console", True),
            )
        )

    return ValidationSuite(
        name=raw.get("name", "unnamed"),
        description=raw.get("description", ""),
        base_url=raw.get("base_url", ""),
        steps=steps,
        viewport_width=raw.get("viewport_width", 1280),
        viewport_height=raw.get("viewport_height", 720),
        headless=raw.get("headless", True),
        slow_mo=raw.get("slow_mo", 0),
        evidence_dir=raw.get("evidence_dir", "evidence"),
    )


def generate_suite_template() -> str:
    """Generate a starter validation suite YAML template."""
    return """# Validation Suite
name: my-feature-validation
description: "Functional validation for feature X"
base_url: "http://localhost:3000"
viewport_width: 1280
viewport_height: 720
headless: true
evidence_dir: evidence

steps:
  - id: load-homepage
    name: "Load Homepage"
    description: "Verify the homepage loads correctly"
    url: "/"
    expected: "text:Welcome"
    capture_screenshot: true

  - id: navigate-to-feature
    name: "Navigate to Feature"
    url: "/feature"
    expected: "visible:.feature-container"

  - id: click-primary-action
    name: "Click Primary Action Button"
    action: click
    selector: "button.primary-action"
    expected: "visible:.result-panel"

  - id: verify-result
    name: "Verify Result Displayed"
    expected: "text:Success"
    capture_screenshot: true
"""
