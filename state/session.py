# state/session.py
"""Session state initialization and management for SmartScreen AI."""

from __future__ import annotations

import time
from datetime import datetime, timedelta

import streamlit as st


# ─── Session State Keys ────────────────────────────────────────────────────────

class SessionKeys:
    """Namespaced session state keys to avoid collisions."""

    # Single Resume page
    SINGLE_RESULT = "single_result"
    SINGLE_JD = "single_jd"
    SINGLE_UPLOADED = "single_uploaded"
    SINGLE_PROCESSING = "single_processing"
    SINGLE_ERROR = "single_error"
    SINGLE_PROCESSING_MSG = "single_processing_msg"
    SINGLE_PROCESSING_THREAD = "single_processing_thread"
    SINGLE_PROCESSING_STAGE = "single_processing_stage"
    SINGLE_PROCESSING_PROGRESS = "single_processing_progress"
    SINGLE_CANCEL_REQUESTED = "single_cancel_requested"

    # Batch Screening page
    BATCH_RESULTS = "batch_results"
    BATCH_JD = "batch_jd"
    BATCH_MODE = "batch_mode"
    BATCH_JD_MODE = "batch_jd_mode"
    BATCH_SORT = "batch_sort"
    BATCH_FILTERS = "batch_filters"
    BATCH_PROCESSING_LOCK = "batch_processing_lock"

    # Dashboard page
    DASHBOARD_DATE_RANGE = "dashboard_date_range"
    DASHBOARD_HISTORY = "dashboard_history"

    # Global
    MODEL_RELOADED = "model_reloaded"
    LAST_REFRESH = "last_refresh"

    # TTL metadata keys
    _TTL_PREFIX = "_ttl_"
    _ACCESS_PREFIX = "_access_"


# ─── TTL Configuration ────────────────────────────────────────────────────────

# Default TTL in seconds (24 hours)
DEFAULT_TTL_SECONDS = 86400

# Page-specific TTLs
PAGE_TTLS = {
    "single": DEFAULT_TTL_SECONDS,
    "batch": DEFAULT_TTL_SECONDS,
    "dashboard": DEFAULT_TTL_SECONDS,
}


# ─── Initialization ────────────────────────────────────────────────────────────

def init_session_state() -> None:
    """Initialize all session state keys with defaults."""
    defaults = {
        SessionKeys.SINGLE_RESULT: None,
        SessionKeys.SINGLE_JD: "",
        SessionKeys.SINGLE_UPLOADED: None,
        SessionKeys.SINGLE_PROCESSING: False,
        SessionKeys.SINGLE_ERROR: None,
        SessionKeys.SINGLE_PROCESSING_MSG: "",
        SessionKeys.SINGLE_PROCESSING_THREAD: None,
        SessionKeys.SINGLE_PROCESSING_STAGE: 0,
        SessionKeys.SINGLE_PROCESSING_PROGRESS: 0,
        SessionKeys.SINGLE_CANCEL_REQUESTED: False,
        SessionKeys.BATCH_RESULTS: [],
        SessionKeys.BATCH_JD: "",
        SessionKeys.BATCH_MODE: "Multiple files",
        SessionKeys.BATCH_JD_MODE: False,
        SessionKeys.BATCH_SORT: "JD Match",
        SessionKeys.BATCH_FILTERS: {},
        SessionKeys.BATCH_PROCESSING_LOCK: False,
        SessionKeys.DASHBOARD_DATE_RANGE: None,
        SessionKeys.DASHBOARD_HISTORY: [],
        SessionKeys.MODEL_RELOADED: False,
        SessionKeys.LAST_REFRESH: None,
    }

    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


def clear_page_state(page: str) -> None:
    """Clear session state for a specific page.

    Args:
        page: "single" | "batch" | "dashboard"
    """
    prefixes = {
        "single": "single_",
        "batch": "batch_",
        "dashboard": "dashboard_",
    }
    prefix = prefixes.get(page, "")
    keys_to_clear = [k for k in st.session_state if k.startswith(prefix)]
    for k in keys_to_clear:
        del st.session_state[k]


def clear_all_state() -> None:
    """Clear all session state (use with caution)."""
    st.session_state.clear()


# ─── TTL Management ────────────────────────────────────────────────────────────

def _ttl_key(key: str) -> str:
    """Get TTL metadata key for a session state key."""
    return f"{SessionKeys._TTL_PREFIX}{key}"


def _access_key(key: str) -> str:
    """Get access time metadata key for a session state key."""
    return f"{SessionKeys._ACCESS_PREFIX}{key}"


def set_with_ttl(key: str, value, ttl_seconds: int = None, page: str = None) -> None:
    """Set a session state value with TTL.

    Args:
        key: Session state key
        value: Value to store
        ttl_seconds: TTL in seconds (uses page default if not specified)
        page: Page name for page-specific TTL
    """
    st.session_state[key] = value
    
    # Set TTL
    if ttl_seconds is None and page:
        ttl_seconds = PAGE_TTLS.get(page, DEFAULT_TTL_SECONDS)
    elif ttl_seconds is None:
        ttl_seconds = DEFAULT_TTL_SECONDS
    
    st.session_state[_ttl_key(key)] = time.time() + ttl_seconds
    
    # Track access time for LRU eviction
    st.session_state[_access_key(key)] = time.time()


def get_with_ttl(key: str, default=None):
    """Get a session state value, checking TTL.

    Returns default if key doesn't exist or has expired.
    """
    # Check TTL
    ttl_key = _ttl_key(key)
    if ttl_key in st.session_state:
        if time.time() > st.session_state[ttl_key]:
            # Expired - clean up
            _cleanup_key(key)
            return default

    # Update access time
    st.session_state[_access_key(key)] = time.time()
    
    return st.session_state.get(key, default)


