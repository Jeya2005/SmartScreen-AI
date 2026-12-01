# ui/components.py
"""Reusable UI components for SmartScreen AI.

All components use the design system tokens from ui.theme.
"""

from __future__ import annotations

import contextlib
import html
from typing import Any, Callable, Literal, Optional
from datetime import datetime

import pandas as pd
import streamlit as st

from ui.theme import (
    get_semantic_color,
    get_status_chart_color,
    get_theme,
    spacing,
    radius,
    shadow,
    typography,
    transition,
    MATCHED_BG, MATCHED_TEXT,
    MISSING_BG, MISSING_TEXT,
    CATEGORY_BG, CATEGORY_TEXT,
    WARNING_BG, WARNING_TEXT,
    INFO_BG, INFO_TEXT,
    NEUTRAL_BG, NEUTRAL_TEXT,
    MUTED_BG, MUTED_TEXT,
)


# =============================================================================
# INTERNAL HELPERS
# =============================================================================

def _apply_card_style(
    variant: Literal["surface", "elevated", "outlined"] = "surface",
    padding: str = "md",
    **kwargs,
) -> Any:
    """Create a styled container based on card variant."""
    theme = get_theme()
    
    if variant == "elevated":
        container = st.container(border=True, **kwargs)
        # Add subtle shadow via markdown (Streamlit containers don't support shadow directly)
        return container
    elif variant == "outlined":
        return st.container(border=True, **kwargs)
    else:  # surface
        return st.container(border=True, **kwargs)


def _get_padding_px(key: str) -> int:
    """Convert spacing key to pixels."""
    return spacing(key)


# =============================================================================
# CARD CONTAINERS
# =============================================================================

@contextlib.contextmanager
def card_container(
    title: str | None = None,
    icon: str | None = None,
    variant: Literal["surface", "elevated", "outlined"] = "surface",
    padding: str = "medium",
    **kwargs,
):
    """Context manager for a styled card container.
    
    Args:
        title: Optional card title
        icon: Optional Material Symbols icon
        variant: "surface" (default), "elevated", or "outlined"
        padding: Spacing key (xs, sm, md, lg, xl)
        **kwargs: Additional st.container args
    """
    container = st.container(border=(variant != "none"), **kwargs)
    with container:
        if title:
            if icon:
                st.subheader(title, icon=icon)
            else:
                st.subheader(title)
            if padding:
                st.space(padding)
        yield container


@contextlib.contextmanager
def section_container(
    title: str,
    icon: str | None = None,
    action_label: str | None = None,
    action_callback: Callable | None = None,
    action_type: Literal["primary", "secondary", "ghost"] = "secondary",
    help_text: str | None = None,
    padding: str = "medium",
):
    """A section with header and content area."""
    with st.container(border=False):
        # Header row
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
            if icon:
                st.subheader(title, icon=icon)
            else:
                st.subheader(title)
            if action_label and action_callback:
                _render_action_button(action_label, action_callback, action_type, help_text)
        
        if padding:
            st.space(padding)
        yield


def _render_action_button(label: str, callback: Callable, type_: str, help_text: str | None):
    """Render an action button with proper styling."""
    if type_ == "primary":
        st.button(label, type="primary", on_click=callback, help=help_text, width='content')
    elif type_ == "secondary":
        st.button(label, type="secondary", on_click=callback, help=help_text, width='content')
    else:  # ghost
        st.button(label, on_click=callback, help=help_text, width='content')


# =============================================================================
# METRIC & KPI COMPONENTS
# =============================================================================

def metric_card(
    label: str,
    value: str | int | float,
    delta: str | int | float | None = None,
    delta_color: Literal["normal", "inverse", "off"] = "normal",
    chart_data: list | None = None,
    chart_type: Literal["line", "bar"] = "line",
    border: bool = True,
    help_text: str | None = None,
    icon: str | None = None,
    size: Literal["default", "compact"] = "default",
) -> None:
    """Render a metric card with optional sparkline.
    
    Args:
        label: Metric label
        value: Primary value (formatted as string)
        delta: Optional delta value with sign
        delta_color: "normal" (green up), "inverse" (red up), "off"
        chart_data: List of values for sparkline
        chart_type: "line" or "bar"
        border: Show card border
        help_text: Tooltip text
        icon: Material Symbols icon name
        size: "default" or "compact" (smaller typography)
    """
    kwargs = {
        "label": label,
        "value": value,
        "border": border,
    }
    if delta is not None:
        kwargs["delta"] = delta
        kwargs["delta_color"] = delta_color
    if chart_data is not None:
        kwargs["chart_data"] = chart_data
        kwargs["chart_type"] = chart_type
    if help_text:
        kwargs["help"] = help_text
    if icon:
        kwargs["icon"] = icon
    
    if size == "compact":
        # Use smaller metric display
        with st.container(border=border):
            st.caption(label)
            st.markdown(f"## {value}")
            if delta is not None:
                color = "green" if (delta_color == "normal" and float(str(delta).replace('%','').replace('+','')) > 0) or (delta_color == "inverse" and float(str(delta).replace('%','').replace('+','')) < 0) else "red"
                st.caption(f":{color}[{delta}]")
    else:
        st.metric(**kwargs)


