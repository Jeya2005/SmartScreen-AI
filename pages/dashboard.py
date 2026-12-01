# pages/dashboard.py
"""Analytics Dashboard Page for SmartScreen AI — Redesigned."""

from __future__ import annotations

import json
import time
from collections import Counter
from datetime import date, timedelta, datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from ui.theme import CHART_CATEGORICAL

from ui import (
    metric_card,
    kpi_strip,
    section_header,
    empty_state,
    card_container,
    status_indicator,
    toast_success,
    toast_error,
    toast_info,
    daily_volume_chart,
    horizontal_bar_chart,
    histogram,
    confidence_distribution,
    divider,
    badge,
    live_indicator,
    auto_refresh_controls,
)
from services import load_model_meta, watch_history_file, watch_model_meta_file, check_file_changes
from state import (
    get_dashboard_date_range,
    set_dashboard_date_range,
    load_from_query_params,
    sync_query_params,
    SessionKeys,
)


# Page Config is set in streamlit_app.py (root) -- do NOT call set_page_config here


# ─── Custom CSS for Page Width ────────────────────────────────────────────────

st.html("""
<style>
/* Page max-width constraint */
.main .block-container {
    max-width: 1400px !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

/* KPI strip compact */
.kpi-compact .stMetric {
    padding: 0.5rem 0.75rem !important;
}
.kpi-compact .stMetric label {
    font-size: 0.7rem !important;
    font-weight: 600 !important;
}
.kpi-compact .stMetric [data-testid="stMetricValue"] {
    font-size: 1.1rem !important;
}

/* Model info card */
.model-info-card {
    background: var(--st-secondary-background-color, #1E2130);
    border: 1px solid var(--st-border-color, #334155);
    border-radius: 12px;
    padding: 1rem;
    margin-bottom: 1rem;
}

/* Chart card */
.chart-card {
    background: var(--st-secondary-background-color, #1E2130);
    border: 1px solid var(--st-border-color, #334155);
    border-radius: 12px;
    padding: 1rem;
}

/* Recent table styling */
[data-testid="stDataFrame"] tbody tr:hover {
    background: var(--st-surface-hover, #272A3A) !important;
}
</style>
""")


# ─── Data Loading ─────────────────────────────────────────────────────────────

@st.cache_data(ttl="15m", show_spinner=False)
def load_history() -> list[dict]:
    """Load screening history from JSON log."""
    hp = Path(__file__).parent.parent / "logs" / "screening_history.json"
    if hp.exists():
        try:
            return json.loads(hp.read_text())
        except Exception:
            pass
    return []


@st.cache_data(ttl="15m", show_spinner=False)
def load_model_meta() -> dict:
    """Load model training metadata."""
    mp = Path("models/artifacts/training_meta.json")
    if mp.exists():
        try:
            return json.loads(mp.read_text())
        except Exception:
            pass
    return {}


# ─── Session State for Live Updates ───────────────────────────────────────────

if "dashboard_last_update" not in st.session_state:
    st.session_state.dashboard_last_update = datetime.now()


# ─── Register Files for Watching ──────────────────────────────────────────────

def _mark_dashboard_updated() -> None:
    """Callback when history file changes - just mark as updated, no st.rerun."""
    st.cache_data.clear()
    st.session_state.dashboard_last_update = datetime.now()


def on_model_meta_change() -> None:
    """Callback when model metadata changes."""
    st.cache_data.clear()
    st.session_state.dashboard_last_update = datetime.now()


watch_history_file(_mark_dashboard_updated)
watch_model_meta_file(on_model_meta_change)


# ─── Helper: Compute Trend ────────────────────────────────────────────────────

def _compute_trend(current: float, previous: float) -> tuple[str, str]:
    """Compute trend indicator and percentage change."""
    if previous == 0:
        return "→", "0%"
    change = ((current - previous) / abs(previous)) * 100
    if change > 1:
        return "↑", f"+{change:.1f}%"
    elif change < -1:
        return "↓", f"{abs(change):.1f}%"
    return "→", f"{change:+.1f}%"


