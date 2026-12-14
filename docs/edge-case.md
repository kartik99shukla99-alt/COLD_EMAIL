# The Closer — Edge-Case Checklist

This document describes basic boundary and failure cases for the implementation in [implementation_plan.md](implementation_plan.md). Use it during implementation and review. A case marked **Later phase** is a design requirement for the phase named; it is not a claim that the feature already exists.

## 1. Configuration and startup (Phase 0)

| Case | Expected behavior |
|---|---|
| No `.env` file and no environment variables | Start with `DRY_RUN=true`, `SEND_MODE=send`, and `MAX_OUTREACH_PER_RUN=5`. |
| `.env` is absent | Startup still works; credentials are not required for local phases. |
| `DRY_RUN` uses a supported true or false spelling | Parse it consistently, without treating arbitrary non-empty text as true. |
| `DRY_RUN` contains an unsupported value | Stop with a clear configuration error; do not proceed toward delivery. |
| `SEND_MODE` is not `draft` or `send` | Stop with a clear configuration error. |
| `MAX_OUTREACH_PER_RUN` is not a positive integer | Stop with a clear configuration error. |
| `SMTP_PORT` is outside 1 through 65535 | Stop with a clear configuration error. |
| `DRY_RUN=false` but SMTP credentials are missing | Stop before attempting a connection. |
| `DRY_RUN=false` and `SEND_MODE=draft` | Explain that SMTP cannot create Gmail Drafts; do not send. |
| Environment file contains provider secrets | Never print or include the values in errors, logs, or documentation. |

## 2. Target loading and validation (Phase 1; file input in Phase 5)

| Case | Expected behavior |
|---|---|
| Required key is missing | Reject that target and name the missing field. Continue validating other targets. |
| Required field is `null`, empty, whitespace-only, or not a string | Reject that target with a clear field-specific message. |
| Email lacks `@`, local part, domain, or a plausible suffix | Reject that target. |
| Email includes spaces or more than one `@` | Reject that target. |
| Optional field is absent, `null`, or blank | Treat it as absent; generation must not print a dangling label or link. |
| Optional field is present with a non-string value | Reject the target or report a clear validation error; do not crash the whole batch. |
| Recipient name is absent | Use the neutral greeting. |
| One record is malformed among valid records | Retain valid records and report the invalid record. |
| Empty target collection | Report that there is no work; do not crash or invoke a provider. |
| File input is malformed JSON, unavailable, or unreadable (**Phase 5**) | Report the path and corrective action; do not send anything. |
| Input contains an unexpected top-level JSON shape (**Phase 5**) | Reject the file clearly instead of treating dictionary keys as contacts. |

The email check is intentionally a basic format check. It does not verify that the mailbox exists or can receive mail.

## 3. Email generation (Phase 2)

| Case | Expected behavior |
|---|---|
| Personalization note is supplied | Include the user-supplied detail without adding unsupported facts. |
| Personalization note is absent | Use only the supplied company and role as the hook. |
| Optional links are absent | Omit their labels and lines cleanly. |
| One or more optional links are present | Include only the supplied links and label them clearly. |
| Candidate background contains punctuation, non-ASCII text, or line breaks | Produce readable output; reject or normalize unsafe line breaks instead of corrupting the message structure. |
| Candidate background or personalization is extremely long | Reject or report the message if the body is 150 words or more; do not silently truncate facts. |
| Generated body has 149 words | Accept. |
| Generated body has exactly 150 words | Reject; the requirement is strictly under 150. |
| Generated body exceeds 150 words | Reject with the count and a concise correction hint. |
| Subject or body contains empty/unfilled template placeholders | Treat as a generation failure; never display or deliver unresolved placeholders. |
| Text contains braces, percent signs, or template-like characters | Keep them as literal user text; do not evaluate as code or templates. |
| Candidate details do not support a claimed achievement or relationship | Do not invent one. Use only supplied facts and neutral wording. |

Count the body words consistently and document the chosen counting method if edge cases depend on punctuation or URLs.

For the optional Groq backend, keep template mode offline and make no Groq request unless `LLM_PROVIDER=groq` is explicitly selected. Missing credentials/model configuration, API timeout/rate limit, empty response, malformed response, wrong recipient, unsupported factual claims, unresolved placeholders, or output at/over 150 words must fail clearly before preview. Do not silently fall back or deliver a message after an LLM error; let the user explicitly select template mode instead.

## 4. Preview and per-message interaction (Phase 3)

| Case | Expected behavior |
|---|---|
| User chooses `draft`, `send`, `skip`, or `quit` | Apply only the selected action to the current target. |
| User enters an unknown choice | Explain valid choices and ask again; do not call a provider. |
| User chooses `send` then declines the second confirmation | Do not send; record the appropriate non-sent outcome. |
| User chooses `skip` | Do not create a draft or send; proceed according to the workflow. |
| User chooses `quit` | Stop before processing another target. |
| Input stream ends at a prompt (EOF/Ctrl+Z/Ctrl+D) | Exit cleanly without sending or looping forever. |
| Preview is long or includes line breaks | Preserve readable subject/body boundaries and show the correct recipient and mode. |
| Generation fails for one target | Show its error and continue to unrelated records when safe. |

## 5. Dry-run and logging (Phase 4)

