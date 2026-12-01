# pages/single_resume.py
"""Single Resume Screening Page for SmartScreen AI — Redesigned."""

from __future__ import annotations

import html
import queue
import threading
import time
from datetime import datetime
from typing import Literal, cast

import streamlit as st

# Type alias for badge variant
BadgeVariant = Literal["matched", "missing", "category", "warning", "info", "neutral", "muted"]


def _to_badge_variant(variant: str) -> BadgeVariant:
    """Convert string to BadgeVariant literal."""
    return cast(BadgeVariant, variant)

# Import new CodyHouse components
from ui.codyhouse import (
    avatar,
    badge as ch_badge,
    chips,
    skill_chips,
    card,
    hero,
    page_header,
    toast_success,
    toast_error,
    toast_info,
    toast_warning,
)
from ui import (
    metric_card,
    kpi_strip,
    upload_zone,
    text_area_zone,
    progress_bar,
    section_header,
    empty_state,
    confidence_gauge,
    explanation_chart,
    create_pipeline_tracker,
    DEFAULT_PIPELINE_STEPS,
    PipelineStep,
    StepStatus,
    run_pipeline_with_tracking,
    divider,
    info_row,
    resume_timeline,
)
from services import process_single, load_backend
from state import (
    get_single_result,
    set_single_result,
    SessionKeys,
)


# Page Config is set in streamlit_app.py (root) -- do NOT call set_page_config here


# ─── Session State Keys ────────────────────────────────────────────────────────

UPLOADED_KEY = f"{SessionKeys.SINGLE_UPLOADED}"
JD_KEY = f"{SessionKeys.SINGLE_JD}"
PROCESSING_KEY = f"{SessionKeys.SINGLE_PROCESSING}"
ERROR_KEY = f"{SessionKeys.SINGLE_ERROR}"
PROCESSING_MESSAGE_KEY = f"{SessionKeys.SINGLE_PROCESSING_MSG}"

# Async processing queue — stored PER-SESSION (not module-level) to prevent cross-user bleed.
# Initialised in _init_page_state() and accessed via session state key.
_PROGRESS_QUEUE_KEY = "_single_progress_queue"
PROCESSING_THREAD_KEY = f"{SessionKeys.SINGLE_PROCESSING_THREAD}"
PROCESSING_STAGE_KEY = f"{SessionKeys.SINGLE_PROCESSING_STAGE}"
PROCESSING_PROGRESS_KEY = f"{SessionKeys.SINGLE_PROCESSING_PROGRESS}"
CANCEL_REQUESTED_KEY = f"{SessionKeys.SINGLE_CANCEL_REQUESTED}"


def _init_page_state() -> None:
    """Initialize page-specific session state."""
    if UPLOADED_KEY not in st.session_state:
        st.session_state[UPLOADED_KEY] = None
    if JD_KEY not in st.session_state:
        st.session_state[JD_KEY] = ""
    if PROCESSING_KEY not in st.session_state:
        st.session_state[PROCESSING_KEY] = False
    if ERROR_KEY not in st.session_state:
        st.session_state[ERROR_KEY] = None
    if PROCESSING_MESSAGE_KEY not in st.session_state:
        st.session_state[PROCESSING_MESSAGE_KEY] = ""
    # Per-session progress queue — created here so it’s never shared across sessions
    if _PROGRESS_QUEUE_KEY not in st.session_state:
        st.session_state[_PROGRESS_QUEUE_KEY] = queue.Queue()


# ─── Custom CSS for Page Width ────────────────────────────────────────────────

st.html("""
<style>
/* Page max-width constraint */
.main .block-container {
    max-width: 1400px !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

/* Candidate Intelligence header bar */
.candidate-intelligence-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--st-border-color, #334155);
}

/* Stat tiles row */
.stat-tile {
    background: var(--st-secondary-background-color, #1E2130);
    border: 1px solid var(--st-border-color, #334155);
    border-radius: 12px;
    padding: 14px 16px;
}
.stat-tile .value { font-size: 18px; font-weight: 700; }
.stat-tile .label { font-size: 11px; color: var(--st-text-muted-color, #94A3B8); margin-top: 2px; }

/* Skill match list items */
.skill-match-item { display: flex; align-items: center; gap: 8px; padding: 3px 0; font-size: 13px; }
.skill-match-item.matched { color: #34D399; }
.skill-match-item.missing { color: #F87171; }

/* Contact row items */
.contact-item { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; }

/* Dialog styling */
.stDialog > div {
    max-width: 600px !important;
}

/* Skill dialog */
.skills-dialog .stMarkdown {
    font-size: 13px;
}

/* Progress card */
.progress-card {
    background: var(--st-secondary-background-color, #1E2130);
    border: 1px solid var(--st-border-color, #334155);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    margin-bottom: 0.5rem;
    transition: all 0.2s ease;
}
.progress-card.processing {
    border-color: var(--st-primary-color, #60A5FA);
    box-shadow: 0 0 0 1px var(--st-primary-color, #60A5FA);
}
.progress-card.completed {
    border-color: var(--st-success-color, #34D399);
}
.progress-card.error {
    border-color: var(--st-red-color, #F87171);
}

/* Avatar */
.avatar-circle {
    width: 80px;
    height: 80px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    font-weight: 700;
    color: white;
    margin: 0 auto;
}
</style>
""")


