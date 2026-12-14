# The Closer — Phase Evaluation Guide for AI Implementation

Use this guide whenever an AI agent implements or changes a phase in [implementation_plan.md](implementation_plan.md). The AI should evaluate the current phase against its gate, gather evidence, fix failures, and report the result before starting a later phase.

## 1. Evaluation rules

1. **Evaluate only the requested phase and any prerequisite work it depends on.** Do not quietly implement later phases.
2. **Read the relevant requirements first:** this guide, [implementation_plan.md](implementation_plan.md), [architecture.md](architecture.md), and [problem_statement.md](problem_statement.md).
3. **Inspect the actual changed files.** Do not infer that a feature exists because a document says it should.
4. **Run the smallest useful verification available** when the user asks to test/verify or when the implementation task calls for a runnable phase. Do not claim tests passed if they were not run.
5. **Check both a normal case and relevant failure/boundary cases** using [edge-case.md](edge-case.md). Add automated tests only when requested or already part of the project’s test setup.
6. **Fix failures in the current scope** and repeat the relevant checks. Do not advance the phase gate while a required criterion fails.
7. **Keep external actions disabled during evaluation.** Do not send real email or create real drafts unless the user explicitly requests that specific action and the required configuration is present.
8. **Do not expose secrets or real recipient data** in test output, logs, or the final report.
9. **Report evidence precisely:** name commands/checks and their outcomes. Distinguish verified behavior from code inspection and unverified assumptions.

## 2. Result labels

Use one label for every phase criterion:

- **PASS** — implemented and supported by observed verification evidence.
- **PARTIAL** — some behavior exists, but at least one required criterion is missing or incomplete.
- **FAIL** — a required behavior is absent or a check failed.
- **BLOCKED** — verification cannot proceed because of a specific missing dependency, permission, or external state.
- **NOT IN SCOPE** — belongs to another phase; name that phase rather than implying it is complete.

A phase is **READY** only when every required criterion is PASS. PARTIAL, FAIL, or BLOCKED means the gate is not ready. NOT IN SCOPE is allowed only for explicitly later-phase capabilities.

## 3. Phase gates

### Phase 0 — Project setup

Evaluate:

- Required files exist: entry point, configuration, `.env.example`, `.gitignore`, dependency file, and README.
- Fresh/default configuration is dry-run with a five-contact cap; SMTP credentials are not required in dry-run.
- Invalid config values fail clearly instead of silently choosing unsafe values.
- `.env` and credential/token files are ignored; the example contains placeholders only.
- The documented startup command works without provider credentials and does not perform external actions.

Evidence: file inspection, startup command output, and config boundary checks. Do not print actual secret values.

### Phase 1 — Sample targets and validation

Evaluate:

- Three fictional sample records exist and load.
- The five required fields are enforced; empty, whitespace-only, null, and wrong-type values are handled clearly.
- Basic email-format validation rejects malformed addresses.
- Optional fields are accepted and blank optionals behave as absent.
- Missing recipient name produces a neutral greeting.
- A malformed target does not prevent valid sibling records from loading.

Evidence: sample load plus malformed-email and missing-field checks with valid records in the same batch.

### Phase 2 — Email generation

Evaluate the deterministic backend as the required Phase 2 baseline:

- Generator accepts a validated target and returns recipient, subject, and body without network/provider behavior.
- Subject or body identifies the company and role.
- Supplied personalization is used; absent notes fall back only to supplied company/role details.
- Introduction, grounded fit statement, one clear ask, sign-off, and available links are present.
- Missing links are omitted cleanly.
- Every sample body is under 150 words; exactly 150 or more is rejected or clearly reported.
- Generated claims do not exceed the source target data.

Evidence: generate all samples, inspect outputs, and check both a boundary-length body and a missing-note/missing-link case.

For the optional Groq extension described in the plan, additionally verify that `LLM_PROVIDER=template` makes no Groq request, Groq mode requires `GROQ_API_KEY` and a configured `LLM_MODEL`, and returned output passes the same recipient, factuality, structure, and word-count checks. Mock API responses for normal, malformed, and over-limit outputs; do not require a real API call to evaluate the deterministic baseline.

### Phase 3 — Preview and interaction

Evaluate:

- Preview includes recipient, subject, body, and active mode before the action prompt.
- `draft`, `send`, `skip`, and `quit` have distinct correct behavior.
- Send requires a second explicit confirmation.
- Invalid input reprompts; EOF exits safely.
- No path sends without the preview and confirmation sequence.

Evidence: scripted/manual input paths in dry-run mode. Do not perform actual sends.

