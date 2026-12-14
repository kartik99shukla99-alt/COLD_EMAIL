"""Core outreach data types."""

from .models import EmailGenerationError, GeneratedEmail, OutreachTarget, TargetValidationError

__all__ = ["EmailGenerationError", "GeneratedEmail", "OutreachTarget", "TargetValidationError"]