# ─── Helper Functions ────────────────────────────────────────────────────────

def _get_initials(name: str) -> str:
    """Generate initials from name."""
    if not name or name == "Not detected":
        return "?"
    parts = name.strip().split()
    if len(parts) >= 2:
        return f"{parts[0][0]}{parts[-1][0]}".upper()
    return parts[0][0].upper()


def _prepare_timeline_entries(experience: dict) -> list[dict]:
    """Transform backend experience data to resume_timeline format."""
    details = experience.get("details", [])
    entries = []
    
    for exp in details:
        if not exp.get("company") and not exp.get("title"):
            continue
        
        end_date = exp.get("end_date")
        is_current = not end_date or end_date in (None, "", "Present", "Current", "Now")
        
        # Generate duration string from duration_years
        duration_years = exp.get("duration_years")
        if duration_years:
            years = int(duration_years)
            months = int((duration_years - years) * 12)
            if years > 0 and months > 0:
                duration = f"{years} yr {months} mo"
            elif years > 0:
                duration = f"{years} yr"
            else:
                duration = f"{months} mo"
        else:
            duration = exp.get("duration")
        
        entries.append({
            "role": exp.get("title", "Unknown Role"),
            "company": exp.get("company", ""),
            "start_date": exp.get("start_date"),
            "end_date": exp.get("end_date"),
            "current": is_current,
            "duration": duration,
            "description": exp.get("description"),
            "skills": exp.get("skills", []),
        })
    
    return entries


# ─── State Enum ───────────────────────────────────────────────────────────────

class PageState:
    EMPTY = "empty"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETE = "complete"
    ERROR = "error"


# ─── Processing Messages ────────────────────────────────────────────────────────

PROCESSING_MESSAGES = [
    "Analyzing resume…",
    "Extracting candidate information…",
    "Evaluating candidate profile…",
    "Preparing screening results…",
]


def _get_processing_message() -> str:
    """Get the next processing message in rotation."""
    idx = st.session_state.get("_msg_idx", 0)
    msg = PROCESSING_MESSAGES[idx]
    st.session_state["_msg_idx"] = (idx + 1) % len(PROCESSING_MESSAGES)
    return msg


def _get_page_state() -> str:
    """Determine current page state."""
    if st.session_state.get(PROCESSING_KEY, False):
        return PageState.PROCESSING
    if st.session_state.get(ERROR_KEY):
        return PageState.ERROR
    uploaded = st.session_state.get(UPLOADED_KEY)
    if uploaded is not None:
        result = get_single_result()
        if (
            result is not None
            and st.session_state.get("single_result_file") == uploaded.name
        ):
            return PageState.COMPLETE
        return PageState.UPLOADED
    return PageState.EMPTY


# ─── Processing Stages (Fake but Visual) ────────────────────────────────────────

_PROCESSING_STAGES = [
    ("Parsing resume…", 0.15),
    ("Extracting skills & experience…", 0.40),
    ("Matching with job description…", 0.70),
    ("Scoring & finalizing…", 0.95),
]


def _single_processing_worker(
    uploaded,
    jd: str,
    progress_queue: queue.Queue,
    cancel_event: threading.Event,
) -> None:
    """Background worker: animates the progress bar while the API runs.

    Strategy:
    - A timer sub-thread advances the bar smoothly from 5%→9% every 800 ms,
      capped at 90% so it never falsely shows 100% before the result arrives.
    - Stage labels rotate through the pipeline steps based on progress.
    - On completion the bar snaps to 100% then sends the result message.
    """
    from services import process_single

    # Shared mutable state between timer and this thread
    _state = {"progress": 0.05, "stop": False}

    def _tick() -> None:
        """Increment progress smoothly until stop is requested."""
        while not _state["stop"] and not cancel_event.is_set():
            time.sleep(0.8)
            if _state["stop"] or cancel_event.is_set():
                break
            _state["progress"] = min(_state["progress"] + 0.05, 0.90)
            # Pick stage label based on current progress
            p = _state["progress"]
            if p < 0.25:
                stage, label = 0, _PROCESSING_STAGES[0][0]
            elif p < 0.50:
                stage, label = 1, _PROCESSING_STAGES[1][0]
            elif p < 0.75:
                stage, label = 2, _PROCESSING_STAGES[2][0]
            else:
                stage, label = 3, _PROCESSING_STAGES[3][0]
            progress_queue.put(("stage", {
                "stage": stage,
                "progress": _state["progress"],
                "message": label,
            }))

    # Send the very first tick so the bar moves away from 0% immediately
    progress_queue.put(("stage", {
        "stage": 0,
        "progress": 0.05,
        "message": _PROCESSING_STAGES[0][0],
    }))

    timer = threading.Thread(target=_tick, daemon=True)
    timer.start()

    try:
        if cancel_event.is_set():
            _state["stop"] = True
            progress_queue.put(("cancelled", {}))
            return

        result = process_single(uploaded, jd)

        _state["stop"] = True   # stop the animation ticker
        timer.join(timeout=1.0)

        if cancel_event.is_set():
            progress_queue.put(("cancelled", {}))
            return

        if "error" in result:
            progress_queue.put(("error", {"error": result["error"]}))
        else:
            # Snap to 100% then send result
            progress_queue.put(("stage", {
                "stage": len(_PROCESSING_STAGES),
                "progress": 1.0,
                "message": "Complete!",
            }))
            progress_queue.put(("result", {"result": result, "jd": jd}))

    except Exception as e:
        _state["stop"] = True
        if not cancel_event.is_set():
            progress_queue.put(("error", {"error": str(e)}))