### Phase 4 — Dry-run provider and CSV logging

Evaluate:

- Dry-run makes no provider call and never claims `sent` or `drafted`.
- CSV includes required metadata and the defined statuses, uses a header once, and appends without overwriting.
- CSV quoting works for comma/quote/newline characters.
- Provider errors are sanitized, recorded, and handled safely.
- Uncertain send outcomes are not automatically retried.
- Full bodies and credentials are not logged.

Evidence: dry-run output and temporary-log checks for creation, append, escaping, and error status. Avoid altering user logs during verification.

### Phase 5 — Guardrails and JSON input

Evaluate:

- Valid JSON target data loads; malformed JSON and wrong top-level shapes fail clearly.
- Run cap is enforced, including a cap of one.
- Duplicate addresses are normalized and processed at most once.
- Suppressed recipients are skipped before provider action.
- Suppressed and duplicate recipients are written to the CSV as `skipped`.
- Unreadable/malformed suppression data fails closed.
- Invalid or unpersonalized targets cannot reach delivery.

Evidence: temporary input/suppression fixtures and a provider spy or dry-run proving blocked records produce no provider action.

### Phase 6 — Gmail SMTP sending

Evaluate:

- SMTP uses STARTTLS and a Google App Password loaded from `.env`; the normal account password is never requested or logged.
- Live sending requires `DRY_RUN=false`, `SEND_MODE=send`, a preview, and explicit send confirmation.
- Missing credentials, bad authentication, refused recipient, and timeout produce safe failures; uncertain sends are not retried.
- `sent` is recorded only after SMTP confirms success.
- Draft choice in live SMTP mode is rejected clearly because SMTP cannot create a Gmail Draft.
- Dry-run remains the default and makes no provider request.

Evidence: mocked SMTP checks for TLS/auth/send and error paths. A real send to the account owner's own address requires explicit authorization; never use an outreach contact for an integration test.

### Phase 7 — Optional Gmail Drafts API

Evaluate:

- Gmail API OAuth is separate from SMTP App Passwords and requests only the scope needed to create Drafts.
- Preview and user choice still precede draft creation.
- `drafted` is recorded only after provider confirmation.
- Dry-run remains the default; failures do not fall back to sending.

Evidence: mocked provider outcomes plus a real Draft verification only if the user explicitly authorizes and configures it.

### Phase 8 — Submission readiness

Evaluate:

- README explains setup, provider, configuration, and run behavior accurately.
- At least five personalized outputs are supported by configured input and the run cap.
- Log and proof artifacts are present and mutually consistent.
- Required provider/mode explanation is included.
- Shared artifacts have been reviewed for unintended personal information.

Evidence: artifact inventory and consistency review. Do not claim screenshots or real draft/send proof exist unless they are present and verified.

### Phase 9 — Streamlit UI

Evaluate:

- UI starts from the documented command and loads the same `.env`, contacts, suppression list, providers, and CSV log as the CLI.
- Five eligible sample contacts are displayed within the configured cap; suppressed and over-cap contacts cannot reach an action.
- Recipients with a prior logged `sent` or `drafted` result are excluded to reduce duplicate external actions across browser refreshes.
- A prior failed SMTP record describing an uncertain outcome is blocked until the user checks Sent.
- The full subject/body preview appears before draft, send, or skip actions.
- Dry-run actions are labeled simulated and log only `generated`.
- Live send requires the exact-message confirmation control and `SEND_MODE=send`; live drafts use the Gmail API adapter and require the user's explicit draft action.
- Provider failures are sanitized, logged as `failed`, and do not silently switch provider or action.
- Activity view reads the existing log without modifying outcomes.
- An unreadable or structurally invalid existing log shows an error and disables actions instead of bypassing history checks.

Evidence: launch the app locally, inspect a dry-run preview, exercise a skip or simulated action, and confirm the corresponding CSV status. Do not use live credentials or create a real draft/send for UI verification unless the user explicitly requests that action.

## 4. AI evaluation report template

At the end of each implementation phase, the AI should provide a short report in this format:

```text
Phase: <number and name>
Result: READY | NOT READY

Criteria:
- <criterion>: PASS/PARTIAL/FAIL/BLOCKED — <brief evidence>

Checks run:
- <command or manual check>: <result>

Not verified / deferred:
- <specific item and phase, or "None">

Files changed:
- <file>: <purpose>

Next phase: <number and name, only if this phase is READY>
```

The AI must not report READY based solely on code being written. It should cite observed evidence for runnable behavior and clearly mark provider/account-dependent behavior as BLOCKED or unverified when it cannot be safely exercised.