# ─── Fragment: Model Info (Main Area) ─────────────────────────────────────────

@st.fragment
def render_model_info_main(meta: dict) -> None:
    """Render model information as detailed cards in main area."""
    if not meta:
        return

    with card_container("Model Information", icon=":material/psychology:", variant="elevated"):
        # Row 1: Core metrics
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Best Model", meta.get('best_model', '—'))
        c2.metric("SBERT Model", meta.get('sbert_model', '—'))
        c3.metric("Accuracy", f"{meta.get('accuracy', 0)}%")
        c4.metric("Macro F1", f"{meta.get('macro_f1', 0)}%")

        # Row 2: Training details
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Categories", meta.get('num_classes', '—'))
        c5 = meta.get('train_samples', '—')
        c2.metric("Training Samples", f"{int(c5):,}" if isinstance(c5, (int, float)) else c5)
        c3.metric("Trained", str(meta.get('trained_at', ''))[:10])
        status = "🟢 Active" if True else "🔴 Unavailable"
        c4.metric("Status", status)


# ─── Fragment: Model Info (Sidebar) ───────────────────────────────────────────

@st.fragment
def render_model_info_sidebar(meta: dict) -> None:
    """Render compact model status in sidebar."""
    if not meta:
        return

    with st.sidebar:
        st.divider()
        st.markdown("**MODEL STATUS**")
        
        # Status indicator
        st.markdown("🟢 **Active**")
        
        # Core info
        st.caption(f"SBERT: {meta.get('sbert_model', '—')}")
        st.caption(f"Best Model: {meta.get('best_model', '—')}")
        st.caption(f"Accuracy: {meta.get('accuracy', '—')}%")
        st.caption(f"Macro F1: {meta.get('macro_f1', '—')}%")
        
        st.divider()
        
        # Training info
        st.caption(f"Categories: {meta.get('num_classes', '—')}")
        train_samples = meta.get('train_samples', '—')
        if isinstance(train_samples, (int, float)):
            st.caption(f"Training Samples: {int(train_samples):,}")
        else:
            st.caption(f"Training Samples: {train_samples}")
        
        trained_at = str(meta.get('trained_at', ''))[:10]
        if trained_at:
            st.caption(f"Last Trained: {trained_at}")
        
        st.divider()
        
        # Quick action
        if st.button("🔄 Reload Model", width='stretch', type="secondary"):
            from services import load_backend
            _, _, reload_artifacts, ok = load_backend()
            if ok and reload_artifacts:
                reload_artifacts()
                toast_success("Model reloaded successfully")
            else:
                toast_error("Failed to reload model")


# ─── Fragment: KPI Strip with Trends ──────────────────────────────────────────