# ─── Fragment: Upload Section (Left Column) ──────────────────────────────────

@st.fragment
def render_input_panel() -> None:
    """Render upload and JD input panel (left column)."""
    _init_page_state()
    
    state = _get_page_state()
    
    # Show uploaded file status
    if state in (PageState.UPLOADED, PageState.PROCESSING, PageState.COMPLETE):
        uploaded = st.session_state.get(UPLOADED_KEY)
        if uploaded:
            size_mb = round(len(uploaded.getvalue()) / 1024 / 1024, 2)
            with st.container(border=True):
                st.markdown("**Resume Uploaded** :material/check_circle:")
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.caption(f"📄 {uploaded.name} · {size_mb} MB")
                with col2:
                    st.caption("✓ Ready")
                with col3:
                    if st.button("✗", key="remove_file", help="Remove file", width='stretch'):
                        st.session_state[UPLOADED_KEY] = None
                        set_single_result(None)
                        st.session_state["single_screened_at"] = None
                        st.rerun()
    
    # Upload card (only show if no file uploaded)
    if state == PageState.EMPTY:
        with st.container(border=True):
            st.markdown("**1. Upload Resume** :material/upload_file:")
            st.caption("Supports PDF, DOCX, PNG, JPG · Max 16 MB")
            uploaded = upload_zone(
                label="Resume File",
                accepted_types=["pdf", "docx", "png", "jpg", "jpeg"],
                max_size_mb=16,
                key="single_upload",
                help_text="Drag and drop or click to browse",
                border=False,
            )

            if uploaded is not None:
                st.session_state[UPLOADED_KEY] = uploaded
                set_single_result(None)
                st.session_state["single_screened_at"] = None
                st.rerun()

    st.space("small")

    # Job Description card
    with st.container(border=True):
        st.markdown("**2. Job Description (Optional)** :material/description:")
        st.caption("Add a job description to enable skill matching")
        jd = text_area_zone(
            label="Job Description",
            placeholder="Paste the job description here...\n\nEnables JD match score and skill gap analysis.",
            height=140,
            key="single_jd",
            help_text="Enables JD match score and skill gap analysis",
            border=False,
        )
        st.caption(f"{len(jd)}/5000 characters")

        if jd != st.session_state[JD_KEY]:
            st.session_state[JD_KEY] = jd

    st.space("small")

    # Screen button
    can_screen = st.session_state.get(UPLOADED_KEY) is not None and not st.session_state.get(PROCESSING_KEY, False)

    if st.button(
        "▶ Screen Resume",
        type="primary",
        icon=":material/play_arrow:",
        width='stretch',
        disabled=not can_screen,
        key="screen_btn",
    ):
        st.session_state[PROCESSING_KEY] = True
        st.rerun()  # full-page rerun so the right column renders the progress panel

    # Helper text
    st.caption("💡 Add a job description for JD match and skill-gap analysis.")


def _run_processing_pipeline(uploaded, jd: str) -> None:
    """Start background processing thread for single resume."""
    # Initialize processing state
    st.session_state[PROCESSING_STAGE_KEY] = 0
    st.session_state[PROCESSING_PROGRESS_KEY] = 0
    st.session_state[PROCESSING_MESSAGE_KEY] = _PROCESSING_STAGES[0][0]
    st.session_state[CANCEL_REQUESTED_KEY] = False

    # Use per-session queue stored in session state
    progress_queue: queue.Queue = st.session_state[_PROGRESS_QUEUE_KEY]
    # Clear any stale messages from previous run
    while not progress_queue.empty():
        try:
            progress_queue.get_nowait()
        except queue.Empty:
            break

    cancel_event = threading.Event()
    st.session_state[PROCESSING_THREAD_KEY] = cancel_event

    thread = threading.Thread(
        target=_single_processing_worker,
        args=(uploaded, jd, progress_queue, cancel_event),
        daemon=True,
    )
    thread.start()
    st.session_state["_single_processing_thread_obj"] = thread


