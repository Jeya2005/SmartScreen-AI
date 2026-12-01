# ui/codyhouse/feedback/alert.py
"""CodyHouse Alert Component for Streamlit.

Based on CodyHouse's Alert component (Feedback > Alert).
Provides inline alert banners with variants and dismissible option.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id, format_attributes


# ─── Alert CSS ────────────────────────────────────────────────────────────────

ALERT_CSS = """
/* ============================================================================
   CODYHOUSE ALERT
   ============================================================================ */

.ch-alert {
    display: flex;
    align-items: flex-start;
    gap: var(--ch-space-3);
    padding: var(--ch-space-4) var(--ch-space-4);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-sm);
    border-radius: var(--ch-radius-lg);
    border: 1px solid transparent;
    transition: all var(--ch-transition-fast);
}

/* Variants */
.ch-alert--success {
    background: var(--ch-color-success-light);
    border-color: var(--ch-color-success);
    color: var(--ch-color-success);
}

.ch-alert--error {
    background: var(--ch-color-error-light);
    border-color: var(--ch-color-error);
    color: var(--ch-color-error);
}

.ch-alert--warning {
    background: var(--ch-color-warning-light);
    border-color: var(--ch-color-warning);
    color: var(--ch-color-warning);
}

.ch-alert--info {
    background: var(--ch-color-info-light);
    border-color: var(--ch-color-info);
    color: var(--ch-color-info);
}

.ch-alert--neutral {
    background: var(--ch-color-surface);
    border-color: var(--ch-color-border);
    color: var(--ch-color-text);
}

/* Alert Icon */
.ch-alert__icon {
    display: inline-flex;
    align-items: flex-start;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    margin-top: 2px;
    opacity: 0.9;
}

/* Alert Content */
.ch-alert__content {
    flex: 1;
    min-width: 0;
}

.ch-alert__title {
    font-weight: var(--ch-font-semibold);
    margin: 0 0 var(--ch-space-1) 0;
    line-height: var(--ch-leading-tight);
    color: inherit;
}

.ch-alert__message {
    margin: 0;
    line-height: var(--ch-leading-normal);
    opacity: 0.9;
    color: inherit;
}

/* Alert Actions */
.ch-alert__actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-3);
    padding-top: var(--ch-space-3);
    border-top: 1px solid currentColor;
    opacity: 0.3;
}

.ch-alert__action {
    display: inline-flex;
    align-items: center;
    gap: var(--ch-space-1);
    padding: var(--ch-space-1) var(--ch-space-3);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-xs);
    font-weight: var(--ch-font-medium);
    color: inherit;
    background: transparent;
    border: 1px solid currentColor;
    border-radius: var(--ch-radius-md);
    cursor: pointer;
    opacity: 0.8;
    transition: all var(--ch-transition-fast);
}

.ch-alert__action:hover {
    opacity: 1;
    background: rgba(0, 0, 0, 0.05);
}

/* Dismissible Alert */
.ch-alert--dismissible {
    padding-right: var(--ch-space-12);
}

.ch-alert__close {
    position: absolute;
    top: var(--ch-space-3);
    right: var(--ch-space-3);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: var(--ch-radius-full);
    color: inherit;
    background: transparent;
    border: none;
    cursor: pointer;
    opacity: 0.5;
    transition: all var(--ch-transition-fast);
}

.ch-alert__close:hover {
    opacity: 1;
    background: rgba(0, 0, 0, 0.1);
}

/* Focus visible */
.ch-alert:focus-visible,
.ch-alert__action:focus-visible,
.ch-alert__close:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-alert {
        transition: none;
    }
}

/* Animation */
@keyframes ch-alert-slide-down {
    from {
        opacity: 0;
        transform: translateY(-10px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.ch-alert--animate {
    animation: ch-alert-slide-down 0.3s var(--ch-transition-normal) forwards;
}
"""


def _inject_alert_css() -> None:
    """Inject alert CSS once per session."""
    inject_css(ALERT_CSS, key="alert")


# ─── Type Definitions ────────────────────────────────────────────────────────

AlertVariant = Literal["success", "error", "warning", "info", "neutral"]


# ─── Public API ──────────────────────────────────────────────────────────────

def alert(
    message: str,
    variant: AlertVariant = "info",
    title: Optional[str] = None,
    dismissible: bool = False,
    on_dismiss: Optional[str] = None,
    actions: Optional[list[dict]] = None,
    animate: bool = True,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render an alert banner.
    
    Args:
        message: Alert message
        variant: Alert variant (success, error, warning, info, neutral)
        title: Optional alert title
        dismissible: Show close button
        on_dismiss: JS callback when dismissed
        actions: List of action buttons with keys: label, onclick, variant
        animate: Enable entrance animation
        key: Unique key
        **attrs: Additional HTML attributes
    
    Example:
        alert("Resume processed successfully", variant="success", title="Success")
        alert("Failed to connect to API", variant="error", dismissible=True, actions=[{"label": "Retry", "onclick": "retry()"}])
    """
    _inject_alert_css()
    
    classes = [
        "ch-alert",
        f"ch-alert--{variant}",
    ]
    if dismissible:
        classes.append("ch-alert--dismissible")
    if animate:
        classes.append("ch-alert--animate")
    
    alert_id = unique_id("alert") if key is None else f"ch-alert-{key}"
    
    # Icon SVG
    icons = {
        "success": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
        "error": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
        "warning": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
        "info": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
        "neutral": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/></svg>',
    }
    
    icon_html = icons.get(variant, icons["info"])
    
    # Title
    title_html = f'<h4 class="ch-alert__title">{title}</h4>' if title else ""
    
    # Message
    message_html = f'<p class="ch-alert__message">{message}</p>'
    
    # Actions
    actions_html = ""
    if actions:
        action_buttons = ""
        for action in actions:
            label = action.get("label", "")
            onclick = action.get("onclick", "")
            action_variant = action.get("variant", "primary")
            
            action_buttons += f'<button class="ch-alert__action" type="button" onclick="{onclick}">{label}</button>'
        
        actions_html = f'<div class="ch-alert__actions">{action_buttons}</div>'
    
    # Close button
    close_html = ""
    if dismissible:
        dismiss_js = on_dismiss or f"document.getElementById('{alert_id}').remove()"
        close_html = f'<button class="ch-alert__close" type="button" onclick="{dismiss_js}" aria-label="Dismiss">✕</button>'
    
    html = f"""
    <div id="{alert_id}" class="{' '.join(classes)}" role="alert" {format_attributes(**attrs)}>
        <div class="ch-alert__icon">{icon_html}</div>
        <div class="ch-alert__content">
            {title_html}
            {message_html}
            {actions_html}
        </div>
        {close_html}
    </div>
    """
    
    st.html(html)


# ─── Convenience Functions ──────────────────────────────────────────────────

def alert_success(message: str, **kwargs) -> None:
    """Show success alert."""
    alert(message, variant="success", **kwargs)


def alert_error(message: str, **kwargs) -> None:
    """Show error alert."""
    alert(message, variant="error", **kwargs)


def alert_warning(message: str, **kwargs) -> None:
    """Show warning alert."""
    alert(message, variant="warning", **kwargs)


def alert_info(message: str, **kwargs) -> None:
    """Show info alert."""
    alert(message, variant="info", **kwargs)


def alert_neutral(message: str, **kwargs) -> None:
    """Show neutral alert."""
    alert(message, variant="neutral", **kwargs)