@st.fragment
def render_kpi_strip(history: list, date_range: tuple | None) -> None:
    """Render KPI metrics as compact inline strip with sparklines and trends."""
    if not history:
        return

    # Filter by date range
    filtered = history
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_date = datetime.fromisoformat(start).date() if isinstance(start, str) else start
        end_date = datetime.fromisoformat(end).date() if isinstance(end, str) else end
        filtered = [
            e for e in history
            if start_date <= datetime.fromisoformat(e.get("ts", "")).date() <= end_date
        ]

    total = len(filtered)
    avg_conf = round(sum(e.get("confidence", 0) for e in filtered) / max(total, 1), 1)
    top_cat = Counter(e.get("category", "Unknown") for e in filtered).most_common(1)
    top_cat_name = top_cat[0][0] if top_cat else "—"
    ok = sum(1 for e in filtered if e.get("category") != "Parse Error")
    success_rate = round(ok / max(total, 1) * 100, 1)

    # Previous period for trend calculation
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_date = datetime.fromisoformat(start).date() if isinstance(start, str) else start
        end_date = datetime.fromisoformat(end).date() if isinstance(end, str) else end
        period_days = (end_date - start_date).days
        prev_start = start_date - timedelta(days=period_days)
        prev_end = start_date - timedelta(days=1)
        
        prev_filtered = [
            e for e in history
            if prev_start <= datetime.fromisoformat(e.get("ts", "")).date() <= prev_end
        ]
        
        prev_total = len(prev_filtered)
        prev_avg_conf = round(sum(e.get("confidence", 0) for e in prev_filtered) / max(prev_total, 1), 1) if prev_total else 0
        prev_ok = sum(1 for e in prev_filtered if e.get("category") != "Parse Error")
        prev_success_rate = round(prev_ok / max(prev_total, 1) * 100, 1) if prev_total else 0
    else:
        prev_total = prev_avg_conf = prev_success_rate = 0

    # Compute trends
    total_trend, total_pct = _compute_trend(total, prev_total)
    conf_trend, conf_pct = _compute_trend(avg_conf, prev_avg_conf)
    success_trend, success_pct = _compute_trend(success_rate, prev_success_rate)

    # Generate sparkline data (last 7 days)
    daily_counts = Counter(e.get("ts", "")[:10] for e in filtered)
    last_7_days = [(date.today() - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    daily_spark = [daily_counts.get(d, 0) for d in last_7_days]

    conf_vals = [e.get("confidence", 0) for e in filtered[-7:]] or [0] * 7
    jd_vals = [e.get("jd_match", 0) for e in filtered[-7:]] or [0] * 7

    kpi_strip([
        {
            "label": f"Total Screened {total_trend}",
            "value": f"{total} ({total_pct})",
            "chart_data": daily_spark,
            "chart_type": "bar",
            "border": False,
            "icon": ":material/analytics:",
            "size": "compact",
        },
        {
            "label": f"Avg Confidence {conf_trend}",
            "value": f"{avg_conf}% ({conf_pct})",
            "chart_data": conf_vals,
            "chart_type": "line",
            "border": False,
            "icon": ":material/trending_up:",
            "size": "compact",
        },
        {
            "label": f"Top Category",
            "value": f"{top_cat_name}",
            "chart_type": "bar",
            "border": False,
            "icon": ":material/leaderboard:",
            "size": "compact",
        },
        {
            "label": f"Success Rate {success_trend}",
            "value": f"{success_rate}% ({success_pct})",
            "chart_data": jd_vals,
            "chart_type": "line",
            "border": False,
            "icon": ":material/check_circle:",
            "size": "compact",
        },
    ], gap="small")


# ─── Fragment: Category Distribution (Primary) ────────────────────────────────

@st.fragment
def render_category_chart(history: list, date_range: tuple | None) -> None:
    """Render category distribution chart (primary - wider)."""
    if not history:
        return

    filtered = history
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_date = datetime.fromisoformat(start).date() if isinstance(start, str) else start
        end_date = datetime.fromisoformat(end).date() if isinstance(end, str) else end
        filtered = [
            e for e in history
            if start_date <= datetime.fromisoformat(e.get("ts", "")).date() <= end_date
        ]

    cc = Counter(e.get("category", "Unknown") for e in filtered)
    if not cc:
        return

    df = pd.DataFrame(cc.most_common(10), columns=["Category", "Count"])

    with card_container("Category Distribution", icon=":material/pie_chart:", variant="surface"):
        st.caption("Top 10 categories by screening volume")
        chart = horizontal_bar_chart(
            df, x="Count", y="Category",
            title="Top 10 Categories",
            x_title="Resumes",
            y_title=None,
            height=350,
        )
        st.altair_chart(chart, theme=None)


# ─── Fragment: Top Skills (Primary) ──────────────────────────────────────────

@st.fragment
def render_skills_chart(history: list, date_range: tuple | None) -> None:
    """Render top skills chart grouped by category (primary - wider)."""
    if not history:
        return

    filtered = history
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_date = datetime.fromisoformat(start).date() if isinstance(start, str) else start
        end_date = datetime.fromisoformat(end).date() if isinstance(end, str) else end
        filtered = [
            e for e in history
            if start_date <= datetime.fromisoformat(e.get("ts", "")).date() <= end_date
        ]

    # Group skills by category (handle both dict and list formats)
    skill_categories = {}
    for e in filtered:
        skills = e.get("skills", [])
        if isinstance(skills, dict):
            # Category -> list format
            for cat, skills_list in skills.items():
                if cat not in skill_categories:
                    skill_categories[cat] = Counter()
                skill_categories[cat].update(skills_list)
        elif isinstance(skills, list):
            # Flat list format - group under "General"
            if "General" not in skill_categories:
                skill_categories["General"] = Counter()
            skill_categories["General"].update(skills)
    
    if not skill_categories:
        with card_container("Top Skills", icon=":material/psychology:", variant="surface"):
            st.caption("No skill data available")
        return

    # Flatten for chart but keep category info for coloring
    all_skills = []
    for cat, skills in skill_categories.items():
        for skill, count in skills.items():
            all_skills.append({"Skill": skill, "Count": count, "Category": cat})
    
    df = pd.DataFrame(all_skills).sort_values("Count", ascending=False).head(15)

    with card_container("Top Detected Skills", icon=":material/psychology:", variant="surface"):
        st.caption("Most frequently detected skills across screenings")
        chart = horizontal_bar_chart(
            df, x="Count", y="Skill",
            color="Category",
            title="Top 15 Skills by Category",
            x_title="Occurrences",
            height=350,
        )
        st.altair_chart(chart, theme=None)


# ─── Fragment: Confidence Distribution (Secondary) ────────────────────────────

@st.fragment
def render_confidence_chart(history: list, date_range: tuple | None) -> None:
    """Render confidence distribution histogram with threshold line."""
    if not history:
        return

    filtered = history
    if date_range and len(date_range) == 2:
        start, end = date_range
        start_date = datetime.fromisoformat(start).date() if isinstance(start, str) else start
        end_date = datetime.fromisoformat(end).date() if isinstance(end, str) else end
        filtered = [
            e for e in history
            if start_date <= datetime.fromisoformat(e.get("ts", "")).date() <= end_date
        ]

    with card_container("Confidence Distribution", icon=":material/bar_chart:", variant="surface"):
        st.caption("Screening confidence score distribution · Threshold: 60%")
        chart = confidence_distribution(
            pd.DataFrame(filtered),
            value_col="confidence",
            title="Confidence Score Buckets",
            height=300,
            threshold=60,
        )
        st.altair_chart(chart, theme=None)


# ─── Fragment: Daily Volume (Secondary) ──────────────────────────────────────

@st.fragment
def render_volume_chart(history: list) -> None:
    """Render daily volume time series with moving average."""
    if not history:
        return

    dc = Counter(e.get("ts", "")[:10] for e in history)
    days = sorted(dc)[-30:]  # Last 30 days
    if not days:
        with card_container("Daily Volume", icon=":material/timeline:", variant="surface"):
            st.caption("Not enough data")
        return

    df = pd.DataFrame({"date": days, "count": [dc[d] for d in days]})
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    df["ma7"] = df["count"].rolling(7, min_periods=1).mean()

    with card_container("Daily Volume (30 days)", icon=":material/timeline:", variant="surface"):
        st.caption("Screening volume over the last 30 days · Dashed line = 7-day moving average")
        # Line + area + MA
        line = alt.Chart(df).mark_line(
            color=CHART_CATEGORICAL[0], strokeWidth=2, interpolate="monotone"
        ).encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(grid=True, format="%b %d")),
            y=alt.Y("count:Q", title="Resumes", axis=alt.Axis(grid=True)),
            tooltip=[alt.Tooltip("date:T", title="Date", format="%Y-%m-%d"), alt.Tooltip("count:Q", title="Resumes")]
        )
        area = alt.Chart(df).mark_area(
            color=CHART_CATEGORICAL[0], opacity=0.15, interpolate="monotone"
        ).encode(x="date:T", y="count:Q")
        ma_line = alt.Chart(df).mark_line(
            color='#FBBF24', strokeWidth=2, strokeDash=[4, 4], interpolate="monotone"
        ).encode(x="date:T", y="ma7:Q")
        chart = (area + line + ma_line).properties(height=300)
        st.altair_chart(chart, theme=None)