@st.fragment(run_every="500ms")
def _render_single_progress_panel() -> None:
    """Live-updating progress panel: drains the queue AND renders the progress bar.

    Using run_every="500ms" so both the queue drain and the UI update happen
    inside the fragment's own rerun cycle — no full-page rerun needed for ticks.
    A full rerun is only triggered on completion / error / cancel.
    """
    if not st.session_state.get(PROCESSING_KEY):
        return

    # ─ 1. Drain the per-session progress queue ─────────────────────────────────────
    progress_queue: queue.Queue = st.session_state.get(_PROGRESS_QUEUE_KEY, queue.Queue())
    while True:
        try:
            msg_type, data = progress_queue.get_nowait()
        except queue.Empty:
            break

        if msg_type == "stage":
            st.session_state[PROCESSING_STAGE_KEY] = data["stage"]
            st.session_state[PROCESSING_PROGRESS_KEY] = data["progress"]
            st.session_state[PROCESSING_MESSAGE_KEY] = data["message"]

        elif msg_type == "result":
            st.session_state["single_screened_at"] = datetime.now()
            set_single_result(data["result"], data["jd"])
            uploaded_now = st.session_state.get(UPLOADED_KEY)
            st.session_state["single_result_file"] = (
                uploaded_now.name if uploaded_now is not None else None
            )
            st.session_state[PROCESSING_KEY] = False
            st.session_state[CANCEL_REQUESTED_KEY] = False
            st.session_state["_single_processing_thread_obj"] = None
            toast_success("🎉 Resume screened successfully!")
            st.rerun()   # full rerun to show results panel
            return

        elif msg_type == "error":
            st.session_state[ERROR_KEY] = data["error"]
            st.session_state[PROCESSING_KEY] = False
            st.session_state[CANCEL_REQUESTED_KEY] = False
            st.session_state["_single_processing_thread_obj"] = None
            st.rerun()
            return

        elif msg_type == "cancelled":
            st.session_state[PROCESSING_KEY] = False
            st.session_state[CANCEL_REQUESTED_KEY] = False
            st.session_state["_single_processing_thread_obj"] = None
            toast_info("Processing cancelled")
            st.rerun()
            return

    # ─ 2. Render live progress bar (reads updated session state from above) ──────
    stage    = st.session_state.get(PROCESSING_STAGE_KEY, 0)
    progress = float(st.session_state.get(PROCESSING_PROGRESS_KEY, 0.0))
    message  = st.session_state.get(PROCESSING_MESSAGE_KEY, "Analyzing resume…")
    pct      = int(progress * 100)

    st.html("""
    <style>
    .progress-panel {
        background: var(--background-color, #0f1117);
        border: 1px solid rgba(99,102,241,0.35);
        border-radius: 14px;
        padding: 1.6rem 1.8rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 0 28px rgba(99,102,241,0.12);
    }
    .progress-title {
        font-size: 1rem;
        font-weight: 600;
        color: #a5b4fc;
        letter-spacing: 0.02em;
        margin-bottom: 0.9rem;
    }
    .progress-pct {
        font-size: 2rem;
        font-weight: 700;
        color: #e0e7ff;
        line-height: 1;
    }
    .progress-msg {
        font-size: 0.82rem;
        color: #94a3b8;
        margin-top: 0.3rem;
        min-height: 1.1em;
    }
    .stage-row {
        display: flex;
        gap: 6px;
        margin-top: 1rem;
        flex-wrap: wrap;
    }
    .stage-pill {
        font-size: 0.72rem;
        padding: 3px 10px;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.12);
        color: #64748b;
        background: transparent;
        white-space: nowrap;
    }
    .stage-pill.done   { background: rgba(52,211,153,0.15); border-color:#34D399; color:#34D399; }
    .stage-pill.active { background: rgba(99,102,241,0.18); border-color:#818CF8; color:#c7d2fe;
                         animation: pulse-pill 1.4s ease-in-out infinite; }
    @keyframes pulse-pill {
        0%,100% { box-shadow: 0 0 0 0 rgba(99,102,241,0.45); }
        50%      { box-shadow: 0 0 0 4px rgba(99,102,241,0); }
    }
    </style>
    """)

    # Build stage pills HTML
    pills_html = '<div class="stage-row">'
    stage_labels = [s[0].replace("…", "").strip() for s in _PROCESSING_STAGES]
    for i, label in enumerate(stage_labels):
        if i < stage:
            pills_html += f'<span class="stage-pill done">✓ {label}</span>'
        elif i == stage:
            pills_html += f'<span class="stage-pill active">⟳ {label}</span>'
        else:
            pills_html += f'<span class="stage-pill">{label}</span>'
    pills_html += '</div>'

    st.html(f"""
    <div class="progress-panel">
        <div class="progress-title">🔍 Analyzing Resume</div>
        <div style="display:flex;align-items:baseline;gap:0.75rem;">
            <div class="progress-pct">{pct}%</div>
            <div class="progress-msg">{message}</div>
        </div>
    </div>
    """)

    # Native Streamlit progress bar (accessible + responsive)
    st.progress(progress)

    # Stage step pills
    st.html(pills_html)

    # Cancel button
    st.divider()
    if st.button("❌ Cancel", key="cancel_single_prog", type="secondary", width='stretch'):
        cancel_event = st.session_state.get(PROCESSING_THREAD_KEY)
        if cancel_event:
            cancel_event.set()
        st.session_state[CANCEL_REQUESTED_KEY] = True
        st.rerun()



