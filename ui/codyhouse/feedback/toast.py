# ui/codyhouse/feedback/toast.py
"""CodyHouse Toast Component for Streamlit.

Based on CodyHouse's Toast component (Feedback > Toast).
Provides beautiful, animated toast notifications.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id, format_attributes


# ─── Toast CSS ────────────────────────────────────────────────────────────────

TOAST_CSS = """
/* ============================================================================
   CODYHOUSE TOAST
   ============================================================================ */

.ch-toast-container {
    position: fixed;
    z-index: var(--ch-z-toast);
    pointer-events: none;
    display: flex;
    flex-direction: column;
    gap: var(--ch-space-2);
    padding: var(--ch-space-4);
    max-width: 400px;
    width: 100%;
}

/* Positions */
.ch-toast-container--top-right {
    top: 0;
    right: 0;
    align-items: flex-end;
}

.ch-toast-container--top-left {
    top: 0;
    left: 0;
    align-items: flex-start;
}

.ch-toast-container--top-center {
    top: 0;
    left: 50%;
    transform: translateX(-50%);
    align-items: center;
}

.ch-toast-container--bottom-right {
    bottom: 0;
    right: 0;
    align-items: flex-end;
}

.ch-toast-container--bottom-left {
    bottom: 0;
    left: 0;
    align-items: flex-start;
}

.ch-toast-container--bottom-center {
    bottom: 0;
    left: 50%;
    transform: translateX(-50%);
    align-items: center;
}

/* Toast */
.ch-toast {
    display: flex;
    align-items: flex-start;
    gap: var(--ch-space-3);
    padding: var(--ch-space-3) var(--ch-space-4);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text);
    background: var(--ch-color-surface);
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-lg);
    box-shadow: var(--ch-shadow-lg);
    pointer-events: auto;
    min-width: 280px;
    max-width: 400px;
    animation: ch-toast-slide-in 0.3s var(--ch-transition-normal) forwards;
    position: relative;
    overflow: hidden;
}

.ch-toast--removing {
    animation: ch-toast-slide-out 0.2s var(--ch-transition-normal) forwards;
}

/* Toast Variants */
.ch-toast--success {
    border-left: 4px solid var(--ch-color-success);
}

.ch-toast--error {
    border-left: 4px solid var(--ch-color-error);
}

.ch-toast--warning {
    border-left: 4px solid var(--ch-color-warning);
}

.ch-toast--info {
    border-left: 4px solid var(--ch-color-info);
}

/* Toast Icon */
.ch-toast__icon {
    display: inline-flex;
    align-items: flex-start;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    border-radius: var(--ch-radius-full);
    margin-top: 2px;
}

.ch-toast--success .ch-toast__icon {
    background: var(--ch-color-success-light);
    color: var(--ch-color-success);
}

.ch-toast--error .ch-toast__icon {
    background: var(--ch-color-error-light);
    color: var(--ch-color-error);
}

.ch-toast--warning .ch-toast__icon {
    background: var(--ch-color-warning-light);
    color: var(--ch-color-warning);
}

.ch-toast--info .ch-toast__icon {
    background: var(--ch-color-info-light);
    color: var(--ch-color-info);
}

/* Toast Content */
.ch-toast__content {
    flex: 1;
    min-width: 0;
}

.ch-toast__title {
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-text);
    margin: 0 0 var(--ch-space-1) 0;
    line-height: var(--ch-leading-tight);
}

.ch-toast__message {
    color: var(--ch-color-text-muted);
    margin: 0;
    line-height: var(--ch-leading-normal);
}

/* Toast Actions */
.ch-toast__actions {
    display: flex;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-3);
    padding-top: var(--ch-space-3);
    border-top: 1px solid var(--ch-color-border);
}

.ch-toast__action {
    display: inline-flex;
    align-items: center;
    gap: var(--ch-space-1);
    padding: var(--ch-space-1) var(--ch-space-3);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-xs);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-primary);
    background: var(--ch-color-primary-light);
    border: 1px solid var(--ch-color-primary);
    border-radius: var(--ch-radius-md);
    cursor: pointer;
    transition: all var(--ch-transition-fast);
}

.ch-toast__action:hover {
    background: var(--ch-color-primary);
    color: white;
}

