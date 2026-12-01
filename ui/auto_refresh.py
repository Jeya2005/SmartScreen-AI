# ui/auto_refresh.py
"""Auto-refresh component for live dashboard updates using fragment polling."""

from __future__ import annotations

import streamlit as st
from typing import Callable, Optional
from datetime import datetime


def auto_refresh(
    interval_seconds: int = 5,
    key: str = "auto_refresh",
    enabled: bool = True,
    on_refresh: Optional[Callable] = None,
) -> bool:
    """Auto-refresh component that triggers rerun at specified interval.

    This uses timestamp-based checking instead of time.sleep to avoid blocking.
    
    Args:
        interval_seconds: Refresh interval in seconds
        key: Unique key for this auto-refresh instance
        enabled: Whether auto-refresh is enabled
        on_refresh: Optional callback when refresh occurs

    Returns:
        True if a refresh was triggered
    """
    if not enabled:
        return False

    # Store last refresh time in session state
    last_refresh_key = f"{key}_last_refresh"
    if last_refresh_key not in st.session_state:
        st.session_state[last_refresh_key] = datetime.now().timestamp()

    # Check if it's time to refresh
    now = datetime.now().timestamp()
    elapsed = now - st.session_state[last_refresh_key]

    if elapsed >= interval_seconds:
        st.session_state[last_refresh_key] = now
        if on_refresh:
            on_refresh()
        # Trigger rerun - use st.rerun with scope fragment if in fragment
        try:
            st.rerun(scope="fragment")
        except Exception:
            st.rerun()
        return True

    return False


def auto_refresh_controls(
    key: str = "auto_refresh",
    default_interval: int = 5,
    intervals: Optional[list[int]] = None,
) -> tuple[bool, int]:
    """Render auto-refresh controls in sidebar or header.

    Returns:
        Tuple of (enabled, interval_seconds)
    """
    if intervals is None:
        intervals = [5, 15, 30, 60]

    enabled_key = f"{key}_enabled"
    interval_key = f"{key}_interval"

    if enabled_key not in st.session_state:
        st.session_state[enabled_key] = False
    if interval_key not in st.session_state:
        st.session_state[interval_key] = default_interval

    col1, col2 = st.columns([1, 2])
    with col1:
        enabled = st.toggle(
            "Auto-refresh",
            value=st.session_state[enabled_key],
            key=f"{key}_toggle",
            help="Automatically refresh dashboard data",
        )
        st.session_state[enabled_key] = enabled

    with col2:
        interval = st.selectbox(
            "Interval",
            options=intervals,
            index=intervals.index(st.session_state[interval_key]) if st.session_state[interval_key] in intervals else 0,
            key=f"{key}_select",
            format_func=lambda x: f"{x}s",
            disabled=not enabled,
            label_visibility="collapsed",
        )
        st.session_state[interval_key] = interval

    return enabled, interval


def live_indicator(
    is_live: bool = True,
    last_update: Optional[datetime] = None,
) -> None:
    """Render a live indicator badge."""
    if is_live:
        status = "🔴 LIVE"
        color = "red"
    else:
        status = "⚪ PAUSED"
        color = "gray"

    text = status
    if last_update:
        text += f" · Updated {last_update.strftime('%H:%M:%S')}"

    st.badge(text, color=color, icon=":material/fiber_manual_record:" if is_live else ":material/pause_circle:")