def kpi_strip(metrics: list[dict], gap: str = "small") -> None:
    """Render a compact horizontal strip of KPI metrics (borderless).
    
    Args:
        metrics: List of dicts with keys matching metric_card params
        gap: Spacing between cards
    """
    with st.container(horizontal=True, horizontal_alignment="distribute", gap=gap):
        for m in metrics:
            m_copy = m.copy()
            m_copy.setdefault("border", False)
            m_copy.setdefault("size", "compact")
            metric_card(**m_copy)


def kpi_row(metrics: list[dict], gap: str = "medium") -> None:
    """Render a horizontal row of KPI metric cards (with borders).
    
    Args:
        metrics: List of dicts with keys matching metric_card params
        gap: Spacing between cards
    """
    with st.container(horizontal=True, horizontal_alignment="distribute", gap=gap):
        for m in metrics:
            m_copy = m.copy()
            m_copy.setdefault("border", True)
            metric_card(**m_copy)


# =============================================================================
# BADGE & CHIP COMPONENTS
# =============================================================================

def badge(
    text: str,
    variant: Literal["matched", "missing", "category", "warning", "info", "neutral", "muted"] = "neutral",
    icon: str | None = None,
    size: Literal["sm", "md", "lg"] = "md",
    dot: bool = False,
    dot_color: str | None = None,
) -> None:
    """Unified badge component for status, categories, and chips.
    
    Args:
        text: Badge text
        variant: Semantic variant
        icon: Material Symbols icon name
        size: "sm", "md", "lg"
        dot: Show status dot instead of icon
        dot_color: Custom dot color (overrides variant)
    """
    color_map = {
        "matched": "green",
        "missing": "red",
        "category": "blue",
        "warning": "orange",
        "info": "violet",
        "neutral": "gray",
        "muted": "gray",
    }
    color = color_map.get(variant, "gray")
    
    if dot:
        st.badge(text, icon=":material/fiber_manual_record:", color=dot_color or color)
    else:
        st.badge(text, icon=icon, color=color)


def skill_chip(
    skill: str,
    variant: Literal["category", "matched", "missing", "neutral"] = "category",
    key: str | None = None,
    size: Literal["sm", "md"] = "md",
) -> None:
    """Render a skill chip with semantic styling."""
    color_map = {
        "category": "blue",
        "matched": "green",
        "missing": "red",
        "neutral": "gray",
    }
    st.badge(skill, color=color_map.get(variant, "gray"))


def skill_chip_group(
    skills: dict[str, list[str]],
    variant: Literal["category", "matched", "missing"] = "category",
    max_per_category: int = 12,
    label: str | None = None,
    compact: bool = False,
) -> None:
    """Render a categorized group of skill chips."""
    if label:
        st.markdown(f"**{label}**")
    
    for category, skill_list in skills.items():
        if not skill_list:
            continue
        if not compact:
            st.caption(category.replace("_", " ").title())
        cols = st.columns(min(len(skill_list[:max_per_category]), 4), gap="small")
        for i, skill in enumerate(skill_list[:max_per_category]):
            with cols[i % len(cols)]:
                skill_chip(skill, variant=variant, size="sm" if compact else "md")


# =============================================================================
# UPLOAD & INPUT COMPONENTS
# =============================================================================