# ─── Candidate Result Rendering ──────────────────────────────────────────────

def _get_jd_match_badge(jd_match: float) -> tuple[str, str]:
    """Use a neutral label; semantic similarity bands are not fit categories."""
    return "Rescaled text similarity", "neutral"


def _get_confidence_badge(confidence: float) -> tuple[str, str]:
    """Use a neutral label; the output is not a calibrated hiring probability."""
    return "Classifier output", "neutral"


def _render_candidate_header(result: dict) -> None:
    """Render the candidate header with name, role, confidence, JD match."""
    category = result.get("predicted_category", "Unknown")
    confidence = result.get("confidence", 0)
    jd_match = result.get("jd_match_score", 0)
    experience = result.get("experience", {}) or {}
    exp_years = experience.get("total_years")
    exp_level = experience.get("level", "unknown")
    exp_text = (
        f"{exp_years} yr extracted from resume"
        if exp_years not in (None, 0)
        else "Experience not extracted"
    )
    name = result.get("name", "Not detected")
    location = result.get("location", "")
    initials = _get_initials(name)

    screened_at = st.session_state.get("single_screened_at")
    timestamp_str = screened_at.strftime("Completed · %b %d, %Y · %I:%M %p") if screened_at else "Completed"

    jd_badge_text, jd_badge_color = _get_jd_match_badge(jd_match)
    conf_badge_text, conf_badge_color = _get_confidence_badge(confidence)

    with st.container(border=True):
        # Add elevated-like shadow via custom CSS
        st.html("""
        <style>
        [data-testid="stVerticalBlock"] > .element-container:has(> .stMarkdown) + .stMarkdown ~ * {
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        </style>
        """)
        # ── Title row ──────────────────────────────────────────────────────────
        with st.container(horizontal=True, horizontal_alignment="distribute",
                          vertical_alignment="center"):
            st.markdown("### Candidate Intelligence")
            ch_badge(timestamp_str, variant="matched", size="sm")

        st.divider()

        # ── Avatar | Name+badges | Gauges (side-by-side) ──────────────────────
        av_col, id_col, g_col = st.columns([1, 3, 2.5], gap="medium")

        with av_col:
            avatar(name=name, size="lg", variant="initials")

        with id_col:
            st.markdown(f"#### {name}")
            with st.container(horizontal=True, gap="small"):
                ch_badge(category, variant="category")
                ch_badge(conf_badge_text, variant=conf_badge_color)
            st.caption(f"Predicted Role  ·  {exp_text}")

        with g_col:
            # Both gauges side-by-side in one row
            gc1, gc2 = st.columns(2, gap="small")
            with gc1:
                confidence_gauge(confidence, label="Confidence", size=90, stroke_width=7)
                st.caption("Classifier confidence output")
            with gc2:
                if jd_match > 0:
                    confidence_gauge(jd_match, label="JD Similarity", size=90, stroke_width=7)
                    st.caption("JD semantic similarity (not requirement coverage)")
                    ch_badge(jd_badge_text, variant=jd_badge_color, size="sm")
                else:
                    st.caption(":gray[JD semantic similarity]")
                    st.caption(":gray[— add JD]")
            st.caption(
                "These are model outputs, not calibrated hiring or interview probabilities. "
                "Semantic similarity does not measure complete requirement coverage."
            )

        # ── Meta strip ─────────────────────────────────────────────────────────
        st.divider()
        meta_items = [("Experience", exp_text)]
        if location:
            meta_items.append(("Location", location))
        email = result.get("email", "")
        phone = result.get("phone", "")
        if email and email not in ("", "N/A", "Not detected"):
            meta_items.append(("Email", email))
        if phone and phone not in ("", "N/A", "Not detected"):
            meta_items.append(("Phone", phone))
        info_row(meta_items, columns=min(len(meta_items), 4))



def _render_contact_row(result: dict) -> None:
    """Render contact information row with icons."""
    contact_items = []
    if result.get("email") and result["email"] not in ("", "N/A", "Not detected"):
        contact_items.append({"icon": "✉", "label": "Email", "value": result["email"]})
    if result.get("phone") and result["phone"] not in ("", "N/A", "Not detected"):
        contact_items.append({"icon": "📞", "label": "Phone", "value": result["phone"]})
    if result.get("location"):
        contact_items.append({"icon": "📍", "label": "Location", "value": result["location"]})
    # LinkedIn - hidden in Phase 1 (backend doesn't extract)
    # if result.get("linkedin"):
    #     contact_items.append({"icon": "🔗", "label": "LinkedIn", "value": result["linkedin"]})
    
    if contact_items:
        with st.container(horizontal=True, horizontal_alignment="space-between", gap="large"):
            for item in contact_items:
                with st.container(horizontal=True, gap="small", vertical_alignment="center"):
                    st.html(f"<span style='font-size: 16px;'>{item['icon']}</span>")
                    st.caption(f"{item['label']}: `{item['value']}`")


