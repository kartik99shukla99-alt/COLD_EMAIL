"""Streamlit interface for reviewing and processing outreach messages."""

import csv
import hashlib
import sys
from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_DIR = PROJECT_ROOT / "src"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from closer.audit import append_outreach_log
from closer.audit.logger import CSV_FIELDS
from closer.config import Settings, load_settings
from closer.delivery import DryRunEmailSender, GmailDraftSender, SMTPEmailSender
from closer.delivery.smtp_sender import DeliveryError
from closer.domain import EmailGenerationError, OutreachTarget
from closer.generation import generate_email
from closer.input import load_suppression_list, load_targets


st.set_page_config(
    page_title="The Closer | Desktop Workspace",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root {
        --bg: #0b111e; --panel: #121a2b; --card: #182236;
        --raised: #1e293b; --ink: #f8fafc; --muted: #94a3b8;
        --line: #27344e; --teal: #2dd4bf; --green: #34d399;
        --amber: #fbbf24; --red: #f87171;
      }
      .stApp { background: var(--bg); color: var(--ink); }
      .stApp, .stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"] { color: #f8fafc; }
      .stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stWidgetLabel"] p { color: #cbd5e1 !important; }
      [data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
      [data-testid="stSidebar"] > div:first-child { padding-top: 1.2rem; }
      [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
      [data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: #f8fafc; }
      .block-container { max-width: 1240px; padding-top: 2rem; padding-bottom: 3rem; }
      [data-testid="stMetric"] { background: var(--card); border: 1px solid var(--line); padding: 12px 14px; border-radius: 8px; }
      [data-testid="stMetricLabel"] { color: var(--muted); }
      [data-testid="stMetricValue"] { color: var(--ink); }
      .brand { display: flex; align-items: center; gap: 10px; padding-bottom: 16px; border-bottom: 1px solid var(--line); }
      .brand-icon { width: 38px; height: 38px; border-radius: 7px; display: grid; place-items: center; background: var(--teal); color: #042f2e; font-size: 21px; }
      .brand-name { font-size: 1.1rem; line-height: 1.2; font-weight: 700; color: var(--ink); }
      .brand-sub { font-size: .76rem; color: var(--muted); margin-top: 3px; }
      .mode-pill, .status-pill { display: inline-block; border-radius: 999px; padding: 4px 9px; font: 600 .72rem ui-monospace, SFMono-Regular, Consolas, monospace; }
      .mode-dry { background: #064e3b; color: #a7f3d0; border: 1px solid #34d39966; }
      .mode-live { background: #451a03; color: #fde68a; border: 1px solid #fbbf2466; }
      .status-eligible { background: #134e4a; color: #99f6e4; }
      .status-completed { background: #1e293b; color: #cbd5e1; }
      .status-blocked { background: #451a03; color: #fde68a; }
      .status-suppressed { background: #450a0a; color: #fecaca; }
      .hero-title { font-size: 2rem; font-weight: 750; letter-spacing: -.035em; margin: 0; }
      .hero-copy { color: var(--muted); margin: 6px 0 0; }
      .section-label { color: var(--muted); text-transform: uppercase; letter-spacing: .12em; font-size: .72rem; font-weight: 700; }
      .preview-shell { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 20px; }
      .preview-meta { color: var(--muted); font-size: .88rem; }
      .path-copy { color: var(--teal); font: .72rem ui-monospace, SFMono-Regular, Consolas, monospace; overflow-wrap: anywhere; }
      [data-testid="stSelectbox"] [data-baseweb="select"] > div { background: #182236 !important; border-color: #475569 !important; }
      [data-testid="stSelectbox"] [data-baseweb="select"] *,
      [data-testid="stSelectbox"] [role="combobox"] { color: #f8fafc !important; -webkit-text-fill-color: #f8fafc !important; }
      [data-baseweb="popover"] ul, [data-baseweb="popover"] li { background: #121a2b !important; color: #f8fafc !important; }
      [data-baseweb="popover"] li:hover { background: #1e293b !important; }
      [data-testid="stTextArea"] textarea { background: #0b111e !important; color: #f8fafc !important; -webkit-text-fill-color: #f8fafc !important; border-color: #475569 !important; opacity: 1 !important; }
      [data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p { color: #f8fafc !important; }
      [data-testid="stMetricLabel"] { color: #cbd5e1 !important; }
      [data-testid="stMetricValue"] { color: #f8fafc !important; }
      [data-testid="stAlert"] p { color: inherit; }
      div[data-testid="stButton"] button[kind="primary"] { background: var(--teal); border-color: var(--teal); color: #042f2e; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _write_log(
    settings: Settings,
    target: OutreachTarget,
    *,
    status: str,
    subject: str = "",
    error: str = "",
) -> None:
    append_outreach_log(
        recipient_email=target.recipient_email,
        company=target.company,
        role=target.role,
        subject=subject,
        status=status,
        error=error,
        log_path=settings.log_path,
    )


def _message_key(target: OutreachTarget, subject: str, body: str) -> str:
    value = f"{target.recipient_email}\0{subject}\0{body}".encode("utf-8")
    return hashlib.sha256(value).hexdigest()[:16]


def _read_activity(path: Path) -> tuple[list[dict[str, str]], str | None]:
    if not path.is_file():
        return [], None
    try:
        with path.open("r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if set(CSV_FIELDS) - set(reader.fieldnames or ()):
                return [], "The outreach log is missing required columns. Repair or move it before continuing."
            return list(reader), None
    except (OSError, UnicodeError, csv.Error) as exc:
        return [], f"The outreach log could not be read: {exc}"


try:
    settings = load_settings()
    suppressed = load_suppression_list(settings.suppression_path)
    targets, load_issues = load_targets(settings.input_path)
except (ValueError, OSError) as exc:
    st.error(f"The app could not load its settings or contact files: {exc}")
    st.info("Check the paths and JSON formats in your local configuration, then reload the app.")
    st.stop()

activity_rows, activity_error = _read_activity(settings.log_path)
successful_history: dict[str, str] = {}
uncertain_history: dict[str, str] = {}
for row in activity_rows:
    email = str(row.get("recipient_email") or "").casefold()
    if not email:
        continue
    if row.get("status") in {"drafted", "sent"}:
        successful_history[email] = row["status"]
    elif row.get("status") == "failed":
        error = str(row.get("error") or "").casefold()
        if any(marker in error for marker in ("timed out or disconnected", "outcome uncertain", "not confirmed")):
            uncertain_history[email] = str(row.get("error") or "Delivery outcome is uncertain; check Sent before retrying.")

suppressed_contacts = {
    target.recipient_email.casefold()
    for target in targets
    if target.recipient_email.casefold() in suppressed
}
completed_contacts = {
    email for email in successful_history if any(
        target.recipient_email.casefold() == email for target in targets
    )
}
eligible_pool = [
    target for target in targets
    if target.recipient_email.casefold() not in suppressed
    and target.recipient_email.casefold() not in successful_history
    and target.recipient_email.casefold() not in uncertain_history
]
eligible_contacts = eligible_pool[: settings.max_outreach_per_run]
over_cap_contacts = eligible_pool[settings.max_outreach_per_run :]

if "processed_contacts" not in st.session_state:
    st.session_state.processed_contacts = set()
if "generation_failures" not in st.session_state:
    st.session_state.generation_failures = set()
if "last_action" not in st.session_state:
    st.session_state.last_action = None
processed: set[str] = st.session_state.processed_contacts


with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-icon">✉</div><div><div class="brand-name">The Closer</div><div class="brand-sub">Cold email writer + send bot</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Settings")
    mode_class = "mode-dry" if settings.dry_run else "mode-live"
    st.markdown(
        f'**DRY_RUN** <span class="mode-pill {mode_class}">{str(settings.dry_run).upper()}</span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"**Send mode:** `{settings.send_mode}`")
    st.markdown(f"**Max contacts / run:** `{settings.max_outreach_per_run}`")
    st.markdown("**Contact input file**")
    st.caption(str(settings.input_path))
    st.markdown("**Outreach log**")
    st.caption(str(settings.log_path))

    if settings.dry_run:
        st.success("Dry run is on — email actions are simulated.")
    else:
        st.warning("Live mode is on — confirmed sends reach recipients.")

    if st.button("↻  Reload contacts", width="stretch"):
        st.rerun()

    st.divider()
    st.markdown("### Batch progress")
    progress = min(len(processed) / settings.max_outreach_per_run, 1.0)
    st.progress(progress, text=f"{len(processed)} / {settings.max_outreach_per_run} processed this session")
    batch_left, batch_right = st.columns(2)
    batch_left.metric("Eligible", len(eligible_contacts))
    batch_right.metric("Completed", len(completed_contacts))
    batch_left.metric("Suppressed", len(suppressed_contacts))
    batch_right.metric("Over cap", len(over_cap_contacts))
    if uncertain_history:
        st.warning(f"{len(uncertain_history)} uncertain delivery outcome(s) — check Sent before retrying.")

    st.divider()
    st.caption("Session safe · No auto-send")


header_left, header_right = st.columns([4, 1])
with header_left:
    st.markdown('<h1 class="hero-title">The Closer</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="hero-copy">Generate personalized cold emails, review every message, then choose an action. Outcomes are recorded in your outreach log.</p>',
        unsafe_allow_html=True,
    )
with header_right:
    st.markdown("&nbsp;", unsafe_allow_html=True)
    if settings.dry_run:
        st.markdown('<span class="mode-pill mode-dry">DRY RUN</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="mode-pill mode-live">LIVE MODE</span>', unsafe_allow_html=True)

if activity_error:
    st.error(activity_error)
    st.warning("Actions are disabled because previous outcomes cannot be checked safely.")
if load_issues:
    with st.expander(f"Contact file notes ({len(load_issues)})"):
        for issue in load_issues:
            st.write(issue.message)

st.markdown('<div class="section-label">Select outreach target</div>', unsafe_allow_html=True)


def _contact_status(target: OutreachTarget) -> tuple[str, str, str]:
    email = target.recipient_email.casefold()
    if email in suppressed:
        return "Suppressed", "status-suppressed", "This recipient is on your suppression list. Draft and send actions are unavailable."
    if email in successful_history:
        outcome = successful_history[email]
        label = "Already sent" if outcome == "sent" else "Already drafted"
        return label, "status-completed", "A previous successful action is recorded in the outreach log. Actions are disabled to prevent duplicate outreach."
    if email in uncertain_history:
        return "Check Sent", "status-blocked", "SMTP did not confirm the outcome. Check Gmail Sent before considering any retry; actions are disabled for this contact."
    if target in over_cap_contacts:
        return "Over cap", "status-blocked", f"This contact is outside the current {settings.max_outreach_per_run}-contact run cap."
    if email in processed:
        return "Processed this session", "status-completed", "This contact already received an action in the current session."
    if len(processed) >= settings.max_outreach_per_run:
        return "Run complete", "status-blocked", "The configured contact limit has been reached for this session."
    return "Eligible", "status-eligible", "Ready for review. No draft or send occurs until you choose an action."


if not targets:
    st.info("No contacts are available. Add contacts to the configured JSON input file and reload.")
else:
    def contact_label(target: OutreachTarget) -> str:
        index = targets.index(target) + 1
        status, _, _ = _contact_status(target)
        return f"#{index:02}  {target.company} — {target.role}  ·  {target.recipient_email}  ({status})"

    selected = st.selectbox(
        "Choose a contact",
        targets,
        format_func=contact_label,
        key="selected_contact",
        label_visibility="collapsed",
    )
    status_label, status_class, status_message = _contact_status(selected)

    try:
        generated = generate_email(selected)
    except EmailGenerationError as exc:
        st.error(f"Message generation failed: {exc}")
        failure_key = selected.recipient_email.casefold()
        if failure_key not in st.session_state.generation_failures:
            try:
                _write_log(settings, selected, status="failed", error=str(exc))
            except (OSError, ValueError) as log_exc:
                st.warning(f"The generation error could not be added to the outreach log: {log_exc}")
            st.session_state.generation_failures.add(failure_key)
    else:
        with st.container(border=True):
            preview_header, word_count_col = st.columns([4, 1])
            with preview_header:
                title_col, badge_col = st.columns([4, 1])
                with title_col:
                    st.subheader(f"{selected.company} — {selected.role}")
                with badge_col:
                    st.markdown(
                        f'<span class="status-pill {status_class}">{status_label}</span>',
                        unsafe_allow_html=True,
                    )
                st.caption(f"Recipient: {generated.recipient_email}")
            with word_count_col:
                count_class = "status-eligible" if generated.word_count < 150 else "status-suppressed"
                count_text = f"{generated.word_count} words · {'Under 150' if generated.word_count < 150 else 'Over limit'}"
                st.markdown(
                    f'<div style="text-align:right"><span class="status-pill {count_class}">{count_text}</span></div>',
                    unsafe_allow_html=True,
                )

            st.markdown("**Subject**")
            st.write(generated.subject)
            st.markdown("**Email body**")
            st.text_area(
                "Full email preview",
                value=generated.body,
                height=250,
                disabled=True,
                label_visibility="collapsed",
                key=f"body-{_message_key(selected, generated.subject, generated.body)}",
            )

            if status_label != "Eligible":
                st.warning(status_message)
            elif generated.word_count >= 150:
                st.error("This message is at or above the 150-word limit and cannot be processed.")
            elif activity_error:
                st.error("Actions are disabled until the outreach log can be read.")
            else:
                send_confirmed = st.checkbox(
                    "I reviewed this exact message and confirm the send action.",
                    key=f"confirm-send-{_message_key(selected, generated.subject, generated.body)}",
                )
                action_left, action_middle, action_right = st.columns([1.2, 1.2, 1])
                cap_remaining = settings.max_outreach_per_run - len(processed)

                def finish_action(status: str, message: str, error: str = "") -> None:
                    notice = message
                    try:
                        _write_log(
                            settings,
                            selected,
                            status=status,
                            subject=generated.subject,
                            error=error,
                        )
                    except (OSError, ValueError) as log_exc:
                        notice = f"{message} Logging also failed: {log_exc}"
                    processed.add(selected.recipient_email.casefold())
                    st.session_state.processed_contacts = processed
                    st.session_state.last_action = {"status": status, "message": notice}

                with action_left:
                    draft_label = "Simulate Gmail draft" if settings.dry_run else "Create Gmail draft"
                    if st.button(
                        draft_label,
                        type="primary",
                        disabled=cap_remaining < 1,
                        width="stretch",
                    ):
                        if settings.dry_run:
                            result = DryRunEmailSender().create_draft(generated)
                            finish_action(result.status, result.message)
                        else:
                            try:
                                result = GmailDraftSender(settings).create_draft(generated)
                                finish_action(result.status, result.message)
                            except DeliveryError as exc:
                                finish_action("failed", str(exc), str(exc))
                            except Exception:
                                message = "Unexpected Gmail API error; draft creation was not confirmed."
                                finish_action("failed", message, message)
                        st.rerun()

                with action_middle:
                    send_label = "Simulate send email" if settings.dry_run else "Send email"
                    send_disabled = (
                        not send_confirmed
                        or cap_remaining < 1
                        or (not settings.dry_run and settings.send_mode != "send")
                    )
                    if st.button(
                        send_label,
                        disabled=send_disabled,
                        width="stretch",
                    ):
                        if settings.dry_run:
                            result = DryRunEmailSender().send_email(generated)
                            finish_action(result.status, result.message)
                        else:
                            try:
                                result = SMTPEmailSender(settings).send_email(generated)
                                finish_action(result.status, result.message)
                            except DeliveryError as exc:
                                finish_action("failed", str(exc), str(exc))
                            except Exception:
                                message = "Unexpected SMTP error; check Sent before retrying."
                                finish_action("failed", message, message)
                        st.rerun()

                with action_right:
                    if st.button(
                        "Skip contact",
                        disabled=cap_remaining < 1,
                        width="stretch",
                    ):
                        finish_action("skipped", "Contact skipped; no email was sent.")
                        st.rerun()

                if settings.dry_run:
                    st.caption("Simulation only — nothing will be delivered or added to Gmail.")
                elif settings.send_mode == "draft":
                    st.caption("Live draft mode is active. SMTP sends are disabled by SEND_MODE=draft.")
                elif not send_confirmed:
                    st.caption("Live delivery is disabled until you confirm this exact message.")

last_action = st.session_state.get("last_action")
if last_action:
    if last_action["status"] == "failed":
        st.error(last_action["message"])
    elif last_action["status"] == "skipped":
        st.info(last_action["message"])
    elif settings.dry_run:
        st.success(last_action["message"])
    else:
        st.success(last_action["message"])

with st.expander("Recent activity"):
    if activity_error:
        st.error(activity_error)
    elif activity_rows:
        st.dataframe(activity_rows[-100:][::-1], width="stretch", hide_index=True)
    else:
        st.caption("No outreach activity has been logged yet.")
    st.caption(f"Outreach log · metadata only · {settings.log_path}")