def upload_zone(
    label: str,
    accepted_types: list[str],
    max_size_mb: int = 16,
    multiple: bool = False,
    key: str | None = None,
    help_text: str | None = None,
    on_change: Callable | None = None,
    compact: bool = False,
    border: bool = True,
) -> Any:
    """Render a styled file upload zone."""
    ctx = st.container(border=border) if border else contextlib.nullcontext()
    with ctx:
        if not compact:
            st.markdown(f"**{label}**")
            if help_text:
                st.caption(help_text)
            
            type_str = ", ".join(f".{t}" for t in accepted_types)
            st.caption(f"Accepted: {type_str} · Max {max_size_mb} MB")
        else:
            if help_text:
                st.caption(f"{label}: {help_text}")

        uploaded = st.file_uploader(
            "upload",
            type=accepted_types,
            accept_multiple_files=multiple,
            label_visibility="collapsed",
            key=key,
            on_change=on_change,
        )

        if uploaded:
            files = uploaded if isinstance(uploaded, list) else [uploaded]
            for f in files:
                size_mb = round(len(f.getvalue()) / 1024 / 1024, 2)
                if size_mb > max_size_mb:
                    st.error(f"{f.name}: {size_mb} MB exceeds {max_size_mb} MB limit")
                    return None
            if not compact:
                for f in files[:3]:
                    size_mb = round(len(f.getvalue()) / 1024 / 1024, 2)
                    st.caption(f"📄 {f.name} · {size_mb} MB")
                if len(files) > 3:
                    st.caption(f"+ {len(files) - 3} more files")
            return uploaded

    return None


def text_area_zone(
    label: str,
    placeholder: str,
    height: int = 120,
    key: str | None = None,
    help_text: str | None = None,
    compact: bool = False,
    border: bool = True,
) -> str:
    """Render a styled text area with label."""
    ctx = st.container(border=border) if border else contextlib.nullcontext()
    with ctx:
        if not compact and help_text:
            st.caption(help_text)
        return st.text_area(label, placeholder=placeholder, height=height, key=key, label_visibility="collapsed")


# =============================================================================
# DATA DISPLAY COMPONENTS
# =============================================================================

def data_table(
    df: pd.DataFrame,
    column_config: dict | None = None,
    selection_mode: str | None = None,
    on_select: Callable | str = "rerun",
    height: int | None = None,
    hide_index: bool = True,
    pinned_columns: list[str] | None = None,
    use_container_width: bool = True,
    **kwargs,
) -> Any:
    """Render a configured data table with sensible defaults."""
    config = column_config or {}

    if pinned_columns:
        for col in pinned_columns:
            if col in config and hasattr(config[col], "pinned"):
                config[col] = config[col].__class__(**config[col].__dict__, pinned=True)

    return st.dataframe(
        df,
        column_config=config,
        selection_mode=selection_mode,
        on_select=on_select,
        height=height,
        hide_index=hide_index,
        use_container_width=use_container_width,
        **kwargs,
    )


def progress_column(
    label: str,
    min_value: float = 0,
    max_value: float = 100,
    format: str = "%.1f%%",
    color: str | None = None,
) -> st.column_config.ProgressColumn:
    """Create a ProgressColumn with theme-aware defaults."""
    return st.column_config.ProgressColumn(
        label=label,
        min_value=min_value,
        max_value=max_value,
        format=format,
        help=None,
    )


def rank_column(label: str = "Rank") -> st.column_config.NumberColumn:
    """Create a rank column (fixed width, centered)."""
    return st.column_config.NumberColumn(
        label=label,
        width="small",
        help=None,
    )


def badge_column(
    label: str,
    options: list[str],
    color_map: dict[str, str] | str = "auto",
) -> st.column_config.MultiselectColumn:
    """Create a MultiselectColumn for badge rendering (read-only)."""
    return st.column_config.MultiselectColumn(
        label=label,
        options=options,
        color=color_map,
        help=None,
    )


def status_column(
    label: str = "Status",
    width: str = "small",
) -> st.column_config.TextColumn:
    """Create a status column."""
    return st.column_config.TextColumn(
        label=label,
        width=width,
    )


def truncated_text_column(
    label: str,
    max_chars: int = 50,
    width: str = "medium",
) -> st.column_config.TextColumn:
    """Create a text column that truncates with tooltip."""
    return st.column_config.TextColumn(
        label=label,
        width=width,
        help=None,
    )


# =============================================================================
# LAYOUT & CONTAINER COMPONENTS
# =============================================================================