def _cleanup_key(key: str) -> None:
    """Remove a key and its metadata from session state."""
    for prefix in [SessionKeys._TTL_PREFIX, SessionKeys._ACCESS_PREFIX]:
        meta_key = f"{prefix}{key}"
        if meta_key in st.session_state:
            del st.session_state[meta_key]
    if key in st.session_state:
        del st.session_state[key]


def cleanup_expired_ttl() -> int:
    """Remove all expired session state entries.
    
    Returns:
        Number of entries cleaned up.
    """
    now = time.time()
    cleaned = 0
    
    # Find expired TTL keys
    expired_keys = []
    for key in list(st.session_state.keys()):
        if key.startswith(SessionKeys._TTL_PREFIX):
            actual_key = key[len(SessionKeys._TTL_PREFIX):]
            if st.session_state[key] < now:
                expired_keys.append(actual_key)
    
    # Clean up expired keys
    for key in expired_keys:
        _cleanup_key(key)
        cleaned += 1
    
    return cleaned


def cleanup_old_entries(max_age_seconds: int = DEFAULT_TTL_SECONDS * 7) -> int:
    """Remove entries older than max_age_seconds based on access time.
    
    Useful for LRU-style cleanup of old session data.
    
    Returns:
        Number of entries cleaned up.
    """
    now = time.time()
    cutoff = now - max_age_seconds
    cleaned = 0
    
    old_keys = []
    for key in list(st.session_state.keys()):
        if key.startswith(SessionKeys._ACCESS_PREFIX):
            actual_key = key[len(SessionKeys._ACCESS_PREFIX):]
            if st.session_state[key] < cutoff:
                # Check if this key has a TTL that hasn't expired yet
                ttl_key = _ttl_key(actual_key)
                if ttl_key not in st.session_state or st.session_state[ttl_key] < now:
                    old_keys.append(actual_key)
    
    for key in old_keys:
        _cleanup_key(key)
        cleaned += 1
    
    return cleaned


# ─── Query Parameter Syncing ───────────────────────────────────────────────────

def sync_query_params() -> None:
    """Sync relevant session state to query params for shareable URLs."""
    params = {}

    # Dashboard date range
    if st.session_state.get(SessionKeys.DASHBOARD_DATE_RANGE):
        dr = st.session_state[SessionKeys.DASHBOARD_DATE_RANGE]
        if isinstance(dr, (list, tuple)) and len(dr) == 2:
            params["dr"] = f"{dr[0]},{dr[1]}"

    # Batch sort/filter
    if st.session_state.get(SessionKeys.BATCH_SORT):
        params["sort"] = st.session_state[SessionKeys.BATCH_SORT]

    filters = st.session_state.get(SessionKeys.BATCH_FILTERS, {})
    if filters:
        import json
        params["filters"] = json.dumps(filters)

    if params:
        st.query_params.update(params)


def load_from_query_params() -> None:
    """Load state from query params on initial load."""
    # Dashboard date range
    if "dr" in st.query_params:
        try:
            start, end = st.query_params["dr"].split(",")
            st.session_state[SessionKeys.DASHBOARD_DATE_RANGE] = [start, end]
        except Exception:
            pass

    # Batch sort
    if "sort" in st.query_params:
        st.session_state[SessionKeys.BATCH_SORT] = st.query_params["sort"]

    # Batch filters
    if "filters" in st.query_params:
        try:
            import json
            st.session_state[SessionKeys.BATCH_FILTERS] = json.loads(st.query_params["filters"])
        except Exception:
            pass


# ─── Convenience Accessors ─────────────────────────────────────────────────────

def get_single_result() -> dict | None:
    return get_with_ttl(SessionKeys.SINGLE_RESULT)


def set_single_result(result: dict | None, jd: str = "") -> None:
    set_with_ttl(SessionKeys.SINGLE_RESULT, result, page="single")
    set_with_ttl(SessionKeys.SINGLE_JD, jd, page="single")


def get_batch_results() -> list:
    return get_with_ttl(SessionKeys.BATCH_RESULTS, [])


def set_batch_results(results: list, jd: str = "", jd_mode: bool = False) -> None:
    set_with_ttl(SessionKeys.BATCH_RESULTS, results, page="batch")
    set_with_ttl(SessionKeys.BATCH_JD, jd, page="batch")
    set_with_ttl(SessionKeys.BATCH_JD_MODE, jd_mode, page="batch")


def get_batch_sort() -> str:
    return get_with_ttl(SessionKeys.BATCH_SORT, "JD Match")


def set_batch_sort(sort_key: str) -> None:
    set_with_ttl(SessionKeys.BATCH_SORT, sort_key, page="batch")


def get_batch_filters() -> dict:
    return get_with_ttl(SessionKeys.BATCH_FILTERS, {})


def set_batch_filters(filters: dict) -> None:
    set_with_ttl(SessionKeys.BATCH_FILTERS, filters, page="batch")


def get_batch_processing_lock() -> bool:
    return get_with_ttl(SessionKeys.BATCH_PROCESSING_LOCK, False)


def set_batch_processing_lock(locked: bool) -> None:
    set_with_ttl(SessionKeys.BATCH_PROCESSING_LOCK, locked, page="batch")


def get_dashboard_date_range():
    return get_with_ttl(SessionKeys.DASHBOARD_DATE_RANGE)


def set_dashboard_date_range(date_range) -> None:
    set_with_ttl(SessionKeys.DASHBOARD_DATE_RANGE, date_range, page="dashboard")