| Case | Expected behavior |
|---|---|
| Dry run requests a draft or send | Clearly state that nothing was delivered; never label it `drafted` or `sent`. |
| Log file does not exist | Create it and write one header row. |
| Log file already has rows | Append; do not overwrite prior records or duplicate the header. |
| Log file exists but is empty | Write the header before the first record. |
| Subject/company contains commas, quotes, or newlines | CSV writer quotes fields correctly so row structure remains valid. |
| Log path is unwritable or disk is full | Report the logging failure. Do not falsely claim the operation was logged. |
| Provider raises a known error | Record `failed` with a short sanitized error and continue if safe. |
| Provider result is uncertain after a timeout | Do not retry automatically; flag for manual verification to avoid duplicate email. |
| Error includes credentials or token details | Sanitize it before printing or logging. |
| Log status is outside the documented set | Reject or normalize it; keep status values consistent. |
| Log row would contain the complete body or secrets | Do not write them; retain only required metadata and a short error. |

## 6. Suppression, duplicates, and run limits (Phase 5)

| Case | Expected behavior |
|---|---|
| Recipient appears on the opt-out/suppression list | Skip before provider action and record `skipped` with a clear reason. |
| Duplicate address appears with different letter case or surrounding spaces | Normalize for comparison and process at most once. |
| Duplicate records have different companies or roles | Still do not send twice to the same normalized recipient in one run; report which record was kept/skipped. |
| Input count exceeds `MAX_OUTREACH_PER_RUN` | Process no more than the configured limit; clearly report unprocessed records. |
| Limit is set to 1 | Process at most one target. |
| Suppression list is missing | Follow the documented policy (an empty list is acceptable); do not crash. |
| Suppression list is malformed or unreadable | Fail closed: do not deliver until the list can be read, and explain why. |
| Target is both invalid and suppressed | Reject it as invalid without attempting delivery; logging should not expose unnecessary personal data. |

## 7. Gmail SMTP sending (Phase 6)

| Case | Expected behavior |
|---|---|
| Credentials are missing | Explain setup requirements; do not connect or bypass dry-run. |
| Normal Gmail password is used instead of an App Password | Report authentication failure without logging the password. |
| SMTP connection, TLS negotiation, or authentication fails | Record a sanitized `failed` result; do not retry automatically. |
| SMTP send times out after submission may have started | Mark outcome failed/uncertain, do not retry; ask the user to check Sent. |
| Recipient is refused by SMTP | Record `failed`; do not claim sent. |
| SMTP confirms send | Record `sent` only after provider confirmation. |
| User chooses draft in live SMTP mode | Explain SMTP cannot create Gmail Drafts; no send occurs. |
| Dry run remains enabled | No SMTP connection is made, even if credentials exist. |

## 8. Optional Gmail Drafts API (Phase 7)

| Case | Expected behavior |
|---|---|
| OAuth credentials or required scope are missing | Explain setup; do not send via SMTP as a fallback. |
| User chooses draft before preview | Do not create a draft before human review. |
| Gmail API confirms a draft | Record `drafted` only after provider confirmation. |
| Gmail API times out with uncertain result | Do not automatically create another draft; report uncertainty for manual check. |
| User selects dry-run draft | Simulate and explicitly report that no Gmail Draft was created. |

## 9. Submission artifacts (Phase 8)

| Case | Expected behavior |
|---|---|
| Log or screenshots contain real personal data | Review and redact before public sharing, with the user's approval where needed. |
| Screenshot is not proof of five unique drafts/sends | Do not count it as meeting the five-message evidence requirement. |
| Screenshots and log statuses disagree | Resolve the discrepancy; report only verified outcomes. |
| Provider type or mode is undocumented | Submission is incomplete; state the actual provider and draft/send mode. |

## 10. Streamlit UI (Phase 9)

| Case | Expected behavior |
|---|---|
| Streamlit package is not installed | Show the documented install/launch steps; the CLI remains usable. |
| Contact JSON or suppression list is invalid | Show a clear error and do not offer actions for untrusted data. |
| Contact is suppressed or outside the cap | Do not expose draft/send action buttons for it. |
| User changes the selected contact after checking send confirmation | Confirmation must not carry over to the different message. |
| Live send mode is active but confirmation is unchecked | Keep the send button disabled. |
| Live `SEND_MODE=draft` and user selects send | Keep SMTP sending disabled and explain the mode setting. |
| User clicks a draft or send action in dry-run | Simulate it, show that no external action occurred, and log `generated`. |
| Gmail or SMTP provider fails | Show a sanitized error and log `failed`; never silently invoke the other provider. |
| User refreshes after a logged successful send/draft | Do not offer that recipient again; prior `sent`/`drafted` outcomes remain in the CSV history. |
| Log file is missing | Show an empty activity state; create it only when an action is actually logged. |
| Existing log is unreadable or has an invalid header | Show a clear error and disable actions until history can be checked safely. |

## 11. General invariants

- No invalid, suppressed, duplicate, or over-limit target reaches the provider.
- No real delivery occurs in dry-run mode.
- Every real send is previewed and explicitly confirmed for that message.
- The app never invents candidate experience, company research, referrals, or relationships.
- Errors are understandable and do not expose secrets.
- One target's recoverable failure does not silently mark other targets failed or sent.
- Logs and status messages reflect provider-confirmed outcomes only.