def section_header(
    title: str,
    icon: str | None = None,
    action_label: str | None = None,
    action_callback: Callable | None = None,
    action_type: Literal["primary", "secondary", "ghost"] = "ghost",
    help_text: str | None = None,
) -> None:
    """Render a section header with optional action button."""
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"):
        if icon:
            st.subheader(title, icon=icon)
        else:
            st.subheader(title)
        if action_label and action_callback:
            if action_type == "primary":
                st.button(action_label, type="primary", on_click=action_callback, help=help_text)
            elif action_type == "secondary":
                st.button(action_label, type="secondary", on_click=action_callback, help=help_text)
            else:
                st.button(action_label, on_click=action_callback, help=help_text)


def empty_state(
    icon: str,
    title: str,
    description: str,
    action_label: str | None = None,
    action_callback: Callable | None = None,
    action_type: Literal["primary", "secondary"] = "primary",
    illustration: bool = True,
) -> None:
    """Render an empty state illustration with optional action."""
    with st.container(border=True, horizontal_alignment="center", vertical_alignment="center", gap="medium"):
        if illustration:
            st.markdown(f"# {icon}")
        st.markdown(f"### {title}")
        st.caption(description)
        if action_label and action_callback:
            st.button(action_label, type=action_type, on_click=action_callback, width='content')


def divider(label: str | None = None) -> None:
    """Render a divider with optional label."""
    if label:
        st.markdown("---")
        st.caption(label)
    else:
        st.divider()


# =============================================================================
# PROGRESS & STATUS COMPONENTS
# =============================================================================

def progress_bar(
    value: float,
    label: str | None = None,
    color: Literal["primary", "success", "warning", "danger", "accent"] = "primary",
    height: int = 6,
    show_value: bool = True,
    size: Literal["default", "sm", "lg"] = "default",
) -> None:
    """Render a themed progress bar."""
    value = max(0, min(100, int(value)))
    color_map = {
        "primary": "var(--st-primary-color, #60A5FA)",
        "success": "var(--st-success-color, #34D399)",
        "warning": "var(--st-yellow-color, #FBBF24)",
        "danger": "var(--st-red-color, #F87171)",
        "accent": "var(--st-violet-color, #A78BFA)",
    }
    bar_color = color_map.get(color, color_map["primary"])
    
    heights = {"sm": 4, "default": 6, "lg": 8}
    h = heights.get(size, 6)

    if label:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**{label}**")
        with col2:
            if show_value:
                st.markdown(f"`{value}%`", text_alignment="right")

    st.html(
        f"""
        <div style="
            background: var(--st-secondary-background-color, #1E2130);
            border-radius: 99px;
            height: {h}px;
            overflow: hidden;
        ">
            <div style="
                background: {bar_color};
                height: 100%;
                width: {value}%;
                border-radius: 99px;
                transition: width 0.3s ease;
            "></div>
        </div>
        """
    )



def status_indicator(
    status: Literal["success", "error", "warning", "info", "running", "pending", "idle"],
    label: str,
    details: str | None = None,
    size: Literal["sm", "md", "lg"] = "md",
) -> None:
    """Render a status indicator with icon and label."""
    icons = {
        "success": ":material/check_circle:",
        "error": ":material/error:",
        "warning": ":material/warning:",
        "info": ":material/info:",
        "running": ":material/refresh:",
        "pending": ":material/schedule:",
        "idle": ":material/radio_button_unchecked:",
    }
    colors = {
        "success": "green",
        "error": "red",
        "warning": "orange",
        "info": "blue",
        "running": "blue",
        "pending": "gray",
        "idle": "gray",
    }
    icon = icons.get(status, ":material/help:")
    color = colors.get(status, "gray")

    with st.container(horizontal=True, horizontal_alignment="center", gap="small", vertical_alignment="center"):
        st.badge(label, icon=icon, color=color)
        if details:
            st.caption(details)


# =============================================================================
# TABLE/RESULTS TOOLBAR
# =============================================================================

