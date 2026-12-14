# The Closer — System Architecture

## 1. Purpose

The Closer generates personalized cold outreach emails for job opportunities, shows each message to the user, and then either saves it as a draft or sends it. Each target’s outcome is written to a local log so the user can review what happened.

The application has a command-line workflow and a local Streamlit browser interface over shared modules under `src/closer`. Contacts load from JSON, email generation uses a deterministic template by default, and outcomes append to a CSV log. Gmail SMTP is used for explicitly confirmed real sends; the Gmail API creates actual drafts through a separate OAuth adapter. Dry-run mode is the default.

## 2. Design principles

- **Human review before delivery:** both interfaces preview each message first; no email is sent without explicit confirmation.
- **Safe by default:** dry-run mode is the default; SMTP sends require credentials, preview, and confirmation; Gmail drafts require preview, explicit draft choice, and OAuth.
- **One target at a time:** each target is generated, reviewed, acted on, and logged before moving to the next.
- **Small and explainable:** plain Python modules and standard-library data handling keep the live build approachable.
- **Honest personalization:** templates use supplied facts and do not invent experience, relationships, or claims.
- **Optional Groq generation:** Groq can draft or refine from supplied facts only; generated content is validated and still requires human review.

## 3. High-level architecture

```mermaid
flowchart TD
    A[data/contacts.json] --> B[Target loader and validation]
    U[CLI or Streamlit UI] --> B
    B --> C{Generator selection}
    C -->|template, default| D[Deterministic generator]
    C -->|groq, configured| E[Groq LLM generator]
    D --> F[Validate generated message]
    E --> F
    F --> G[Preview in terminal]
    G --> H{User decision}
    H -->|Skip| K[Outreach logger]
    H -->|Draft| I[Dry-run draft simulation or Gmail API]
    H -->|Send, confirmed| J[Delivery adapter]
    H -->|Quit| X[Exit]
    I --> K[Outreach logger]
    J --> L[SMTP or dry-run provider]
    L --> K
    K --> M[outreach_log.csv]
```

Delivery adapters own Gmail API and SMTP behavior. The generator and preview remain independent of credentials; the Gmail Drafts adapter uses OAuth, while the SMTP adapter uses App Password settings.

## 4. Components

| Component | Responsibility | Suggested file |
|---|---|---|
| User interfaces | Coordinate loading, preview, confirmation, delivery, and logging | `src/closer/main.py`, `streamlit_app.py` |
| Target loader | Read JSON contacts and validate required fields | `src/closer/input/contacts.py` |
| Domain models | Represent targets and generated emails | `src/closer/domain/models.py` |
| Email generator | Generate deterministic subject and body; Groq remains optional future work | `src/closer/generation/email_generator.py` |
| Delivery adapters | Simulate draft/send, create Gmail API drafts, or send through Gmail SMTP | `src/closer/delivery/` |
| Outreach logger | Append timestamp, recipient, company, role, subject, status, and sanitized error to CSV | `src/closer/audit/logger.py` |
| Configuration | Load `.env`, paths, run cap, dry-run state, and SMTP credentials | `src/closer/config/settings.py` |

The package layout separates both interfaces from data validation, generation, delivery, configuration, and audit logging so each part can be explained and reviewed independently.

## 5. Data contracts

### Outreach target

Required fields:

| Field | Type | Notes |
|---|---|---|
| `recipient_email` | string | Required; validate that it is non-empty and plausibly formatted |
| `company` | string | Required |
| `role` | string | Required |
| `candidate_name` | string | Required; must represent the user's identity |
| `candidate_background` | string | Required; use only claims supplied by the user |

Optional fields include `recipient_name`, `job_url`, `portfolio_url`, `linkedin_url`, `resume_url`, and `personalization_note`. If `recipient_name` is missing, use a neutral greeting. If a personalization note is missing, personalize from the company and role without implying research that was not supplied.

### Generated message

```text
GeneratedEmail
  recipient_email: string
  subject: string
  body: string
```

The generator should keep the body under 150 words, include one clear ask, and return data without sending it.

### Log record

```text
timestamp, recipient_email, company, role, subject, status, error
```

Use stable statuses: `generated`, `drafted`, `sent`, `skipped`, and `failed`. A dry run should be represented clearly (for example, `generated` with a message in the console indicating dry-run); do not record it as `sent`.

## 6. Runtime flow

