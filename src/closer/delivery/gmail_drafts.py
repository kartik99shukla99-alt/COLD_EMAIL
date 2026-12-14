"""Create real Gmail drafts through the Gmail API and user OAuth."""

import base64
from email.message import EmailMessage
from closer.config import Settings
from closer.domain import GeneratedEmail
from closer.delivery.smtp_sender import DeliveryError, DeliveryResult


GMAIL_DRAFTS_SCOPE = "https://www.googleapis.com/auth/gmail.drafts.create"


class GmailDraftSender:
    """Create a Gmail Draft after the message has been previewed by the user."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_draft(self, email: GeneratedEmail) -> DeliveryResult:
        if self.settings.dry_run:
            raise DeliveryError("DRY_RUN is enabled; Gmail draft creation is disabled.")
        message = EmailMessage()
        message["To"] = email.recipient_email
        message["Subject"] = email.subject
        message.set_content(email.body)
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")

        try:
            service = self._build_service()
            response = (
                service.users()
                .drafts()
                .create(userId="me", body={"message": {"raw": raw}})
                .execute()
            )
        except DeliveryError:
            raise
        except Exception as exc:
            # Do not expose OAuth/API response bodies, which can contain account data.
            raise DeliveryError(
                "Gmail could not create the draft. Check OAuth setup and Gmail API access."
            ) from exc

        draft_id = response.get("id") if isinstance(response, dict) else None
        if not draft_id:
            raise DeliveryError("Gmail did not confirm draft creation; no draft was logged.")
        return DeliveryResult("drafted", f"Gmail draft created (ID: {draft_id}).")

    def _build_service(self):
        client_file = self.settings.google_oauth_client_file
        token_file = self.settings.google_oauth_token_file
        if not client_file.is_file():
            raise DeliveryError(
                "Gmail OAuth client file is missing. Set GOOGLE_OAUTH_CLIENT_FILE to your Desktop OAuth JSON."
            )

        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise DeliveryError(
                "Gmail Drafts dependencies are missing. Install requirements.txt."
            ) from exc

        credentials = None
        if token_file.is_file():
            try:
                credentials = Credentials.from_authorized_user_file(
                    str(token_file), [GMAIL_DRAFTS_SCOPE]
                )
            except (OSError, ValueError):
                # An unreadable/old token triggers a new interactive consent flow.
                credentials = None

        if credentials and not credentials.has_scopes([GMAIL_DRAFTS_SCOPE]):
            credentials = None
        if credentials and credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
            except Exception:
                credentials = None

        if not credentials or not credentials.valid:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(client_file), [GMAIL_DRAFTS_SCOPE]
                )
                credentials = flow.run_local_server(port=0)
            except Exception as exc:
                raise DeliveryError(
                    "Gmail OAuth was not completed. Check the OAuth client and try again."
                ) from exc

        try:
            token_file.parent.mkdir(parents=True, exist_ok=True)
            token_file.write_text(credentials.to_json(), encoding="utf-8")
            return build("gmail", "v1", credentials=credentials, cache_discovery=False)
        except Exception as exc:
            raise DeliveryError(
                "Gmail OAuth credentials could not be saved or Gmail API could not be initialized."
            ) from exc