def results_toolbar(
    sort_options: list[str],
    default_sort: str,
    filter_options: dict[str, list[str]] | None = None,
    on_export_csv: Callable | None = None,
    on_export_pdf: Callable | None = None,
    on_refresh: Callable | None = None,
    key_prefix: str = "results",
    show_search: bool = False,
    search_placeholder: str = "Search...",
) -> dict:
    """Render a results table toolbar with sort, filter, search, export.
    
    Returns:
        Dict with current sort/filter/search state
    """
    state = {}

    with st.container(horizontal=True, horizontal_alignment="distribute", gap="small", vertical_alignment="center"):
        # Left: Sort + Search
        with st.container(horizontal=True, gap="small"):
            if show_search:
                search = st.text_input(
                    "Search",
                    placeholder=search_placeholder,
                    key=f"{key_prefix}_search",
                    label_visibility="collapsed",
                )
                state["search"] = search

            sort = st.selectbox(
                "Sort by",
                options=sort_options,
                index=sort_options.index(default_sort) if default_sort in sort_options else 0,
                key=f"{key_prefix}_sort",
                label_visibility="collapsed",
            )
            state["sort"] = sort

        # Center: Filters
        if filter_options:
            with st.container(horizontal=True, gap="small"):
                for fname, foptions in filter_options.items():
                    selected = st.multiselect(
                        fname,
                        options=foptions,
                        key=f"{key_prefix}_filter_{fname}",
                        label_visibility="collapsed",
                    )
                    state[f"filter_{fname}"] = selected

        # Right: Actions
        with st.container(horizontal=True, gap="small", horizontal_alignment="right"):
            if on_refresh:
                if st.button(":material/refresh:", on_click=on_refresh, type="secondary", help="Refresh"):
                    on_refresh()
            if on_export_csv:
                st.button(":material/download: CSV", on_click=on_export_csv, type="secondary")
            if on_export_pdf:
                st.button(":material/picture_as_pdf: PDF", on_click=on_export_pdf, type="secondary")

    return state


# =============================================================================
# NOTIFICATION COMPONENTS
# =============================================================================

def toast_success(message: str, icon: str = ":material/check_circle:", action: dict | None = None) -> None:
    """Show success toast. action: {"label": "Retry", "callback": fn}"""
    st.toast(message, icon=icon)
    if action and action.get("callback"):
        # Streamlit toasts don't support actions directly
        pass


def toast_error(message: str, icon: str = ":material/error:", action: dict | None = None) -> None:
    """Show error toast."""
    st.toast(message, icon=icon)


def toast_warning(message: str, icon: str = ":material/warning:") -> None:
    """Show warning toast."""
    st.toast(message, icon=icon)


def toast_info(message: str, icon: str = ":material/info:") -> None:
    """Show info toast."""
    st.toast(message, icon=icon)


# =============================================================================
# DIALOG HELPERS
# =============================================================================

@st.dialog("Confirm")
def confirm_dialog(
    message: str,
    confirm_label: str = "Confirm",
    cancel_label: str = "Cancel",
    confirm_type: Literal["primary", "secondary", "danger"] = "primary",
) -> bool:
    """Show a confirmation dialog. Returns True if confirmed."""
    st.write(message)
    c1, c2 = st.columns(2)
    with c1:
        if st.button(cancel_label, type="secondary", width='stretch'):
            return False
    with c2:
        btn_type = "primary" if confirm_type == "primary" else ("secondary" if confirm_type == "secondary" else "primary")
        if st.button(confirm_label, type=btn_type, width='stretch'):
            return True
    return False


@st.dialog("Details")
def detail_dialog(
    title: str,
    content: str | dict,
    icon: str | None = None,
    actions: list[dict] | None = None,
) -> None:
    """Show a detail dialog with formatted content and optional actions."""
    if icon:
        st.subheader(title, icon=icon)
    else:
        st.subheader(title)
    
    if isinstance(content, dict):
        for k, v in content.items():
            st.markdown(f"**{k}**")
            st.write(v)
    else:
        st.write(content)
    
    if actions:
        st.divider()
        cols = st.columns(len(actions))
        for i, action in enumerate(actions):
            with cols[i]:
                if st.button(action["label"], type=action.get("type", "secondary"), on_click=action["callback"]):
                    action["callback"]()


# =============================================================================
# INTERACTIVE HELPERS
# =============================================================================

def copy_button(text: str, label: str = "Copy", key: str | None = None) -> None:
    """Render a copy-to-clipboard button."""
    if st.button(label, key=key, type="secondary", help="Copy to clipboard"):
        st.write(f'<script>navigator.clipboard.writeText("{text}");</script>', unsafe_allow_html=True)
        st.toast("Copied!", icon=":material/content_copy:")


