# The Closer

The Closer generates personalized cold outreach emails, previews each message for human review, and records outcomes. It includes both a command-line workflow and a local Streamlit browser UI, with guarded Gmail SMTP sending and actual Gmail Drafts through the Gmail API. Dry-run mode is enabled by default.

## Requirements

- Python 3.11 or newer
- pip
- Gmail account with 2-Step Verification and a Google App Password for SMTP sending
- Google Cloud OAuth Desktop client credentials for actual Gmail Drafts
- Gmail API enabled in the Google Cloud project used for OAuth
- Streamlit for the browser UI (installed from `requirements.txt`)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` locally. Set `SMTP_USER` to the Gmail address that will send mail and `SMTP_PASSWORD` to its Google App Password. Do not use your normal Gmail password. Never commit `.env`; it is ignored by Git. The app does not need SMTP credentials while `DRY_RUN=true` or when creating Gmail drafts.

Google requires 2-Step Verification to create an App Password. Create one at [Google App Passwords](https://myaccount.google.com/apppasswords). Treat it like a password and do not paste it into chat.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `SMTP_HOST` | `smtp.gmail.com` | Gmail SMTP host |
| `SMTP_PORT` | `587` | STARTTLS port |
| `SMTP_USER` | placeholder | Sending Gmail address |
| `SMTP_PASSWORD` | placeholder | Google App Password, not the normal account password |
| `SENDER_NAME` | blank | Optional display name |
| `DRY_RUN` | `true` | Simulate actions without connecting to SMTP |
| `SEND_MODE` | `send` | Live SMTP supports sending; SMTP cannot create Gmail drafts |
| `MAX_OUTREACH_PER_RUN` | `5` | Maximum contacts processed per run |
| `INPUT_PATH` | `data/contacts.json` | Contact records |
| `LOG_PATH` | `logs/outreach_log.csv` | Append-only result log |
| `SUPPRESSION_PATH` | `data/suppression_list.json` | JSON array of addresses that must not be contacted |
| `GOOGLE_OAUTH_CLIENT_FILE` | `credentials.json` | OAuth Desktop client JSON downloaded from Google Cloud |
| `GOOGLE_OAUTH_TOKEN_FILE` | `token.json` | Local OAuth token cache; ignored by Git |
| `LLM_PROVIDER` | `template` | `template` is active; `groq` is not wired into generation yet |
| `LLM_MODEL` | `qwen/qwen3.8-27b` | Selected Groq model for the optional LLM path |
| `GROQ_API_KEY` | blank | Groq API key, needed only after enabling the Groq generation path |

To send a real email, set `DRY_RUN=false`, set `SEND_MODE=send`, configure SMTP credentials, choose `send` at the preview, and type `yes` at the confirmation prompt. The send still uses SMTP and an App Password.

To create a real Gmail Draft, enable the Gmail API in a Google Cloud project, create an OAuth Client ID of type **Desktop app**, and save the downloaded JSON at the path in `GOOGLE_OAUTH_CLIENT_FILE` (default `credentials.json`). For an OAuth consent screen in testing mode, add the Gmail account as a test user. Set `DRY_RUN=false`, choose `draft` at the preview, and complete the browser consent prompt on first use. The app requests only `https://www.googleapis.com/auth/gmail.drafts.create`, then stores its refresh token in `token.json`; both credential files are ignored by Git. A later `draft` choice creates a draft in Gmail without sending it. To use the live draft path without SMTP settings, set `SEND_MODE=draft`; `SEND_MODE=send` permits SMTP sending as well as draft choices.

## Run

```powershell
python main.py
```

Launch the browser UI locally with:

```powershell
python -m streamlit run streamlit_app.py
```

The CLI and browser UI share the same `.env`, contacts, suppression list, provider adapters, and CSV log. `code.html` is the static Stitch design reference; `streamlit_app.py` is the working interface connected to project data and guarded actions. The UI is intended for local use; do not expose a live-send configuration on a public server.

The command validates JSON contacts, removes duplicate recipients, enforces the run cap, and skips addresses in the suppression list before generation or delivery. A missing suppression file is treated as empty; a malformed or unreadable one stops the run. The command previews each eligible message before the user chooses `draft`, `send`, `skip`, or `quit`. The sender uses TLS, does not retry uncertain sends, and logs only message metadata and status, not the body or credentials.

## Submission evidence

The sample input contains five personalized fictional contacts using reserved `.example` domains. It supports a five-message dry-run, but these addresses cannot receive real drafts or email. The local dry-run log is at `logs/outreach_log.csv`; a safe five-row snapshot is included at `docs/evidence/dry_run_outreach_log.csv`. It records `generated`, not `drafted` or `sent`. For real proof, replace the samples with appropriate authorized recipients, configure Gmail OAuth, set `DRY_RUN=false` and `SEND_MODE=draft`, then choose `draft` after reviewing each message. Save five screenshots of the resulting Gmail Drafts under `docs/evidence/` and review screenshots and logs for personal information before sharing. See the [submission checklist](docs/submission_checklist.md).

## Project structure

```text
data/contacts.json
data/suppression_list.json # opted-out addresses; starts empty
logs/outreach_log.csv       # created at runtime; ignored by Git
credentials.json            # OAuth Desktop client file; ignored by Git
token.json                  # OAuth token cache; ignored by Git
streamlit_app.py             # local browser interface
src/closer/
├── audit/                  # CSV logging
├── config/                 # environment settings
├── delivery/               # dry-run, Gmail Drafts API, and SMTP adapters
├── domain/                 # target and email models
├── generation/             # deterministic email generation
├── input/                  # JSON loading and validation
├── preview/                # terminal preview and confirmation
└── main.py                 # application orchestration
```

The optional Groq LLM path is not implemented yet. `qwen/qwen3.8-27b` is selected for it; `LLM_PROVIDER=template` means current generation stays deterministic and does not use this model or require a Groq key. Check Groq's [supported models](https://console.groq.com/docs/models) for changes before enabling the integration.

## Project documents

- [Problem statement](docs/problem_statement.md)
- [System architecture](docs/architecture.md)
- [Phase-wise implementation plan](docs/implementation_plan.md)
- [Edge-case checklist](docs/edge-case.md)
- [Phase evaluation guide](docs/eval.md)
- [Submission readiness checklist](docs/submission_checklist.md)
- [Streamlit UI phase](docs/implementation_plan.md#phase-9--streamlit-ui)
