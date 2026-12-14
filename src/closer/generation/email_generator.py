"""Deterministic email generation using only facts supplied by the user."""

from closer.domain import EmailGenerationError, GeneratedEmail, OutreachTarget


MAX_BODY_WORDS = 150


def generate_email(target: OutreachTarget) -> GeneratedEmail:
    for name, value in vars(target).items():
        if value is not None and ("\n" in value or "\r" in value):
            raise EmailGenerationError(f"'{name}' must be a single line.")

    subject = f"Quick note about {target.role} at {target.company}"
    if target.job_url:
        opening = f"I saw the {target.role} opening at {target.company}."
    else:
        opening = f"I'm reaching out about the {target.role} role at {target.company}."
    if target.personalization_note:
        opening += f" {target.personalization_note.strip()}"

    lines = [
        target.greeting,
        "",
        opening,
        "",
        f"I'm {target.candidate_name}. My background and interests include "
        f"{target.candidate_background}.",
        f"The {target.role} role looks relevant to those areas.",
        "",
        "Would you be open to a brief conversation about the role?",
        "",
        "Best,",
        target.candidate_name,
    ]
    for label, url in (
        ("Portfolio", target.portfolio_url),
        ("LinkedIn", target.linkedin_url),
        ("Resume", target.resume_url),
        ("Job posting", target.job_url),
    ):
        if url:
            lines.append(f"{label}: {url}")

    email = GeneratedEmail(target.recipient_email, subject, "\n".join(lines))
    if email.word_count >= MAX_BODY_WORDS:
        raise EmailGenerationError(
            f"Generated body is {email.word_count} words; it must be under {MAX_BODY_WORDS}."
        )
    return email
