"""Human review prompts for outreach messages."""

from closer.config import Settings
from closer.domain import GeneratedEmail, OutreachTarget


VALID_CHOICES = {"draft", "send", "skip", "quit"}


def preview_email(index: int, target: OutreachTarget, email: GeneratedEmail, settings: Settings) -> None:
    mode = (
        "dry run - no email will be delivered"
        if settings.dry_run
        else "live: Gmail API drafts and SMTP sends"
    )
    print(f"\n--- Email {index}: {target.company} - {target.role} ---")
    print(f"Recipient: {email.recipient_email}")
    print(f"Delivery mode: {mode}")
    print(f"Subject: {email.subject}")
    print(f"Body ({email.word_count} words):")
    print(email.body)
    print("--- End preview ---")


def prompt_action(input_fn=None, print_fn=print) -> str:
    input_fn = input if input_fn is None else input_fn
    while True:
        try:
            choice = input_fn("Choose draft, send, skip, or quit: ").strip().lower()
        except EOFError:
            print_fn("Input ended. Exiting safely without delivery.")
            return "quit"
        if choice in VALID_CHOICES:
            return choice
        print_fn("Please enter draft, send, skip, or quit.")


def confirm_send(input_fn=None, print_fn=print) -> bool | None:
    input_fn = input if input_fn is None else input_fn
    try:
        answer = input_fn("Type yes to confirm sending this exact email: ").strip().lower()
    except EOFError:
        print_fn("Input ended. Exiting safely without delivery.")
        return None
    return answer == "yes"
