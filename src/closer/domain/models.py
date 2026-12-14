"""Validated outreach target and generated-email models."""

from dataclasses import dataclass


class TargetValidationError(ValueError):
    """A target is missing required data or contains invalid data."""


class EmailGenerationError(ValueError):
    """A target cannot produce a compliant cold email."""


@dataclass(frozen=True)
class OutreachTarget:
    recipient_email: str
    company: str
    role: str
    candidate_name: str
    candidate_background: str
    recipient_name: str | None = None
    job_url: str | None = None
    personalization_note: str | None = None
    portfolio_url: str | None = None
    linkedin_url: str | None = None
    resume_url: str | None = None

    @property
    def greeting(self) -> str:
        return f"Hi {self.recipient_name}," if self.recipient_name else "Hi Hiring Team,"


@dataclass(frozen=True)
class GeneratedEmail:
    recipient_email: str
    subject: str
    body: str

    @property
    def word_count(self) -> int:
        return len(self.body.split())