1. Load configuration and suppression data, then load JSON outreach targets; unreadable suppression data stops the run. Enforce the configured per-run cap.
2. Validate each target. Invalid targets are reported and logged as `failed` where enough context is available; continue to other records.
3. Generate a subject and body using the selected backend (`template` by default, or Groq when explicitly configured). Do not call the email delivery provider from the generator. Validate the result before preview.
4. Display recipient, subject, body, and current mode in the CLI or Streamlit UI.
5. Ask the user to choose **draft**, **send**, **skip**, or **quit**. A send choice requires an explicit confirmation for that message; the UI uses a confirmation checkbox bound to the exact message.
6. In dry-run mode, simulate the requested action and clearly say no email was delivered. For a real SMTP send, require `DRY_RUN=false`, `SEND_MODE=send`, configured App Password credentials, and the per-email confirmation. For a real Gmail Draft, require `DRY_RUN=false`, OAuth credentials, and an explicit `draft` choice after preview.
7. Record the final outcome and any provider error. Do not log credentials or message secrets.
8. Continue until targets are exhausted or the user quits.

## 7. Delivery modes and configuration

Implementation order:

1. `DRY_RUN=true`: preview, confirm, simulate, and log. No credentials needed.
2. For real sends, use Gmail SMTP over STARTTLS on port 587 with a Google App Password.
3. For actual Gmail Drafts, use the separate Gmail API OAuth adapter; SMTP cannot create Gmail Drafts.

Suggested settings:

| Setting | Default | Purpose |
|---|---|---|
| `DRY_RUN` | `true` | Prevent external delivery until deliberately changed |
| `SEND_MODE` | `send` | `send` allows SMTP sends; `draft` restricts live mode to Gmail API drafts |
| `SMTP_USER` | unset | Sender Gmail address; required only for live sends |
| `SMTP_PASSWORD` | unset | Google App Password; required only for live sends |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP endpoint |
| `SMTP_PORT` | `587` | STARTTLS port |
| `GOOGLE_OAUTH_CLIENT_FILE` | `credentials.json` | Google OAuth Desktop client JSON for Gmail Drafts |
| `GOOGLE_OAUTH_TOKEN_FILE` | `token.json` | Local OAuth token cache; ignored by Git |
| `MAX_OUTREACH_PER_RUN` | `5` | Bound the size of a run |
| `INPUT_PATH` | `data/contacts.json` | JSON outreach records |
| `LOG_PATH` | `logs/outreach_log.csv` | Append-only outcome log |
| `SUPPRESSION_PATH` | `data/suppression_list.json` | JSON array of opted-out addresses; missing means empty, malformed means stop |
| `LLM_PROVIDER` | `template` | Future setting: select deterministic `template` or optional `groq` generation |
| `GROQ_API_KEY` | unset | Required only when the Groq generator is selected |
| `LLM_MODEL` | unset | Configurable current Groq model ID; required only in Groq mode |

The Streamlit interface is launched with `python -m streamlit run streamlit_app.py`. It uses the same local `.env`, contacts, suppression list, delivery adapters, and CSV log as the CLI. The UI enforces the configured run cap per browser session, hides recipients with a prior logged `sent` or `drafted` result, and labels dry-run actions clearly. Keep live-mode deployment local unless authentication and access controls are added.

