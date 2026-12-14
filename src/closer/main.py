"""Application orchestration."""

import csv

from closer.audit import append_outreach_log
from closer.audit.logger import CSV_FIELDS
from closer.config import Settings, load_settings
from closer.delivery import DryRunEmailSender, GmailDraftSender, SMTPEmailSender
from closer.delivery.smtp_sender import DeliveryError
from closer.domain import EmailGenerationError
from closer.generation import generate_email
from closer.input import load_suppression_list, load_targets
from closer.preview import confirm_send, preview_email, prompt_action


def _prior_outcomes(settings: Settings) -> tuple[dict[str, str], set[str]]:
    """Load prior successful/uncertain outcomes and fail closed on a bad log."""
    path = settings.log_path
    if not path.exists():
        return {}, set()
    try:
        with path.open("r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if set(CSV_FIELDS) - set(reader.fieldnames or ()):
                raise ValueError("outreach log is missing required columns")
            successful: dict[str, str] = {}
            uncertain: set[str] = set()
            for row in reader:
                email = str(row.get("recipient_email") or "").casefold()
                status = str(row.get("status") or "")
                if not email:
                    continue
                if status in {"sent", "drafted"}:
                    successful[email] = status
                elif status == "failed":
                    error = str(row.get("error") or "").casefold()
                    if any(marker in error for marker in (
                        "timed out or disconnected", "outcome uncertain", "not confirmed", "check sent"
                    )):
                        uncertain.add(email)
            return successful, uncertain
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ValueError("The outreach log cannot be read; delivery is disabled until it is repaired.") from exc


def _log(settings: Settings, target, *, status: str, subject: str = "", error: str | None = None) -> None:
    try:
        append_outreach_log(
            recipient_email=target.recipient_email,
            company=target.company,
            role=target.role,
            subject=subject,
            status=status,
            error=error,
            log_path=settings.log_path,
        )
    except (OSError, ValueError) as exc:
        print(f"Logging failed for {target.recipient_email}: {exc}")


def _log_contact_issue(settings: Settings, issue) -> None:
    try:
        append_outreach_log(
            recipient_email=issue.recipient_email,
            company=issue.company,
            role=issue.role,
            subject="",
            status=issue.status,
            error=issue.message,
            log_path=settings.log_path,
        )
    except (OSError, ValueError) as exc:
        print(f"Could not log contact issue: {exc}")


def main() -> None:
    settings = load_settings()
    # Read suppression data before processing targets; unreadable data fails closed.
    suppressed_emails = load_suppression_list(settings.suppression_path)
    targets, load_errors = load_targets(settings.input_path)
    successful_history, uncertain_history = _prior_outcomes(settings)
    dry_run_sender = DryRunEmailSender()
    smtp_sender = SMTPEmailSender(settings)

    print("The Closer - Cold Email Writer + Send Bot")
    mode_label = "dry run" if settings.dry_run else "Gmail API drafts / SMTP sends"
    print(f"Mode: {mode_label}")
    print(f"Maximum contacts per run: {settings.max_outreach_per_run}")
    if len(targets) > settings.max_outreach_per_run:
        print(f"Only the first {settings.max_outreach_per_run} valid contacts will be processed.")
        targets = targets[: settings.max_outreach_per_run]
    print(f"Loaded {len(targets)} valid contact(s).")

    for index, target in enumerate(targets, start=1):
        recipient = target.recipient_email.casefold()
        if recipient in successful_history:
            print(f"Skipping {target.recipient_email}: a {successful_history[recipient]} outcome is already logged.")
            continue
        if recipient in uncertain_history:
            print(f"Skipping {target.recipient_email}: delivery outcome is uncertain; check Gmail Sent before retrying.")
            continue
        if recipient in suppressed_emails:
            reason = "Recipient is on the local suppression list."
            print(f"Skipping {target.recipient_email}: {reason}")
            _log(settings, target, status="skipped", error=reason)
            continue

        try:
            email = generate_email(target)
        except EmailGenerationError as exc:
            print(f"Could not generate an email for {target.company}: {exc}")
            _log(settings, target, status="failed", error=str(exc))
            continue

        preview_email(index, target, email, settings)
        choice = prompt_action()
        if choice == "quit":
            print("Stopped. No action was taken for this email.")
            _log(settings, target, status="generated", subject=email.subject)
            break
        if choice == "skip":
            print("Outcome: skipped. No email was delivered.")
            _log(settings, target, status="skipped", subject=email.subject)
            continue
        if choice == "send":
            confirmed = confirm_send()
            if confirmed is None:
                _log(settings, target, status="generated", subject=email.subject)
                break
            if not confirmed:
                print("Send cancelled. No email was delivered.")
                _log(settings, target, status="skipped", subject=email.subject)
                continue

        if settings.dry_run:
            result = (
                dry_run_sender.create_draft(email)
                if choice == "draft"
                else dry_run_sender.send_email(email)
            )
        elif choice == "draft":
            try:
                result = GmailDraftSender(settings).create_draft(email)
            except DeliveryError as exc:
                result = None
                error = str(exc)
            except Exception:
                result = None
                error = "Unexpected Gmail API error; draft creation was not confirmed."
        elif settings.send_mode != "send":
            result = None
            error = "Set SEND_MODE=send to enable SMTP delivery."
        else:
            try:
                result = smtp_sender.send_email(email)
            except DeliveryError as exc:
                result = None
                error = str(exc)
            except Exception:
                result = None
                error = "Unexpected SMTP error; check Sent before retrying."

        if result is None:
            print(f"Action failed: {error}")
            _log(settings, target, status="failed", subject=email.subject, error=error)
        else:
            print(result.message)
            _log(settings, target, status=result.status, subject=email.subject)

    for issue in load_errors:
        print(f"Invalid/duplicate contact: {issue.message}")
        _log_contact_issue(settings, issue)
    print(f"Outreach log: {settings.log_path}")
