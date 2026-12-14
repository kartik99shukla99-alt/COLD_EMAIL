"""Read and validate contacts from a JSON input file."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from closer.domain import OutreachTarget, TargetValidationError


REQUIRED_FIELDS = (
    "recipient_email",
    "company",
    "role",
    "candidate_name",
    "candidate_background",
)
OPTIONAL_FIELDS = (
    "recipient_name",
    "job_url",
    "personalization_note",
    "portfolio_url",
    "linkedin_url",
    "resume_url",
)
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class ContactLoadIssue:
    message: str
    recipient_email: str = ""
    company: str = ""
    role: str = ""
    status: str = "failed"


def _valid_email(value: str) -> bool:
    if not _EMAIL_PATTERN.fullmatch(value):
        return False
    local, _, domain = value.partition("@")
    return bool(
        local
        and domain
        and not local.startswith(".")
        and not local.endswith(".")
        and not domain.startswith(".")
        and not domain.endswith(".")
        and ".." not in value
    )


def validate_target(record: Mapping[str, Any]) -> OutreachTarget:
    if not isinstance(record, Mapping):
        raise TargetValidationError("Contact must be a JSON object.")

    cleaned: dict[str, str] = {}
    missing: list[str] = []
    for field_name in REQUIRED_FIELDS:
        value = record.get(field_name)
        if not isinstance(value, str) or not value.strip():
            missing.append(field_name)
        else:
            cleaned[field_name] = value.strip()
    if missing:
        raise TargetValidationError(f"Missing or empty required field(s): {', '.join(missing)}.")
    if not _valid_email(cleaned["recipient_email"]):
        raise TargetValidationError("recipient_email is not a valid email address format.")

    optional: dict[str, str | None] = {}
    for field_name in OPTIONAL_FIELDS:
        value = record.get(field_name)
        if value is not None and not isinstance(value, str):
            raise TargetValidationError(f"Optional field '{field_name}' must be a string.")
        optional[field_name] = value.strip() or None if isinstance(value, str) else None

    return OutreachTarget(**cleaned, **optional)


def load_targets(path: str | Path) -> tuple[list[OutreachTarget], list[ContactLoadIssue]]:
    """Load valid records while collecting individual record errors."""
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8") as json_file:
            payload = json.load(json_file)
    except FileNotFoundError as exc:
        raise ValueError(f"Contacts file not found: {source}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {source} at line {exc.lineno}: {exc.msg}") from exc

    if not isinstance(payload, list):
        raise ValueError(f"Contacts file must contain a JSON array: {source}")

    targets: list[OutreachTarget] = []
    errors: list[ContactLoadIssue] = []
    seen: set[str] = set()
    for index, record in enumerate(payload, start=1):
        try:
            target = validate_target(record)
            normalized_email = target.recipient_email.casefold()
            if normalized_email in seen:
                errors.append(ContactLoadIssue(
                    message=f"Record #{index}: duplicate recipient; skipped.",
                    recipient_email=target.recipient_email,
                    company=target.company,
                    role=target.role,
                    status="skipped",
                ))
                continue
            seen.add(normalized_email)
            targets.append(target)
        except TargetValidationError as exc:
            errors.append(ContactLoadIssue(
                message=f"Record #{index}: {exc}",
                recipient_email=(record.get("recipient_email", "").strip()
                                 if isinstance(record, Mapping)
                                 and isinstance(record.get("recipient_email"), str) else ""),
                company=(record.get("company", "").strip()
                         if isinstance(record, Mapping)
                         and isinstance(record.get("company"), str) else ""),
                role=(record.get("role", "").strip()
                      if isinstance(record, Mapping)
                      and isinstance(record.get("role"), str) else ""),
            ))
    return targets, errors


def load_suppression_list(path: str | Path) -> set[str]:
    """Load suppressed email addresses; a missing file means an empty list.

    An unreadable or malformed list raises ValueError so the caller can fail closed.
    """
    source = Path(path)
    if not source.exists():
        return set()
    try:
        with source.open("r", encoding="utf-8") as json_file:
            payload = json.load(json_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read suppression list {source}; refusing to process contacts.") from exc

    if not isinstance(payload, list):
        raise ValueError(f"Suppression list must be a JSON array: {source}")

    suppressed: set[str] = set()
    for index, raw_email in enumerate(payload, start=1):
        if not isinstance(raw_email, str) or not _valid_email(raw_email.strip()):
            raise ValueError(
                f"Invalid email in suppression list entry #{index}; refusing to process contacts."
            )
        suppressed.add(raw_email.strip().casefold())
    return suppressed
