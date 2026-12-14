# Problem Statement: Sprint 3 — The Closer
## Cold Email Writer + Send Bot

## 1. Project Context

In Sprint 3, students will build **“The Closer”**, a cold email writer and send bot that helps a job seeker create and send personalized outreach emails for job listings.

The project combines three micro skills:

- Connecting code to Gmail or an email-sending service
- Understanding what makes a cold outreach email effective
- Sending personalized emails programmatically

By the end of the sprint, students should have a working agent that can take job or company information, generate a personalized cold email, and either draft or send it through Gmail.

This project is designed to be built live in Cursor in front of students, so the implementation should be simple, explainable, and demo-friendly.

## 2. Core Problem

Job seekers often apply to many roles but struggle to write personalized outreach emails at scale. Generic emails have low response rates, while personalized emails take too much time to write manually.

The problem is to build a tool that can:

1. Accept job listing or recruiter/company details
2. Generate a short, personalized cold email
3. Apply proven cold email structure
4. Send or draft the email using Gmail or another email API
5. Keep proof of generated and sent outreach emails

The goal is not to create a spam tool. The goal is to help a user send a small number of thoughtful, personalized, human-reviewed outreach emails.

## 3. Project Goal

Build a **Cold Email Writer + Send Bot** that drafts personalized outreach emails for job listings and sends them from the user’s own email account.

```text
Job Listing / Contact Info
        ↓
Personalization Extraction
        ↓
Cold Email Generation
        ↓
Human Review
        ↓
Draft or Send Email
        ↓
Proof in Sent Folder
```

## 4. Target User

The primary user is a job seeker who wants to reach out to recruiters, hiring managers, founders, or employees about relevant roles.

Example user story:

> As a job seeker, I want to generate personalized cold emails for job opportunities so that I can reach out professionally without writing every email from scratch.

## 5. Inputs

The system should accept one or more job/contact records. For the live Cursor build, start with a simple local input format such as a Python list, JSON file, or CSV file.

Example record:

```json
{
  "recipient_name": "Priya Sharma",
  "recipient_email": "priya@example.com",
  "company": "Acme AI",
  "role": "Backend Engineering Intern",
  "job_url": "https://example.com/job",
  "personalization_note": "Company recently launched an AI workflow automation product",
  "candidate_name": "Your Name",
  "candidate_background": "Python developer interested in automation and AI agents",
  "portfolio_url": "https://github.com/yourname"
}
```

Minimum required fields:

- Recipient email
- Company name
- Role title
- Candidate name
- Candidate background

Optional fields:

- Recipient name
- Job URL
- Portfolio URL
- Personalization note
- LinkedIn URL
- Resume link

## 6. Outputs

For each input record, the system should produce:

1. A subject line
2. A personalized email body
3. A status showing whether the email was drafted or sent
4. A log entry for proof/debugging

Example:

```text
Generated email for: Acme AI — Backend Engineering Intern
Recipient: priya@example.com
Subject: Quick note on the Backend Engineering Intern role
Status: Draft created successfully
```

## 7. Cold Email Requirements

Each generated email should follow a simple, repeatable structure:

1. **Subject line:** short, specific, and related to the role, company, or opportunity.
2. **Personalization hook:** one sentence showing knowledge of the company, role, or recipient.
3. **Relevant introduction:** who the sender is and why they are relevant.
4. **Value/fit statement:** one or two lines connecting the sender’s background to the role.
5. **One clear ask:** request a quick chat, referral, review, or direction to the right person.
6. **Simple sign-off:** name and any available portfolio, GitHub, LinkedIn, or resume link.

Each email should be:

- Under 150 words
- Professional but natural
- Personalized to the company or role
- Free from exaggerated claims
- Focused on one ask only
- Suitable for manual review before sending

## 8. Functional Requirements

### FR1: Load Outreach Targets

Load outreach targets from a simple data source. Accepted options include a hardcoded Python list for the live demo, `contacts.json`, or `jobs.csv`. Begin with hardcoded data for teaching, then optionally move to a file.

### FR2: Generate Personalized Cold Email

Use a reusable template system. The first version can use a deterministic Python template:

```python
subject = f"Quick note on the {role} role"

body = f"""
Hi {recipient_name},

I noticed {company} is hiring for {role}. {personalization_note}

I'm {candidate_name}, and I’ve been building projects around {candidate_background}.
The role stood out because it connects closely with my interest in practical automation and product-focused engineering.

Would you be open to a quick look at my profile or pointing me to the right person?

Best,
{candidate_name}
{portfolio_url}
"""
```