def download_button_data(
    data: bytes | str,
    filename: str,
    label: str = "Download",
    mime: str = "application/octet-stream",
    key: str | None = None,
) -> None:
    """Render a download button for bytes/string data."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    st.download_button(label, data, filename, mime, key=key, type="secondary")


# =============================================================================
# STATE DISPLAY HELPERS
# =============================================================================

def metric_row(
    items: list[tuple[str, str | int | float]],
    columns: int = 4,
    gap: str = "sm",
) -> None:
    """Render a row of simple metric pairs (label, value)."""
    cols = st.columns(columns, gap=gap)
    for i, (label, value) in enumerate(items):
        with cols[i % columns]:
            st.caption(label)
            st.markdown(f"**{value}**")


def info_row(
    items: list[tuple[str, str]],
    columns: int = 2,
    gap: str = "small",
) -> None:
    """Render a row of info pairs (label, value) with muted values."""
    cols = st.columns(columns, gap=gap)
    for i, (label, value) in enumerate(items):
        with cols[i % columns]:
            with st.container(horizontal=True, gap="small", vertical_alignment="center"):
                st.caption(label)
                st.markdown(f"`{value}`" if value else ":gray[Not detected]")


# =============================================================================
# CONTACT & AVATAR HELPERS
# =============================================================================

def contact_info_row(items: list[dict]) -> None:
    """Render a horizontal row of contact info items with icons.
    
    Args:
        items: List of dicts with keys: icon, label, value
    """
    if not items:
        return
    with st.container(horizontal=True, horizontal_alignment="space-between", gap="large"):
        for item in items:
            with st.container(horizontal=True, gap="small", vertical_alignment="center"):
                st.html(f"<span style='font-size: 16px;'>{item['icon']}</span>")
                st.caption(f"{item['label']}: `{item['value']}`")


def avatar(initials: str, size: int = 80, gradient: str = "primary") -> None:
    """Render an avatar circle with initials."""
    gradients = {
        "primary": "linear-gradient(135deg, var(--st-primary-color, #60A5FA), var(--st-accent, #A78BFA))",
        "success": "linear-gradient(135deg, var(--st-success-color, #34D399), #10B981)",
        "warning": "linear-gradient(135deg, var(--st-warning-color, #FBBF24), #F59E0B)",
        "danger": "linear-gradient(135deg, var(--st-red-color, #F87171), #EF4444)",
    }
    gradient = gradients.get(gradient, gradients["primary"])
    st.html(
        f"""
        <div class="avatar-circle" style="
            width: {size}px; height: {size}px; border-radius: 50%;
            background: {gradient};
            display: flex; align-items: center; justify-content: center;
            font-size: {size // 3}px; font-weight: 700; color: white;
            margin: 0 auto;">
            {initials}
        </div>
        """
    )


# =============================================================================
# METRIC & PROGRESS HELPERS
# =============================================================================

def stat_tiles_row(tiles: list[dict], columns: int = 4, gap: str = "small") -> None:
    """Render a row of stat tiles.
    
    Args:
        tiles: List of dicts with keys: value, label
        columns: Number of columns (default 4)
        gap: Spacing between tiles
    """
    if not tiles:
        return
    cols = st.columns(min(len(tiles), columns), gap=gap)
    for i, tile in enumerate(tiles):
        with cols[i % columns]:
            with st.container(border=True):
                st.html(
                    f"<div class='stat-tile'><div class='value'>{tile['value']}</div>"
                    f"<div class='label'>{tile['label']}</div></div>"
                )


def progress_card(
    filename: str,
    status: Literal["pending", "processing", "completed", "error"] = "pending",
    progress: float = 0.0,
    duration: float | None = None,
    error: str | None = None,
) -> None:
    """Render a file progress card for batch processing.
    
    Args:
        filename: Name of the file
        status: Processing status
        progress: Progress 0.0-1.0
        duration: Duration in seconds
        error: Error message if any
    """
    status_icons = {
        "pending": "⏳",
        "processing": "⚙️",
        "completed": "✅",
        "error": "❌",
    }
    status_colors = {
        "pending": "gray",
        "processing": "blue",
        "completed": "green",
        "error": "red",
    }
    icon = status_icons.get(status, "❓")
    color = status_colors.get(status, "gray")
    
    card_class = f"progress-card {status}"
    st.html(
        f"""
        <div class="{card_class}" style="
            display: flex; align-items: center; gap: 1rem;
            padding: 0.75rem 1rem; margin-bottom: 0.5rem;
        ">
            <span style="font-size: 1.2rem;">{icon}</span>
            <div style="flex: 1; min-width: 0;">
                <div style="font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    {html.escape(filename)}
                </div>
                <div style="font-size: 0.8rem; color: var(--st-text-muted-color, #94A3B8);">
                    {status.title()}
                </div>
            </div>
            <div style="font-variant-numeric: tabular-nums; color: var(--st-text-muted-color, #94A3B8);">
                {f"{duration:.1f}s" if duration is not None else "—"}
            </div>
        </div>
        """
    )
    if progress > 0:
        st.progress(progress, text=f"{int(progress * 100)}%")
    if error:
        st.error(html.escape(error))


# =============================================================================
# INTERACTIVE HELPERS
# =============================================================================

def visual_stepper(steps: list[dict], current_step: int, total_steps: int = 3) -> None:
    """Render a visual stepper for wizard-style flows.
    
    Args:
        steps: List of dicts with keys: num, label, icon
        current_step: Current step number (1-indexed)
        total_steps: Total number of steps
    """
    cols = st.columns(len(steps), gap="small")
    for i, (col, step) in enumerate(zip(cols, steps)):
        with col:
            step_num = step["num"]
            is_active = step_num == current_step
            is_completed = step_num < current_step
            
            if is_completed:
                status_class = "completed"
                icon_html = "✓"
            elif is_active:
                status_class = "active"
                icon_html = str(step_num)
            else:
                status_class = "pending"
                icon_html = str(step_num)
            
            st.html(
                f"""
                <div class="stepper-step {status_class}" style="text-align: center;">
                    <div style="font-size: 1.25rem; font-weight: 700; margin-bottom: 0.25rem;">{icon_html}</div>
                    <div style="font-size: 0.75rem; font-weight: 500;">{step['label']}</div>
                </div>
                """
            )


def filter_chips(
    options: dict[str, list[str]],
    selected: dict[str, list[str]],
    on_change: Callable[[str, list[str]], None],
    key_prefix: str = "filter",
) -> dict[str, list[str]]:
    """Render filter chips for categorical filtering.
    
    Args:
        options: Dict of filter_name -> list of options
        selected: Dict of filter_name -> list of selected values
        on_change: Callback(filter_name, selected_values)
        key_prefix: Prefix for widget keys
    
    Returns:
        Updated selected dict
    """
    new_selected = {}
    for fname, foptions in options.items():
        if not foptions:
            continue
        current = selected.get(fname, [])
        with st.container(horizontal=True, gap="small"):
            st.caption(fname)
            for opt in foptions:
                is_selected = opt in current
                if st.checkbox(opt, value=is_selected, key=f"{key_prefix}_{fname}_{opt}"):
                    if opt not in current:
                        current = current + [opt]
                else:
                    if opt in current:
                        current = [v for v in current if v != opt]
            new_selected[fname] = current
            if current != selected.get(fname, []):
                on_change(fname, current)
    return new_selected


def search_box(
    placeholder: str = "Search...",
    key: str = "search",
    on_change: Callable[[str], None] | None = None,
) -> str:
    """Render a search box with clear button."""
    value = st.text_input(
        "Search",
        placeholder=placeholder,
        key=key,
        label_visibility="collapsed",
        on_change=lambda: on_change(st.session_state[key]) if on_change else None,
    )
    if value:
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(":material/close:", key=f"{key}_clear", help="Clear search"):
                st.session_state[key] = ""
                if on_change:
                    on_change("")
                st.rerun(scope="fragment")
    return value


# =============================================================================
# EXPORTS
# =============================================================================

__all__ = [
    # Card/Section
    "card_container",
    "section_container",
    "section_header",
    "divider",
    "empty_state",
    # Metrics
    "metric_card",
    "kpi_row",
    "kpi_strip",
    "metric_row",
    "stat_tiles_row",
    # Badges/Chips
    "badge",
    "skill_chip",
    "skill_chip_group",
    # Inputs
    "upload_zone",
    "text_area_zone",
    # Tables
    "data_table",
    "progress_column",
    "rank_column",
    "badge_column",
    "status_column",
    "truncated_text_column",
    # Progress/Status
    "progress_bar",
    "status_indicator",
    "progress_card",
    # Toolbar
    "results_toolbar",
    # Notifications
    "toast_success",
    "toast_error",
    "toast_warning",
    "toast_info",
    # Dialogs
    "confirm_dialog",
    "detail_dialog",
    # Helpers
    "copy_button",
    "download_button_data",
    "info_row",
    "contact_info_row",
    "avatar",
    "stat_tiles_row",
    "progress_card",
    "visual_stepper",
    "filter_chips",
    "search_box",
]