# ─── Fragment: Recent Screenings Table ──────────────────────────────────────

@st.fragment
def render_recent_table(history: list) -> None:
    """Render recent screenings table with search, filters, and status badges."""
    if not history:
        return

    # Search
    search_term = st.text_input(
        "Search",
        placeholder="🔍 Search screenings...",
        key="dashboard_search",
        label_visibility="collapsed",
    ).lower()

    recent = list(reversed(history[-100:]))  # Last 100
    
    if search_term:
        recent = [
            e for e in recent
            if search_term in e.get("filename", "").lower()
            or search_term in e.get("category", "").lower()
        ]

    df = pd.DataFrame([{
        "Time": e.get("ts", "")[:16].replace("T", " "),
        "File": e.get("filename", "—"),
        "Category": e.get("category", "—"),
        "Confidence": e.get("confidence", 0),
        "JD Match": e.get("jd_match", 0),
        "Status": "OK" if e.get("category") != "Parse Error" else "Error",
    } for e in recent])

    with card_container("Recent Screenings", icon=":material/history:", variant="surface"):
        event = st.dataframe(
            df,
            column_config={
                "Time": st.column_config.TextColumn("Time", width="small"),
                "File": st.column_config.TextColumn("File", width="medium"),
                "Category": st.column_config.TextColumn("Category", width="medium"),
                "Confidence": st.column_config.ProgressColumn(
                    "Confidence", min_value=0, max_value=100, format="%.1f%%", width="small"
                ),
                "JD Match": st.column_config.ProgressColumn(
                    "JD Match", min_value=0, max_value=100, format="%d", width="small"
                ),
                "Status": st.column_config.TextColumn("Status", width="small"),
            },
            hide_index=True,
            height=450,
            width='stretch',
            on_select="rerun",
            selection_mode="single-row",
        )

        if event and event.selection.rows:
            idx = event.selection.rows[0]
            row = recent[idx]
            show_history_detail(row)