/* Toast Close Button */
.ch-toast__close {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    border-radius: var(--ch-radius-full);
    color: var(--ch-color-text-muted);
    background: transparent;
    border: none;
    cursor: pointer;
    margin-top: -4px;
    margin-right: -4px;
    transition: all var(--ch-transition-fast);
}

.ch-toast__close:hover {
    color: var(--ch-color-text);
    background: var(--ch-color-surface-hover);
}

/* Progress Bar */
.ch-toast__progress {
    position: absolute;
    bottom: 0;
    left: 0;
    height: 3px;
    background: currentColor;
    opacity: 0.3;
    border-radius: 0 0 var(--ch-radius-lg) var(--ch-radius-lg);
    animation: ch-toast-progress linear forwards;
}

/* Animations */
@keyframes ch-toast-slide-in {
    from {
        opacity: 0;
        transform: translateX(100%) translateY(-10px);
    }
    to {
        opacity: 1;
        transform: translateX(0) translateY(0);
    }
}

@keyframes ch-toast-slide-out {
    from {
        opacity: 1;
        transform: translateX(0);
    }
    to {
        opacity: 0;
        transform: translateX(100%) translateY(-10px);
    }
}

@keyframes ch-toast-progress {
    from { width: 100%; }
    to { width: 0%; }
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-toast {
        animation: none !important;
    }
    .ch-toast__progress {
        animation: none !important;
    }
}
"""


def _inject_toast_css() -> None:
    """Inject toast CSS (skipped when the global bundle is already loaded)."""
    from ui.codyhouse.base import global_bundle_loaded
    if global_bundle_loaded():
        return
    inject_css(TOAST_CSS, key="toast")


# ─── Type Definitions ────────────────────────────────────────────────────────

ToastType = Literal["success", "error", "warning", "info"]
ToastPosition = Literal["top-right", "top-left", "top-center", "bottom-right", "bottom-left", "bottom-center"]


# ─── Toast Manager ──────────────────────────────────────────────────────────

class ToastManager:
    """Manages toast notifications for a Streamlit session."""
    
    def __init__(self, position: ToastPosition = "top-right", max_toasts: int = 5):
        self.position = position
        self.max_toasts = max_toasts
    
    def _get_container_id(self) -> str:
        return f"ch-toast-container-{self.position}"
    
    def _ensure_container(self) -> None:
        """Ensure toast container exists in DOM."""
        container_id = self._get_container_id()
        if f"_ch_toast_container_{self.position}" not in st.session_state:
            st.session_state[f"_ch_toast_container_{self.position}"] = True
            
            # Inject container
            html = f'<div id="{container_id}" class="ch-toast-container ch-toast-container--{self.position}"></div>'
            st.html(html)
    
    def show(
        self,
        message: str,
        type: ToastType = "info",
        title: Optional[str] = None,
        duration: int = 5000,
        actions: Optional[list[dict]] = None,
        on_close: Optional[str] = None,
        key: Optional[str] = None,
    ) -> str:
        """Show a toast notification.
        
        Args:
            message: Toast message
            type: Toast type (success, error, warning, info)
            title: Optional title
            duration: Auto-dismiss duration in ms (0 = persistent)
            actions: List of action buttons
            on_close: JS callback when toast closes
            key: Unique key for this toast
        
        Returns:
            Toast ID
        """
        self._ensure_container()
        _inject_toast_css()
        
        toast_id = unique_id("toast") if key is None else f"ch-toast-{key}"
        container_id = self._get_container_id()
        
        # Icon SVG
        icons = {
            "success": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
            "error": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
            "warning": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
            "info": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
        }
        
        icon_html = icons.get(type, icons["info"])
        
        # Title
        title_html = f'<h4 class="ch-toast__title">{title}</h4>' if title else ""
        
        # Actions
        actions_html = ""
        if actions:
            action_buttons = ""
            for action in actions:
                label = action.get("label", "")
                onclick = action.get("onclick", "")
                variant = action.get("variant", "primary")
                
                action_buttons += f'<button class="ch-toast__action ch-toast__action--{variant}" type="button" onclick="{onclick}">{label}</button>'
            
            actions_html = f'<div class="ch-toast__actions">{action_buttons}</div>'
        
        # Close handler
        close_js = on_close or ""
        close_html = f'<button class="ch-toast__close" type="button" onclick="this.closest(\'.ch-toast\').remove(); {close_js}" aria-label="Dismiss">✕</button>'
        
        # Progress bar
        if type == "success":
            progress_color = "success"
        elif type == "error":
            progress_color = "error"
        elif type == "warning":
            progress_color = "warning"
        else:
            progress_color = "primary"
        progress_html = f'<div class="ch-toast__progress" style="animation-duration: {duration}ms; color: var(--ch-color-{progress_color});"></div>' if duration > 0 else ""
        
        toast_html = f"""
        <div id="{toast_id}" class="ch-toast ch-toast--{type}" role="alert" aria-live="polite">
            <div class="ch-toast__icon">{icon_html}</div>
            <div class="ch-toast__content">
                {title_html}
                <p class="ch-toast__message">{message}</p>
                {actions_html}
            </div>
            {close_html}
            {progress_html}
        </div>
        """
        
        # JavaScript to append to container and handle auto-dismiss
        # Pre-escape the toast_html for JavaScript template literal
        escaped_toast_html = toast_html.replace('`', '\\`').replace('${', '\\${')
        
        if duration > 0:
            auto_dismiss_js = f"""
            setTimeout(() => {{
                toastEl.classList.add("ch-toast--removing");
                setTimeout(() => toastEl.remove(), 200);
            }}, {duration});"""
        else:
            auto_dismiss_js = ""
        
        js_code = f"""
        <script>
        (function() {{
            const container = document.getElementById('{container_id}');
            if (!container) return;
            
            const toast = document.createElement('div');
            toast.innerHTML = `{escaped_toast_html}`;
            const toastEl = toast.firstElementChild;
            container.appendChild(toastEl);
            
            // Auto-dismiss
            {auto_dismiss_js}
        }})();
        </script>
        """
        
        st.html(toast_html + js_code)
        
        return toast_id
    
    def success(self, message: str, **kwargs) -> str:
        """Show success toast."""
        return self.show(message, type="success", **kwargs)
    
    def error(self, message: str, **kwargs) -> str:
        """Show error toast."""
        return self.show(message, type="error", **kwargs)
    
    def warning(self, message: str, **kwargs) -> str:
        """Show warning toast."""
        return self.show(message, type="warning", **kwargs)
    
    def info(self, message: str, **kwargs) -> str:
        """Show info toast."""
        return self.show(message, type="info", **kwargs)


# Global toast manager instance
_default_manager = None

def _get_toast_manager(position: ToastPosition = "top-right") -> ToastManager:
    """Get or create the global toast manager."""
    global _default_manager
    if _default_manager is None:
        _default_manager = ToastManager(position)
    return _default_manager


# ─── Public API ──────────────────────────────────────────────────────────────

def toast(
    message: str,
    type: ToastType = "info",
    title: Optional[str] = None,
    duration: int = 5000,
    actions: Optional[list[dict]] = None,
    position: ToastPosition = "top-right",
    key: Optional[str] = None,
) -> str:
    """Show a toast notification.
    
    Args:
        message: Toast message
        type: Toast type (success, error, warning, info)
        title: Optional title
        duration: Auto-dismiss duration in ms (0 = persistent)
        actions: List of action buttons with keys: label, onclick, variant
        position: Toast position on screen
        key: Unique key
    
    Returns:
        Toast ID
    
    Example:
        toast("Resume screened successfully!", type="success", title="Success")
        toast("Failed to process file", type="error", actions=[{"label": "Retry", "onclick": "retry()"}])
    """
    manager = _get_toast_manager(position)
    return manager.show(message, type, title, duration, actions, key=key)


def toast_success(message: str, **kwargs) -> str:
    """Show success toast."""
    return toast(message, type="success", **kwargs)


def toast_error(message: str, **kwargs) -> str:
    """Show error toast."""
    return toast(message, type="error", **kwargs)


def toast_warning(message: str, **kwargs) -> str:
    """Show warning toast."""
    return toast(message, type="warning", **kwargs)


def toast_info(message: str, **kwargs) -> str:
    """Show info toast."""
    return toast(message, type="info", **kwargs)