The Gmail Drafts adapter requests only `https://www.googleapis.com/auth/gmail.drafts.create`. Store the downloaded Desktop OAuth client JSON at `GOOGLE_OAUTH_CLIENT_FILE`; the first confirmed draft choice opens Google's consent flow and caches the token at `GOOGLE_OAUTH_TOKEN_FILE`. Both files are ignored by Git. The adapter encodes an RFC 2822 MIME message as base64url and calls `users.drafts.create`; it logs `drafted` only after the API returns an ID. See Google's [Gmail draft creation guide](https://developers.google.com/workspace/gmail/api/guides/drafts) and [OAuth scope list](https://developers.google.com/workspace/gmail/api/auth/scopes).

### Optional Groq LLM generation

Groq is the sole planned LLM provider. Keep deterministic template mode as the default and do not silently make an API request or switch backends. For Groq mode, use the official Python SDK and load `GROQ_API_KEY` from the environment or an ignored local `.env` file. Keep `LLM_MODEL` configurable: available model IDs can change, so select a current text model when implementing the integration using Groq's [quickstart](https://console.groq.com/docs/quickstart) and [current model list](https://console.groq.com/docs/models).

Send only target fields needed to write the email. Instruct the model to use supplied facts only, keep the body under 150 words, and make one clear ask. Validate that the response has a non-empty subject and body, matches the target recipient, contains no unresolved placeholders, and meets the word limit. The Groq generator only creates text; it cannot draft or send. API errors must be clear and sanitized. Do not automatically switch to the template backend after a Groq failure; require an explicit user choice.

Use `SMTP_USER` for the sender's own Gmail address and `SMTP_PASSWORD` for a Google App Password, not the regular account password. Store both only in ignored `.env`; never print or log them. The sender uses TLS and does not retry uncertain sends. Google requires 2-Step Verification for App Passwords; see [Google's App Password guidance](https://support.google.com/mail/answer/185833?hl=en) and [Gmail SMTP settings](https://support.google.com/mail/answer/7104828).

## 8. Safety, privacy, and failure handling

- Treat Groq output as untrusted input: enforce recipient, structure, word-count, and supplied-facts constraints before showing it to the user.
- Keep the Groq API key out of logs and source control; document which target fields are sent to Groq.

- Preview every message and require a per-message user decision.
- Start in dry-run mode and cap each run to a few records.
- Reject missing required fields and empty personalization; do not silently send generic messages.
- Keep an opt-out/suppression check before generation or delivery; suppressed addresses must be skipped and logged.
- Avoid logging full message bodies or secrets. The brief requires subject and outcome metadata, which is sufficient for basic proof/debugging.
- Treat provider errors as `failed`, record a short error description, and continue with the next target where safe.
- Avoid automatic retries for a send whose result is uncertain, since retrying may duplicate an email. Report the ambiguity for manual verification.
- Write CSV rows with the standard `csv` module and UTF-8 encoding; create the header once and preserve prior records.

## 9. Proposed repository layout

```text
the-closer/
├── data/contacts.json
├── data/suppression_list.json
├── logs/.gitkeep
├── src/closer/
│   ├── audit/logger.py
│   ├── config/settings.py
│   ├── delivery/smtp_sender.py
│   ├── domain/models.py
│   ├── generation/email_generator.py
│   ├── input/contacts.py          # JSON contacts and opt-out list
│   ├── preview/cli.py
│   └── main.py
├── streamlit_app.py
├── main.py                 # convenience launcher
├── .env.example
├── .gitignore
├── requirements.txt
└── docs/
```

SMTP and MIME message construction use the Python standard library. `python-dotenv` loads local `.env` settings. The Gmail Drafts adapter uses `google-api-python-client`, `google-auth`, and `google-auth-oauthlib`; the browser UI uses Streamlit. The optional Groq generator is not implemented; template mode does not use its key.

## 10. Incremental implementation plan

1. Load three sample records from `data/contacts.json` and validate required fields.
2. Implement and manually inspect the deterministic generator; keep messages below 150 words.
3. Add terminal preview and `draft` / `send` / `skip` / `quit` choices.
4. Implement dry-run provider behavior and CSV outcome logging.
5. Add opt-out suppression and a maximum-run limit.
6. Use Gmail SMTP with an App Password for explicitly confirmed direct sends; test with the account owner's own address only after the user enables live mode.
7. Create actual Gmail Drafts through Gmail API OAuth, keeping the draft-only scope separate from SMTP sending.
8. Add a Streamlit interface over the same guarded workflow while retaining the CLI.

## 11. Acceptance mapping

| Brief requirement | Architecture support |
|---|---|
| Load at least five targets | JSON target loader and `MAX_OUTREACH_PER_RUN` configurable to five or more |
| Personalized subject and body | Deterministic generator with company, role, and optional supplied hook |
| Preview before sending | CLI and Streamlit previews precede every action |
| Draft or send | Dry-run simulation, Gmail API OAuth drafts, and separately guarded SMTP sends |
| Local proof/debug log | Append-only CSV outcome logger |
| Avoid spam and false claims | Human confirmation, low run cap, opt-out check, supplied-facts-only template |

## 12. Decisions to settle during implementation

- Use Gmail SMTP with an App Password for direct sending and Gmail API OAuth for actual Gmail Draft creation.
- Decide whether targets live in Python, JSON, or CSV after the first hardcoded demo.
- Keep candidate background and personalization notes user-authored. Use Groq for optional LLM drafting/refinement and preserve the same review and confirmation flow. Do not add an OpenAI backend.