def _render_quick_info_row(result: dict) -> None:
    """Render 4 stat tiles row — fixed height via CSS."""
    experience = result.get("experience", {}) or {}
    exp_years = experience.get("total_years")
    exp_level = experience.get("level", "unknown")
    education = result.get("education", [])
    location = result.get("location")

    education_text = "Not detected"
    if education and education != ["N/A"]:
        highest = education[0]
        if isinstance(highest, dict):
            parts = [p for p in [
                highest.get("degree"), highest.get("institution"), str(highest["year"]) if highest.get("year") else None
            ] if p]
            education_text = " · ".join(parts)
        else:
            education_text = str(highest)

    tiles = [
        {"value": f"{exp_years} yr" if exp_years else "Not extracted", "label": "Experience extracted"},
        {"value": exp_level.title() if exp_level and exp_level.lower() != "unknown" else "Not extracted", "label": "Career level extracted"},
        {"value": education_text, "label": "Education extracted"},
        {"value": location or "—", "label": "Location"},
    ]

    # Inject CSS once for equal-height tiles with text clamping
    st.html("""
    <style>
    .stat-tile { text-align:center; padding: 0.5rem 0.25rem; }
    .stat-tile .value {
        font-size: 1rem; font-weight: 600; color: #e2e8f0;
        display: -webkit-box; -webkit-line-clamp: 2;
        -webkit-box-orient: vertical; overflow: hidden;
        word-break: break-word; min-height: 2.6rem;
    }
    .stat-tile .label { font-size: 0.72rem; color: #64748b; margin-top: 0.2rem; }
    </style>
    """)

    cols = st.columns(4, gap="small")
    for i, tile in enumerate(tiles):
        with cols[i]:
            with st.container(border=True):
                st.html(f"<div class='stat-tile'><div class='value'>{html.escape(str(tile['value']))}</div><div class='label'>{html.escape(str(tile['label']))}</div></div>")
    st.caption("These are fields extracted from the supplied resume. They are not independently verified.")





def _render_candidate_overview(result: dict) -> None:
    """
    Render candidate overview section — role, level, experience, education, contact.
    """
    experience = result.get("experience", {}) or {}
    exp_years = experience.get("total_years")
    exp_level = experience.get("level", "unknown")
    education = result.get("education", [])

    with st.container(border=True):
        st.markdown("**Candidate Overview** :material/person:")
        st.caption(
            "Role, career level, experience, education, and contact details shown here "
            "are extracted from the supplied resume and have not been independently verified."
        )
        info_items = [
            ("Role", result.get("predicted_category", "Unknown")),
            ("Extracted Level", exp_level.title() if exp_level and exp_level.lower() != "unknown" else "Not extracted"),
            ("Experience", f"{exp_years} yr" if exp_years else "Not detected"),
        ]

        if education and education != ["N/A"]:
            highest = education[0]
            if isinstance(highest, dict):
                edu_text = f"{highest.get('degree', '')} · {highest.get('institution', '')}"
                if highest.get('year'):
                    edu_text += f" · {highest['year']}"
                info_items.append(("Education", edu_text))
            else:
                info_items.append(("Education", highest))

        location = result.get("location")
        if location:
            info_items.append(("Location", location))

        info_row(info_items, columns=min(len(info_items), 4))

        st.space("small")
        contact_items = []
        if result.get("email") and result["email"] not in ("", "N/A", "Not detected"):
            contact_items.append(("Email", result["email"]))
        if result.get("phone") and result["phone"] not in ("", "N/A", "Not detected"):
            contact_items.append(("Phone", result["phone"]))
        if contact_items:
            info_row(contact_items, columns=min(len(contact_items), 2))

def _render_skills_section(result: dict) -> None:
    """Render categorized skills section with consistent column grid."""
    skills = result.get("skills", {})
    if not skills:
        return

    total_skills = sum(len(v) for v in skills.values())

    with st.container(border=True):
        st.markdown("**Skills** :material/psychology:")
        hdr, btn_col = st.columns([3, 1], gap="medium")
        with hdr:
            st.caption(f"{total_skills} skills extracted")
        with btn_col:
            if st.button("View all", type="secondary", key="view_all_skills", width="stretch"):
                @st.dialog("All Skills")
                def show_all_skills():
                    st.caption(f"Total: {total_skills} skills")
                    st.divider()
                    for category, skill_list in skills.items():
                        st.markdown(f"**{category.replace('_', ' ').title()}**")
                        cols = st.columns(min(len(skill_list), 4), gap="small")
                        for i, skill in enumerate(skill_list):
                            with cols[i % len(cols)]:
                                ch_badge(skill, variant="category", size="sm")
                        st.divider()
                show_all_skills()

        # Render each category with a fixed 4-col grid
        for category, skill_list in skills.items():
            if not skill_list:
                continue
            st.caption(category.replace("_", " ").title())
            cols = st.columns(4, gap="small")
            for i, skill in enumerate(skill_list[:8]):
                with cols[i % 4]:
                    ch_badge(skill, variant="category", size="sm")



