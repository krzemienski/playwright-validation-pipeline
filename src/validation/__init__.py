"""Playwright-driven functional validation pipeline with screenshot evidence capture."""

__version__ = "0.1.0"

from .pipeline import ValidationPipeline, ValidationStep, StepResult
from .evidence import EvidenceCollector, Screenshot, EvidenceReport
from .config import ValidationConfig

__all__ = [
    "ValidationPipeline",
    "ValidationStep",
    "StepResult",
    "EvidenceCollector",
    "Screenshot",
    "EvidenceReport",
    "ValidationConfig",
]
