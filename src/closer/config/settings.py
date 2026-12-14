"""Environment and .env configuration with safe defaults."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be true or false.")


def _read_positive_int(name: str, default: int, *, maximum: int | None = None) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        result = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc
    if result < 1 or (maximum is not None and result > maximum):
        bound = f"between 1 and {maximum}" if maximum else "positive"
        raise ValueError(f"{name} must be a {bound} integer.")
    return result


def _path_from_env(name: str, default: str) -> Path:
    path = Path(os.getenv(name, default).strip() or default)
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Settings:
    dry_run: bool = True
    send_mode: str = "send"
    max_outreach_per_run: int = 5
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = field(default="", repr=False)
    sender_name: str = ""
    input_path: Path = PROJECT_ROOT / "data" / "contacts.json"
    log_path: Path = PROJECT_ROOT / "logs" / "outreach_log.csv"
    suppression_path: Path = PROJECT_ROOT / "data" / "suppression_list.json"
    google_oauth_client_file: Path = PROJECT_ROOT / "credentials.json"
    google_oauth_token_file: Path = PROJECT_ROOT / "token.json"


def load_settings() -> Settings:
    """Load settings; credentials are required only for the selected live action."""
    load_dotenv(PROJECT_ROOT / ".env")

    mode = os.getenv("SEND_MODE", "send").strip().lower()
    if mode not in {"draft", "send"}:
        raise ValueError("SEND_MODE must be 'draft' or 'send'.")

    dry_run = _read_bool("DRY_RUN", True)
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip().replace(" ", "")
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip().lower()
    if smtp_host != "smtp.gmail.com":
        raise ValueError("SMTP_HOST must be smtp.gmail.com for Gmail delivery.")
    smtp_port = _read_positive_int("SMTP_PORT", 587, maximum=65535)
    if smtp_port != 587:
        raise ValueError("SMTP_PORT must be 587 because the Gmail sender uses STARTTLS.")
    if not dry_run and mode == "send":
        if (
            not smtp_user
            or "@" not in smtp_user
            or not smtp_password
            or smtp_user.lower().startswith("your_")
            or smtp_password.lower().startswith("your_")
        ):
            raise ValueError(
                "SMTP_USER and SMTP_PASSWORD are required when DRY_RUN=false and SEND_MODE=send."
            )

    return Settings(
        dry_run=dry_run,
        send_mode=mode,
        max_outreach_per_run=_read_positive_int("MAX_OUTREACH_PER_RUN", 5),
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_user=smtp_user,
        smtp_password=smtp_password,
        sender_name=os.getenv("SENDER_NAME", "").strip(),
        input_path=_path_from_env("INPUT_PATH", "data/contacts.json"),
        log_path=_path_from_env("LOG_PATH", "logs/outreach_log.csv"),
        suppression_path=_path_from_env("SUPPRESSION_PATH", "data/suppression_list.json"),
        google_oauth_client_file=_path_from_env(
            "GOOGLE_OAUTH_CLIENT_FILE", "credentials.json"
        ),
        google_oauth_token_file=_path_from_env(
            "GOOGLE_OAUTH_TOKEN_FILE", "token.json"
        ),
    )