Optional advanced versions can use an LLM to improve tone, add multiple template variations, or score the email before sending.

### FR3: Preview Before Sending

Before sending any email, show a preview and ask the user to confirm. For the live demo, this can be a terminal prompt such as `Send this email? (yes/no):`.

### FR4: Send or Draft Email

Support at least one mode:

- **Draft mode:** create Gmail drafts instead of sending immediately. This is safer for live demos and recommended for students.
- **Send mode:** send through Gmail MCP/Gmail API, Python `smtplib`, SendGrid free tier, or Resend. Support one sending method for the MVP.

### FR5: Logging

Keep a local log of generated outreach. Each entry should include timestamp, recipient email, company, role, subject, status (`generated`, `drafted`, `sent`, `skipped`, or `failed`), and an error message if any.

Suggested file: `outreach_log.csv`.

## 9. Non-Functional Requirements

The app should be:

- Simple enough to explain live
- Safe by default
- Easy to run from Cursor
- Modular, with separate functions for generation, preview, sending, and logging
- Configurable through environment variables
- Clear about errors

## 10. Safety and Ethics Requirements

This project must not become a spam automation tool. It must include:

1. **Human review required:** preview emails before sending.
2. **Low-volume sending:** send only a few emails in the demo.
3. **Personalization required:** avoid sending completely generic emails.
4. **No deceptive identity:** use the sender’s own name and email.
5. **No fake claims:** do not invent experience, referrals, or relationships.
6. **Respect opt-outs:** remove people who ask not to be contacted again from future outreach.

## 11. Suggested Tech Stack

### Recommended MVP

- Python 3
- `smtplib` or Gmail API
- `.env` file for credentials
- `csv` or `json` for input data
- Local CSV file for logs

### Optional tools

- Claude MCP Gmail connector
- SendGrid
- Resend
- OpenAI / Claude API for email rewriting
- Streamlit for a simple UI

## 12. Suggested Folder Structure

```text
the-closer/
├── main.py
├── email_generator.py
├── email_sender.py
├── logger.py
├── contacts.json
├── outreach_log.csv
├── .env.example
├── requirements.txt
└── README.md
```

## 13. Environment Variables

Example `.env.example`:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SENDER_NAME=Your Name
DRY_RUN=true
```

Never commit real passwords or API keys. Use Gmail App Passwords when using SMTP with Gmail. Keep `DRY_RUN=true` by default for safety.

## 14. MVP Scope

The minimum version should:

1. Load 3 to 5 outreach targets
2. Generate a personalized email for each target
3. Preview each email in the terminal
4. Ask for confirmation
5. Send or draft the email
6. Save results to `outreach_log.csv`

A successful MVP does not need a fancy UI.

## 15. Stretch Goals

- Gmail draft creation instead of direct send
- CSV upload
- Streamlit frontend
- LLM-powered email rewriting
- Email quality scoring
- Spam-risk checker
- Multiple subject line suggestions
- Resume or portfolio link insertion
- Follow-up email generator
- Automatic deduplication of recipients

## 16. Demo Flow for Students

1. Create three sample job/contact records.
2. Build a generator function that accepts one contact and returns subject and body.
3. Print the generated email clearly in the terminal.
4. Ask the user whether to send, skip, or save.
5. Add email sending, starting with `DRY_RUN=true`.
6. Write each result to `outreach_log.csv`.
7. Turn off dry run and send one test email to the student’s own address.
8. Show proof in the Sent or Drafts folder.

## 17. Acceptance Criteria

The project is complete when:

- The app can generate at least five personalized cold emails
- Each email includes a subject line and body
- Each email uses company- or role-specific personalization
- The user can preview each email before sending
- The app can send or draft emails successfully
- The app logs each attempt
- Proof is available through screenshots of sent or drafted emails

## 18. Final Submission Requirement

Students must submit:

1. GitHub repository or zipped code
2. Screenshot of five drafted or sent personalized emails
3. `outreach_log.csv`
4. Short explanation of how the system works
5. Notes on which sending method was used

## 19. Micro Skill Badge

**Badge name:** The Outreach Operator

**Badge proof:** Screenshot of three sent personalized emails from the student’s own address, posted publicly.

## 20. Important Teaching Note

The crux of this project is not just sending an email from code. The real learning outcome is understanding how to combine:

- A structured outreach writing system
- Personalization variables
- Email automation
- Human review
- Safe sending practices

Students should leave this sprint knowing how to build small practical agents that connect writing, automation, and real-world workflows.
