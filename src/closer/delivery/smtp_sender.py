"""Dry-run and Gmail SMTP delivery adapters."""

import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr

from closer.config import Settings
from closer.domain import GeneratedEmail


class DeliveryError(RuntimeError):
    """A delivery attempt failed or returned an uncertain result."""


@dataclass(frozen=True)
class DeliveryResult:
    status: str
    message: str


class DryRunEmailSender:
    def create_draft(self, email: GeneratedEmail) -> DeliveryResult:
        return DeliveryResult("generated", f"Dry run: draft simulated for {email.recipient_email}; no email was delivered.")

    def send_email(self, email: GeneratedEmail) -> DeliveryResult:
        return DeliveryResult("generated", f"Dry run: send simulated for {email.recipient_email}; no email was delivered.")


class SMTPEmailSender:
    """Send one message over SMTP with STARTTLS and an App Password."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send_email(self, email: GeneratedEmail) -> DeliveryResult:
        if self.settings.dry_run:
            raise DeliveryError("DRY_RUN is enabled; SMTP delivery is disabled.")
        if not self.settings.smtp_user or not self.settings.smtp_password:
            raise DeliveryError("SMTP_USER and SMTP_PASSWORD are required for SMTP sending.")
        if self.settings.send_mode != "send":
            raise DeliveryError("SEND_MODE must be 'send' for SMTP delivery.")

        message = EmailMessage()
        message["From"] = formataddr((self.settings.sender_name, self.settings.smtp_user))
        message["To"] = email.recipient_email
        message["Subject"] = email.subject
        message.set_content(email.body)

        send_attempted = False
        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as smtp:
                smtp.ehlo()
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
                smtp.login(self.settings.smtp_user, self.settings.smtp_password)
                send_attempted = True
                refused = smtp.send_message(message)
                if refused:
                    raise DeliveryError("SMTP server refused the recipient.")
        except DeliveryError:
            raise
        except smtplib.SMTPAuthenticationError as exc:
            raise DeliveryError(
                "SMTP authentication failed; check SMTP_USER and the Google App Password."
            ) from exc
        except (TimeoutError, smtplib.SMTPServerDisconnected) as exc:
            # No retry: after a timeout, the server may already have accepted the message.
            raise DeliveryError(
                "SMTP delivery outcome uncertain; check Sent before retrying."
                if send_attempted
                else "SMTP timed out or disconnected before delivery was attempted."
            ) from exc
        except (smtplib.SMTPException, OSError) as exc:
            raise DeliveryError(
                "SMTP delivery outcome uncertain; check Sent before retrying."
                if send_attempted
                else "SMTP connection failed before delivery was attempted; check host, port, TLS, and credentials."
            ) from exc

        return DeliveryResult("sent", f"Email sent to {email.recipient_email}.")