@st.dialog("Screening Detail")
def show_history_detail(row: dict) -> None:
    """Show detail for a history entry."""
    st.subheader(row.get("filename", row.get("File", "Unknown")), icon=":material/description:")
    col1, col2, col3 = st.columns(3)
    with col1:
        metric_card("Category", row.get("category", row.get("Category", "—")))
    with col2:
        metric_card("Confidence", f"{row.get('confidence', row.get('Confidence', 0)):.1f}%")
    with col3:
        metric_card("JD Match", f"{row.get('jd_match', row.get('JD Match', 0))}%")

    st.caption(f"Screened: {row.get('ts', row.get('Time', '—'))}")
    if row.get("status", row.get("Status")) == "Error":
        st.error("Parse Error")


# ─── Fragment: Live Controls ─────────────────────────────────────────────────

@st.fragment
def render_live_controls() -> tuple[bool, int]:
    """Render live dashboard controls."""
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="medium"):
        col1, col2 = st.columns([3, 1])
        with col1:
            live_indicator(
                is_live=st.session_state.get("dashboard_auto_refresh_enabled", False),
                last_update=st.session_state.dashboard_last_update,
            )
        with col2:
            enabled, interval = auto_refresh_controls(
                key="dashboard",
                default_interval=5,
                intervals=[5, 10, 15, 30, 60],
            )
            st.session_state.dashboard_auto_refresh_enabled = enabled

    # Trigger auto-refresh if enabled
    if enabled:
        _auto_refresh_timer()

    return enabled, interval