def _render_jd_match_section(result: dict, jd: str) -> None:
    """Render JD match and skill gap section."""
    jd_match = result.get("jd_match_score", 0)
    matched = result.get("matched_skills", [])
    missing = result.get("missing_skills", [])

    with st.container(border=True):
        st.markdown("**JD Semantic Similarity & Extracted Skill Terms** :material/compare:")
        if not jd.strip():
            st.caption("No job description was supplied. JD similarity and skill-term comparison were not performed.")
            return

        # JD Match score
        col1, col2 = st.columns([1, 3], gap="medium")
        with col1:
            confidence_gauge(jd_match, label="JD semantic similarity", size=120, stroke_width=10)
            st.caption(f"{jd_match}/100 rescaled text similarity — not a candidate-fit score")
        with col2:
            progress_bar(jd_match, color="info", height=8)

        # Skill gaps
        st.space("small")
        col1, col2 = st.columns(2, gap="medium")

        with col1:
            with st.container(border=True):
                st.markdown(f"**Skill terms found in both extractions ({len(matched)})** :material/check_circle:")
                if matched:
                    for skill in matched[:15]:
                        ch_badge(skill, variant="matched", size="sm", dot=True)
                else:
                    st.caption("No matched skill terms were identified by the current comparison.")

        with col2:
            with st.container(border=True):
                st.markdown(f"**JD skill terms not found in resume extraction ({len(missing)})** :material/info:")
                if missing:
                    for skill in missing[:15]:
                        ch_badge(skill, variant="missing", size="sm", dot=True)
                else:
                    st.caption("No unmatched JD skill terms were returned. This does not establish that every requirement is met.")

        st.caption("This is extracted term comparison and whole-text semantic similarity, not proficiency verification or complete requirement coverage. An unmatched term may reflect wording or parsing differences.")


def _render_timeline_and_education(result: dict) -> None:
    """Render combined experience timeline and education section side by side."""
    experience = result.get("experience", {}) or {}
    details = experience.get("details", [])
    education = result.get("education", [])
    
    if not details and (not education or education == ["N/A"]):
        return
    
    col1, col2 = st.columns([1.2, 1], gap="large")
    
    with col1:
        if details:
            entries = _prepare_timeline_entries(experience)
            if entries:
                with st.container(border=True):
                    st.markdown("**Experience Extracted from Resume** :material/work_history:")
                    st.caption("Roles, employers, dates, and durations below are resume claims and have not been independently confirmed.")
                    # Scroll container caps height so it doesn't push other sections down
                    st.html("<div style='max-height:420px;overflow-y:auto;padding-right:4px;'>")
                    resume_timeline(entries, compact=False)
                    st.html("</div>")
        else:
            with st.container(border=True):
                st.markdown("**Experience Timeline** :material/work_history:")
                st.caption("No experience data available")
    
    with col2:
        if education and education != ["N/A"]:
            with st.container(border=True):
                st.markdown("**Education Extracted from Resume** :material/school:")
                st.caption("These education details are extracted from the supplied resume and have not been independently verified.")
                for edu in education[:3]:
                    if isinstance(edu, dict):
                        degree = edu.get("degree", "")
                        institution = edu.get("institution", "")
                        year = edu.get("year")
                        raw = edu.get("raw_text", "")

                        parts = []
                        if degree:
                            parts.append(degree)
                        if institution:
                            parts.append(institution)
                        if year:
                            parts.append(str(year))

                        if parts:
                            st.markdown(" • ".join(parts))
                        elif raw:
                            st.markdown(f"• {raw}")
                    else:
                        st.markdown(f"• {edu}")
        else:
            with st.container(border=True):
                st.markdown("**Education** :material/school:")
                st.caption("No education data available")


def _render_ai_explanation(result: dict) -> None:
    """Render AI explanation section with feature contribution chart."""
    raw_explanation = result.get("explanation", [])
    category = result.get("predicted_category", "Unknown")
    confidence = result.get("confidence", 0)

    # Clean and validate explanation data to prevent Vega-Lite scale domain warnings
    explanation = []
    for exp in raw_explanation:
        if not isinstance(exp, dict):
            continue
        feature = exp.get("feature")
        value = exp.get("value")
        # Skip entries with missing or invalid data
        if feature is None or value is None:
            continue
        # Ensure value is a valid finite number
        try:
            value_float = float(value)
            if not (value_float == value_float and abs(value_float) != float('inf')):  # NaN or Inf check
                continue
        except (TypeError, ValueError):
            continue
        # Ensure feature is a non-empty string
        feature_str = str(feature).strip()
        if not feature_str:
            continue
        explanation.append({"feature": feature_str, "value": value_float})

    if not explanation:
        return

    with st.container(border=True):
        st.markdown("**Heuristic Model Feature Signals** :material/psychology:")
        st.caption(f"Terms associated with the predicted class **{category}**. Classifier confidence output: {confidence}%.")
        st.caption("These are heuristic feature signals, not SHAP values, causal explanations, or proof that a term determined the prediction.")
        st.caption(":green[Green] is a positive heuristic signal · :red[Red] is a negative heuristic signal")

        chart = explanation_chart(explanation, max_features=12, height=320)
        st.altair_chart(chart, theme=None)

        with st.expander("View as table", expanded=False):
            import pandas as pd
            df = pd.DataFrame(explanation[:12])
            df["direction"] = df["value"].apply(lambda v: "✓ Supports" if v >= 0 else "✗ Opposes")
            st.dataframe(
                df[["feature", "value", "direction"]],
                column_config={
                    "feature": "Keyword",
                    "value": st.column_config.NumberColumn("Contribution", format="+.4f"),
                    "direction": "Impact",
                },
                hide_index=True,
                width='stretch',
            )

        # OKF structured profile (additive)
        if result.get("okf") or result.get("jd_okf"):
            with st.expander("View OKF (structured)", expanded=False):
                if result.get("okf"):
                    st.markdown("**Resume OKF Profile**")
                    st.json(result["okf"])
                if result.get("jd_okf"):
                    st.markdown("**Job Description OKF Profile**")
                    st.json(result["jd_okf"])


