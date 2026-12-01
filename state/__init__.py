# state/__init__.py
"""SmartScreen AI state management package."""

from state.session import (
    SessionKeys,
    init_session_state,
    clear_page_state,
    clear_all_state,
    sync_query_params,
    load_from_query_params,
    get_single_result,
    set_single_result,
    get_batch_results,
    set_batch_results,
    get_batch_sort,
    set_batch_sort,
    get_batch_filters,
    set_batch_filters,
    get_dashboard_date_range,
    set_dashboard_date_range,
)

__all__ = [
    "SessionKeys",
    "init_session_state",
    "clear_page_state",
    "clear_all_state",
    "sync_query_params",
    "load_from_query_params",
    "get_single_result",
    "set_single_result",
    "get_batch_results",
    "set_batch_results",
    "get_batch_sort",
    "set_batch_sort",
    "get_batch_filters",
    "set_batch_filters",
    "get_dashboard_date_range",
    "set_dashboard_date_range",
]