@st.fragment(run_every="5s")
def _auto_refresh_timer() -> None:
    """Periodic timer for live dashboard refresh.

    Mounted only while auto-refresh is enabled. Ticks every 5 seconds;
    when the user-selected interval has elapsed, it refreshes the data
    caches and triggers a full rerun so KPIs, charts, and the
    recent-screenings table re-render with fresh history.
    """
    interval = st.session_state.get("dashboard_interval", 5)
    now = time.time()
    if now - st.session_state.get("dashboard_last_auto_refresh", 0.0) >= interval:
        st.session_state["dashboard_last_auto_refresh"] = now
        check_file_changes()
        st.cache_data.clear()
        st.session_state.dashboard_last_update = datetime.now()
        st.rerun()


# ─── Main Page ────────────────────────────────────────────────────────────────

def main() -> None:
    # Load from query params on first load
    load_from_query_params()

    history = load_history()
    meta = load_model_meta()

    # ─── Render Model Info in Sidebar ────────────────────────────────────────
    render_model_info_sidebar(meta)

    # ─── Custom CSS for Page Width ────────────────────────────────────────────

    st.html("""
    <style>
    /* Page max-width constraint */
    .main .block-container {
        max-width: 1400px !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    </style>
    """)

    # ─── Hero Header ──────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        st.title("SmartScreen Analytics", icon=":material/analytics:")
        st.caption("Live screening analytics, category trends, and model performance")
    with col2:
        date_range = st.date_input(
            "Date Range",
            value=get_dashboard_date_range() or (date.today() - timedelta(days=30), date.today()),
            key="dashboard_dr",
            help="Filter all charts by date range",
        )
        if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
            set_dashboard_date_range([str(date_range[0]), str(date_range[1])])
    with col3:
        if st.button(":material/refresh:", help="Refresh data now", type="secondary", width='stretch'):
            st.cache_data.clear()
            st.session_state.dashboard_last_update = datetime.now()
            toast_info("Data refreshed")
            st.rerun()

    # ─── Live Controls ────────────────────────────────────────────────────────
    render_live_controls()
    st.divider()

    # ─── Model Info Section (Main Area) ────────────────────────────────────────
    render_model_info_main(meta)

    st.space("large")

    # ─── Empty State ──────────────────────────────────────────────────────────
    if not history:
        empty_state(
            icon=":material/analytics:",
            title="No Screening History",
            description="Screen some resumes — results will appear here automatically.",
            action_label="Go to Screening",
            action_callback=lambda: st.switch_page("pages/single_resume.py"),
            action_type="primary",
        )
        return

    # ─── KPI Strip with Trends ────────────────────────────────────────────────
    dr = get_dashboard_date_range()
    render_kpi_strip(history, dr)

    st.space("large")

    # ─── Charts Row 1: Primary Analytics (Wider) ──────────────────────────────
    c1, c2 = st.columns([1.3, 1], gap="large")
    with c1:
        render_category_chart(history, dr)
    with c2:
        render_skills_chart(history, dr)

    st.space("large")

    # ─── Charts Row 2: Secondary Analytics (Narrower) ─────────────────────────
    c3, c4 = st.columns([1, 1], gap="large")
    with c3:
        render_confidence_chart(history, dr)
    with c4:
        render_volume_chart(history)

    st.space("large")

    # ─── Recent Screenings ────────────────────────────────────────────────────
    render_recent_table(history)

    # ─── Sync query params ────────────────────────────────────────────────────
    sync_query_params()

# --- Entry Point ---
# Streamlit runs pages as modules (not __main__) so call main() unconditionally.
main()