def _render_error_state() -> None:
    """Render error state with retry option."""
    error_msg = st.session_state.get(ERROR_KEY, "Unknown error")
    
    with st.container(border=True):
        st.markdown("**Screening Failed** :material/error:")
        st.error("✕ Unable to screen resume")
        st.caption(f"We couldn't complete the analysis: {st.session_state.get(ERROR_KEY, 'Unknown error')}")
        st.divider()
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Try Again", type="primary", width='stretch'):
                st.session_state[ERROR_KEY] = None
                st.session_state[PROCESSING_KEY] = False
                st.rerun()
        with col2:
            if st.button("Change Resume", type="secondary", width='stretch'):
                st.session_state[UPLOADED_KEY] = None
                st.session_state[ERROR_KEY] = None
                st.rerun()


def _render_advanced_details(result: dict) -> None:
    """Render advanced details section with raw extracted data."""
    # Show raw text preview if available
    full_text = result.get("full_text")
    if not full_text:
        return

    with st.container(border=True):
        st.markdown("**Raw Text Preview** :material/article:")
        st.caption("Full extracted resume text (first 2000 characters)")
        st.text_area("Extracted Resume Text", full_text[:2000], height=200, disabled=True, label_visibility="collapsed")


def _render_results_panel() -> None:
    """Render the complete results panel based on page state."""
    state = _get_page_state()
    
    if state == PageState.EMPTY:
        empty_state(
            icon=":material/description:",
            title="Upload a Resume to Begin",
            description="Drag and drop a PDF, DOCX, or image file. Optionally add a job description for match scoring.",
        )
        return
    
    if state == PageState.UPLOADED:
        empty_state(
            icon=":material/hourglass_empty:",
            title="Ready to Screen",
            description="Uploaded resume is ready. Add a job description (optional) and click Screen Resume.",
        )
        return
    
    if state == PageState.PROCESSING:
        # Launch the background thread if it hasn't started yet
        if not st.session_state.get("_single_processing_thread_obj"):
            uploaded = st.session_state.get(UPLOADED_KEY)
            jd       = st.session_state.get(JD_KEY, "")
            if uploaded:
                _run_processing_pipeline(uploaded, jd)
        # Single fragment: drains queue + renders live progress bar (run_every=500ms)
        _render_single_progress_panel()
        return

    
    if state == PageState.ERROR:
        _render_error_state()
        return
    
    # State == COMPLETE
    result = get_single_result()
    if not result:
        empty_state(
            icon=":material/error:",
            title="No Results",
            description="Processing completed but no results found. Please try again.",
        )
        return
    
    # Full Candidate Intelligence Panel
    _render_candidate_header(result)

    # Quick info stat tiles
    st.space("small")
    _render_quick_info_row(result)

    st.divider()
    _render_skills_section(result)

    st.divider()
    _render_jd_match_section(result, st.session_state.get(JD_KEY, ""))

    st.divider()
    _render_timeline_and_education(result)

    st.divider()
    _render_ai_explanation(result)

    st.divider()
    _render_advanced_details(result)


# ─── Main Page ────────────────────────────────────────────────────────────────

def main() -> None:
    _init_page_state()

    _, _, _, backend_ok = load_backend()

    # Header
    col1, col2 = st.columns([4, 1])
    with col1:
        st.title("Candidate Screening", icon=":material/person_search:")
        st.caption("Analyze a resume, identify the candidate's profile, and compare with a target role.")
    with col2:
        if backend_ok:
            ch_badge("Model Ready", variant="matched", icon="check_circle", dot=True)
        else:
            ch_badge("Model Unavailable", variant="missing", icon="error", dot=True)

    st.divider()

    # Two-column layout (38% left, 62% right)
    left, right = st.columns([0.38, 0.62], gap="large")

    with left:
        render_input_panel()

    with right:
        _render_results_panel()

# --- Entry Point ---
# Streamlit runs pages as modules (not __main__) so call main() unconditionally.
main()
