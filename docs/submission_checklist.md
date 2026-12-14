# Submission Readiness Checklist

## Included in this workspace

- [x] Setup, configuration, selected generation mode, Gmail SMTP sends, Gmail API drafts, and run instructions are documented in the [README](../README.md).
- [x] Five personalized fictional sample contacts are available in `data/contacts.json`.
- [x] `MAX_OUTREACH_PER_RUN` defaults to five.
- [x] `logs/outreach_log.csv` contains the local dry-run workflow record; a five-row safe snapshot is included at [evidence/dry_run_outreach_log.csv](evidence/dry_run_outreach_log.csv). Dry-run outcomes are `generated`; they are not proof of sent email or Gmail drafts.
- [x] The project explains that deterministic template generation is active. Groq is not wired into generation yet.
- [x] Sample recipient addresses use reserved `.example` domains and cannot receive email.

## Still required for live provider evidence

- [ ] Replace fictional records with appropriate, authorized recipients before live use.
- [ ] Configure Google Cloud Gmail API OAuth Desktop credentials and complete account consent.
- [ ] With `DRY_RUN=false` and `SEND_MODE=draft`, review and create five real Gmail Drafts.
- [ ] Save one screenshot per draft in `docs/evidence/` and confirm each appears in Gmail Drafts.
- [ ] Review screenshots and the log for personal data before sharing or submitting.

No real Gmail drafts or sends are represented as completed by this checklist. OAuth client credentials and token files are local secrets and must not be included in a submission archive.
