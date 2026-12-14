# The Closer — Phase-Wise Implementation Plan

This plan turns the requirements in [problem_statement.md](problem_statement.md) and the component boundaries in [architecture.md](architecture.md) into a build sequence. Each phase leaves the application in a usable state and adds one capability at a time.

## Implementation decisions

- Build a command-line Python MVP first.
- Keep the CLI available and provide Streamlit as a local web UI over the same generation, validation, suppression, delivery, and audit modules.
- Keep sample targets in `data/contacts.json` and validate them before generation.
- Keep deterministic generation as the default and offline baseline. Use Groq as the selected provider for the optional LLM-powered generation/refinement path; do not add an OpenAI integration.
- Keep the Groq model ID configurable; currently selected model: `qwen/qwen3.8-27b` (check Groq's supported-model list before use because availability can change).
- Use a dry-run provider first. Use Gmail SMTP with a Google App Password for real sending. SMTP cannot create Gmail Drafts; that requires a separate Gmail API OAuth extension.
- Keep `DRY_RUN=true` by default and limit the run to five targets.
- Preview each message and require an explicit per-message choice before any external action.
- Keep the message body out of the CSV log; log the required metadata and outcome.

## Phase overview

| Phase | Outcome |
|---|---|
| 0. Project setup | Runnable Python project skeleton and safe configuration defaults |
| 1. Sample targets | Three clearly defined sample contacts and required-field validation |
| 2. Email generation | Personalized subject and body under 150 words |
| 3. Preview and interaction | Review, draft, send, skip, and quit decisions in the CLI |
| 4. Dry run and logging | No-delivery execution mode and append-only CSV result log |
| 5. Guardrails | Opt-out suppression and validation of file-based target data |
| 6. Gmail SMTP sending | Guarded direct sending with App Password, TLS, and send confirmation |
| 7. Optional Gmail drafts | Gmail API OAuth integration for actual Gmail Drafts |
| 8. Submission readiness | Evidence and concise documentation for the final handoff |
| 9. Streamlit UI | Local browser interface for reviewing contacts and taking guarded actions |

## Phase 0 — Project setup

**Goal:** Create a clean, safe project skeleton that runs locally.

**Files:** root `main.py`, `src/closer/config/settings.py`, `.env.example`, `.gitignore`, `requirements.txt`, `README.md`.

**Tasks:**

1. Create the Python entry point and configuration module.
2. Set defaults: `DRY_RUN=true`, `SEND_MODE=send`, and `MAX_OUTREACH_PER_RUN=5`.
3. Add `.env` and any credential/token files to `.gitignore` before adding credentials.
4. Keep `.env.example` limited to placeholder values and safe defaults.
5. Document the Python version and the command used to launch the app.

**Done when:** A user can run the entry point with no credentials and see a clear startup message; no secret is stored in source control.

## Phase 1 — Sample targets and validation

**Goal:** Represent outreach records consistently and reject unusable input.

**Files:** `src/closer/domain/models.py`, `src/closer/input/contacts.py`, `data/contacts.json`.

**Tasks:**

1. Add three sample targets using fictional/example addresses.
2. Require `recipient_email`, `company`, `role`, `candidate_name`, and `candidate_background`.
3. Validate required values are present and non-empty; apply a basic email format check.
4. Treat recipient name, job URL, personalization note, portfolio URL, LinkedIn URL, and resume URL as optional.
5. Use a neutral greeting when no recipient name is supplied.

**Done when:** Valid sample targets load, and a target missing a required field produces a clear validation error without stopping unrelated records.

## Phase 2 — Deterministic email generation

**Goal:** Generate a complete, reviewable cold email without sending it.

**Files:** `src/closer/generation/email_generator.py`.

**Tasks:**

1. Implement a function that accepts one validated target and returns recipient, subject, and body.
2. Include the company and role in the subject or body.
3. Use a supplied personalization note when available; otherwise use only the supplied company and role details.
4. Include sender introduction, a fit statement grounded in candidate background, one clear ask, and a concise sign-off.
5. Add available links to the sign-off and omit missing links cleanly.
6. Check the word count and reject or report a body at or above 150 words.
7. Do not invent projects, achievements, referrals, company news, or relationships.

**Done when:** Each sample produces a subject and body under 150 words and the generator has no provider or network dependency.

### Optional Phase 2 extension — Groq-powered generation

Add this after deterministic generation works. The deterministic template remains the default, requires no network access, and is available when Groq is not selected. Groq is the project's chosen LLM provider; do not add OpenAI as an alternate backend. This is an optional extension to Phase 2, not a requirement for completing the core MVP.

**Files:** `groq_email_generator.py` (or a clearly separated backend in `email_generator.py`), `config.py`, `.env.example`, `.gitignore`, `requirements.txt`, `README.md`.

**Tasks:**

1. Add the official Groq Python SDK as a dependency and call Groq chat completions from a separate provider function.
2. Read `GROQ_API_KEY` from the environment or ignored local `.env`; never hardcode or log it.
3. Read `LLM_MODEL` from configuration. Choose a currently available text model during implementation; do not treat a model ID in documentation as permanent.
4. Add `LLM_PROVIDER=template|groq`, defaulting to `template`. Do not silently call Groq when the deterministic backend was selected.
5. Send only the target fields needed to draft this email. Tell the model to use supplied facts only, keep the email under 150 words, and produce one clear ask.
6. Validate the returned content before exposing it to the next step: required subject/body, no empty or malformed output, word limit, target recipient, and no unresolved template tokens. Generation must never send or create a draft.
7. Keep the human preview/confirmation flow unchanged. If Groq is unavailable, report the failure clearly; do not silently claim an LLM result or switch providers. A user may explicitly choose the deterministic backend.
8. Document API-key setup, model configuration, data sent to Groq, and template-mode fallback in the README.

**Done when:** With `LLM_PROVIDER=groq` and valid credentials, a message is generated and validated before preview; without a key or network, template mode still works and no email is delivered.

## Phase 3 — CLI preview and human decision

**Goal:** Make review a required part of the run.

**Files:** `src/closer/preview/cli.py`, `src/closer/main.py`.

**Tasks:**

1. Display the target, recipient, subject, body, and active delivery mode.
2. Prompt for `draft`, `send`, `skip`, or `quit` for each message.
3. Require a second explicit confirmation for `send`.
4. On `skip`, do not call the provider and record the skipped outcome.
5. On `quit`, stop before processing another record.
6. Handle unexpected input with a short explanation and prompt again.

**Done when:** Every target is previewed before action, and the send path cannot proceed without explicit confirmation.

## Phase 4 — Dry-run provider and CSV logging

**Goal:** Demonstrate the complete workflow without delivering email and retain an audit trail.

**Files:** `src/closer/delivery/`, `src/closer/audit/`, `src/closer/main.py`, `logs/outreach_log.csv`.

**Tasks:**

1. Define a small delivery interface for draft and send operations.
2. Implement a dry-run provider that clearly reports no email was delivered.
3. Add a CSV logger using Python’s `csv` module and UTF-8 encoding.
4. Include a header on first creation and append later entries without overwriting prior rows.
5. Log timestamp, recipient, company, role, subject, status, and short error text when present.
6. Use only the defined statuses: `generated`, `drafted`, `sent`, `skipped`, `failed`.
7. Never mark a dry run as `sent`; do not store credentials or full message bodies in the CSV.
8. Catch provider errors, log `failed`, and proceed to the next target when safe.

**Done when:** The JSON sample run works in dry-run mode with no credentials, prints that no message was delivered, and creates/appends `logs/outreach_log.csv` with accurate outcomes.

## Phase 5 — Guardrails and JSON input

**Goal:** Add the basic protections and file-based input needed for a repeatable demo.

**Files:** `src/closer/input/`, `data/contacts.json`, `data/suppression_list.json`, `src/closer/config/`, `src/closer/main.py`.

**Tasks:**

1. Keep JSON loading and basic validation; these were introduced early to match the modular project structure.
2. Enforce `MAX_OUTREACH_PER_RUN` before processing; default to five.
3. Detect duplicate recipient addresses within the loaded batch and skip duplicates.
4. Check a local suppression list before generation or delivery; log suppressed records as skipped.
5. Reject records lacking meaningful personalization inputs instead of sending a generic template.
6. Keep data-loading and validation errors clear and actionable.

**Done when:** JSON input works, a run cannot exceed its configured cap, duplicates are skipped, suppressed recipients are logged as skipped before delivery, and a malformed suppression list prevents the run from processing contacts.

## Phase 6 — Gmail SMTP sending

**Goal:** Send a user-reviewed email through Gmail SMTP using a Google App Password.

**Files:** `src/closer/delivery/smtp_sender.py`, `src/closer/config/settings.py`, `.env.example`, `.gitignore`, `README.md`.

**Tasks:**

1. Read `SMTP_USER` and `SMTP_PASSWORD` from `.env`; use the sender's Gmail address and Google App Password, never the normal account password.
2. Use `smtp.gmail.com` with STARTTLS on port 587 and validate certificates.
3. Require `DRY_RUN=false`, `SEND_MODE=send`, a preview, and a second explicit `yes` confirmation before sending.
4. Keep the target cap and suppression check active in send mode.
5. Never retry uncertain sends; report a sanitized failure and log `failed` unless SMTP confirms success.
6. Verify with a message sent to the account owner's own address only when explicitly requested; confirm it appears in Sent.

**Done when:** A user-confirmed own-address email is verified in Sent, the log records `sent`, and fresh configurations remain in dry-run mode.

## Phase 7 — Optional Gmail Drafts API

**Goal:** Add creation of actual Gmail Drafts if draft-folder proof is needed; SMTP draft simulation is not a real Gmail Draft.

**Files:** `src/closer/delivery/gmail_drafts.py`, `src/closer/config/settings.py`, `src/closer/main.py`, `.env.example`, `.gitignore`, `requirements.txt`, `README.md`.

**Tasks:**

1. Use Gmail API OAuth with the `gmail.drafts.create` scope, which permits draft creation without granting send access.
2. Keep the SMTP App Password flow for sends; do not treat SMTP as draft creation.
3. Preserve preview and explicit `draft` choice before draft creation; keep `DRY_RUN=true` as the default and require `DRY_RUN=false` for an actual Gmail draft.
4. Log `drafted` only after the Gmail API confirms draft creation.
5. Use a Google OAuth Desktop client file and store the OAuth token locally; protect both files from source control.
6. Document Google Cloud setup, required dependencies, OAuth consent, and the `SEND_MODE=draft` configuration.

**Done when:** The adapter creates a Gmail Draft after preview and user choice, and only logs `drafted` after the API returns a draft ID. A real Gmail appearance check requires the user's OAuth client and consent.

## Phase 8 — Submission readiness

**Goal:** Package the working project and evidence against the brief’s acceptance criteria.

**Files:** `README.md`, docs, `logs/outreach_log.csv` (generated run artifact).

**Tasks:**

1. Document setup, configuration, selected provider, draft/send behavior, and how to run the app.
2. Confirm the run can process at least five personalized targets when configured for five.
3. Gather screenshots of five drafts or sent emails, following the selected provider mode.
4. Include the generated outreach log and a short explanation of the workflow.
5. Review screenshots and logs for unintended personal information before sharing them publicly.

**Done when:** The repository or archive includes runnable code, clear setup instructions, the log, the provider note, and the required proof screenshots.

## Phase 9 — Streamlit UI

**Goal:** Add a local browser interface without bypassing the existing review, guardrail, delivery, or logging behavior.

**Files:** `streamlit_app.py`, `code.html` (visual reference), `requirements.txt`, `README.md`, `docs/architecture.md`, `docs/eval.md`, `docs/edge-case.md`.

**Tasks:**

1. Reuse the existing settings, contact loader, suppression list, deterministic generator, delivery adapters, and CSV logger.
2. Show run mode, target count, suppression count, cap, a contact selector, and the full message preview.
3. Require a separate confirmation control before live SMTP send; require an explicit draft action after preview.
4. Keep dry-run clearly labeled and ensure it records `generated`, never `drafted` or `sent`.
5. Enforce suppression and the configured contact cap; avoid recipients with prior logged `sent`/`drafted` outcomes or uncertain SMTP outcomes, offer skip, and show recent activity from the existing CSV log.
6. Document `streamlit run streamlit_app.py` and keep the CLI entry point available.

**Done when:** The app can review five sample targets in dry-run mode, logs correct outcomes, and routes live actions only through the existing guarded SMTP/Gmail API adapters.

## Requirement-to-phase traceability

| Requirement from the brief | Phase |
|---|---|
| Load 3–5 targets and validate required fields | 1, 5 |
| Personalized email, under 150 words | 2 |
| Optional LLM-assisted drafting using the selected provider | Optional Phase 2 extension (Groq) |
| Preview and human confirmation | 3 |
| Draft or send through one provider | 6, 7 |
| Dry-run by default | 0, 4 |
| Log generated/drafted/sent/skipped/failed outcomes | 4 |
| Low-volume operation and opt-out handling | 5, 7 |
| Five-email proof and submission artifacts | 8 |
| Browser-based review interface | 9 |

## Suggested live-demo milestones

For a short classroom build, complete Phases 1–5 in dry-run mode first. Phase 6 adds SMTP sending using an App Password and a one-message own-address verification. Phase 7 is optional and adds actual Gmail Drafts through OAuth; SMTP alone cannot save a draft in Gmail.

For the optional LLM extension, use Groq as the sole LLM provider. Keep provider/model selection configurable because available model IDs can change; consult the [Groq quickstart](https://console.groq.com/docs/quickstart) and [current model list](https://console.groq.com/docs/models) when implementing it.
