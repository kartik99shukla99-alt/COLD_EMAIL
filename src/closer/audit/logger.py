"""Append-only CSV log for outreach outcomes."""

import csv
import re
from datetime import datetime, timezone
from pathlib import Path


CSV_FIELDS = ("timestamp", "recipient_email", "company", "role", "subject", "status", "error")
VALID_STATUSES = {"generated", "drafted", "sent", "skipped", "failed"}
_SECRET_PATTERNS = (
    (re.compile(r"(?i)\b(api[_ -]?key|password|token|secret)\b\s*[:=]\s*[^\s,;]+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\bbearer\s+[^\s,;]+"), "Bearer [REDACTED]"),
    (re.compile(r"\bgsk_[A-Za-z0-9_-]{16,}\b"), "[REDACTED]"),
)


def sanitize_error(error: str | None) -> str:
    message = " ".join(str(error or "").split())
    for pattern, replacement in _SECRET_PATTERNS:
        message = pattern.sub(replacement, message)
    return message[:500]


def append_outreach_log(
    *,
    recipient_email: str,
    company: str,
    role: str,
    subject: str,
    status: str,
    error: str | None = None,
    log_path: str | Path,
) -> None:
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid outreach status: {status!r}.")
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not path.exists() or path.stat().st_size == 0
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "recipient_email": recipient_email,
        "company": company,
        "role": role,
        "subject": subject,
        "status": status,
        "error": sanitize_error(error),
    }
    with path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS, extrasaction="raise")
        if needs_header:
            writer.writeheader()
        writer.writerow(row)
