# ui/codyhouse/base.py
"""Base utilities for CodyHouse components in Streamlit.

Provides shared HTML/CSS rendering utilities, component registration,
and common patterns for integrating CodyHouse components.
"""

from __future__ import annotations

import streamlit as st
from typing import Any, Optional
from contextlib import contextmanager


# ─── CSS Injection Utilities ──────────────────────────────────────────────────

def inject_css(css: str, key: Optional[str] = None) -> None:
    """Inject CSS into the Streamlit app.

    Streamlit rebuilds the element tree on every rerun, so CSS must be
    re-created on each run where it is needed. Session-scoped
    deduplication is intentionally not used: elements created in an
    earlier run do not survive later reruns.

    Args:
        css: CSS string to inject
        key: Unused; kept for backward compatibility
    """
    st.html(f"<style>{css}</style>")


def inject_global_css() -> None:
    """Inject CodyHouse design tokens plus the CSS of the components
    used by the app pages, as a single bundle.

    streamlit_app.py calls this on every full rerun, so the bundle is
    re-created exactly once per run. Because the bundle element lives
    outside fragment subtrees, it also survives fragment-scoped reruns.
    Component-level injectors skip their own injection while this bundle
    is present, avoiding duplicate <style> elements.
    """
    from ui.codyhouse.tokens import generate_css_variables
    from ui.codyhouse.data_display.avatar import AVATAR_CSS
    from ui.codyhouse.data_display.badge import BADGE_CSS
    from ui.codyhouse.data_display.chips import CHIPS_CSS
    from ui.codyhouse.feedback.toast import TOAST_CSS
    from ui.codyhouse.layout.card import CARD_CSS

    bundle = (
        generate_css_variables("ch")
        + BADGE_CSS
        + CHIPS_CSS
        + AVATAR_CSS
        + TOAST_CSS
        + CARD_CSS
    )
    st.html(f"<style>{bundle}</style>")
    st.session_state["_ch_global_bundle"] = True


def global_bundle_loaded() -> bool:
    """Return True when the global CodyHouse CSS bundle is active this session."""
    return bool(st.session_state.get("_ch_global_bundle"))


# ─── HTML Rendering Helpers ──────────────────────────────────────────────────

def render_container(
    content: str,
    classes: str = "",
    styles: str = "",
    **attrs
) -> str:
    """Render a generic container div.
    
    Args:
        content: Inner HTML content
        classes: CSS classes
        styles: Inline styles
        **attrs: Additional HTML attributes
    
    Returns:
        Complete HTML string
    """
    attr_str = " ".join(f'{k}="{v}"' for k, v in attrs.items() if v is not None)
    class_attr = f' class="{classes}"' if classes else ""
    style_attr = f' style="{styles}"' if styles else ""
    return f"<div{class_attr}{style_attr} {attr_str}>{content}</div>"


def render_button(
    label: str,
    variant: str = "primary",
    size: str = "md",
    icon: Optional[str] = None,
    disabled: bool = False,
    full_width: bool = False,
    **attrs
) -> str:
    """Render a CodyHouse-styled button.
    
    Args:
        label: Button text
        variant: primary, secondary, outline, ghost, danger
        size: sm, md, lg
        icon: Material Symbols icon name
        disabled: Whether button is disabled
        full_width: Whether button takes full width
        **attrs: Additional HTML attributes
    
    Returns:
        HTML string
    """
    variant_classes = {
        "primary": "ch-btn--primary",
        "secondary": "ch-btn--secondary",
        "outline": "ch-btn--outline",
        "ghost": "ch-btn--ghost",
        "danger": "ch-btn--danger",
    }
    size_classes = {
        "sm": "ch-btn--sm",
        "md": "ch-btn--md",
        "lg": "ch-btn--lg",
    }
    
    classes = [
        "ch-btn",
        variant_classes.get(variant, "ch-btn--primary"),
        size_classes.get(size, "ch-btn--md"),
    ]
    if full_width:
        classes.append("ch-btn--full")
    if disabled:
        classes.append("ch-btn--disabled")
    
    icon_html = f'<span class="ch-btn__icon" aria-hidden="true">{icon}</span>' if icon else ""
    
    attr_str = " ".join(f'{k}="{v}"' for k, v in attrs.items() if v is not None)
    disabled_attr = " disabled" if disabled else ""
    
    return f"""
    <button class="{' '.join(classes)}"{disabled_attr} {attr_str}>
        {icon_html}
        <span class="ch-btn__label">{label}</span>
    </button>
    """


def render_icon(icon: str, size: str = "md", **attrs) -> str:
    """Render a Material Symbols icon.
    
    Args:
        icon: Material Symbols icon name (e.g., "check_circle")
        size: xs, sm, md, lg, xl
        **attrs: Additional HTML attributes
    
    Returns:
        HTML string
    """
    size_classes = {
        "xs": "ch-icon--xs",
        "sm": "ch-icon--sm",
        "md": "ch-icon--md",
        "lg": "ch-icon--lg",
        "xl": "ch-icon--xl",
    }
    classes = ["ch-icon", size_classes.get(size, "ch-icon--md")]
    attr_str = " ".join(f'{k}="{v}"' for k, v in attrs.items() if v is not None)
    class_str = ' '.join(classes)
    return f'<span class="{class_str}" {attr_str}>{icon}</span>'


# ─── Component CSS Base Styles ────────────────────────────────────────────────

BASE_CSS = """
/* ============================================================================
   CODYHOUSE BASE STYLES
   Maps to Streamlit's CSS variables for seamless theming
   ============================================================================ */

/* Button Base */
.ch-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--ch-space-2);
    font-family: var(--ch-font-family);
    font-weight: var(--ch-font-medium);
    border: none;
    border-radius: var(--ch-radius-md);
    cursor: pointer;
    transition: all var(--ch-transition-fast);
    white-space: nowrap;
    text-decoration: none;
    user-select: none;
}

.ch-btn:focus-visible {
    outline: none;
    box-shadow: var(--ch-shadow-focus);
}

.ch-btn:disabled,
.ch-btn--disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.ch-btn__icon {
    display: flex;
    align-items: center;
    justify-content: center;
}

.ch-btn__label {
    display: flex;
    align-items: center;
}

/* Button Sizes */
.ch-btn--sm {
    height: var(--ch-btn-height-sm);
    padding: 0 var(--ch-btn-padding-x-sm);
    font-size: var(--ch-text-sm);
    gap: var(--ch-space-1);
}

.ch-btn--md {
    height: var(--ch-btn-height-md);
    padding: 0 var(--ch-btn-padding-x-md);
    font-size: var(--ch-text-base);
    gap: var(--ch-space-2);
}

.ch-btn--lg {
    height: var(--ch-btn-height-lg);
    padding: 0 var(--ch-btn-padding-x-lg);
    font-size: var(--ch-text-lg);
    gap: var(--ch-space-3);
}

.ch-btn--full {
    width: 100%;
}

/* Button Variants */
.ch-btn--primary {
    background: var(--ch-color-primary);
    color: white;
}

.ch-btn--primary:hover:not(:disabled) {
    background: var(--ch-color-primary-hover);
}

.ch-btn--secondary {
    background: var(--ch-color-surface);
    color: var(--ch-color-text);
    border: 1px solid var(--ch-color-border);
}

.ch-btn--secondary:hover:not(:disabled) {
    background: var(--ch-color-surface-hover);
    border-color: var(--ch-color-border-strong);
}

.ch-btn--outline {
    background: transparent;
    color: var(--ch-color-primary);
    border: 1px solid var(--ch-color-primary);
}

.ch-btn--outline:hover:not(:disabled) {
    background: var(--ch-color-primary-light);
}

.ch-btn--ghost {
    background: transparent;
    color: var(--ch-color-text);
}

.ch-btn--ghost:hover:not(:disabled) {
    background: var(--ch-color-surface);
}

.ch-btn--danger {
    background: var(--ch-color-error);
    color: white;
}

.ch-btn--danger:hover:not(:disabled) {
    background: #EF4444;
}

/* Icon Base */
.ch-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: 'Material Symbols Rounded', 'Material Symbols', sans-serif;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

.ch-icon--xs { font-size: 12px; width: 12px; height: 12px; }
.ch-icon--sm { font-size: 16px; width: 16px; height: 16px; }
.ch-icon--md { font-size: 20px; width: 20px; height: 20px; }
.ch-icon--lg { font-size: 24px; width: 24px; height: 24px; }
.ch-icon--xl { font-size: 32px; width: 32px; height: 32px; }

/* Focus visible for accessibility */
:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion support */
@media (prefers-reduced-motion: reduce) {
    .ch-btn,
    .ch-icon,
    .ch-badge,
    .ch-card,
    .ch-avatar,
    .ch-toast,
    .ch-alert,
    .ch-accordion,
    .ch-tabs,
    .ch-stepper,
    .ch-tooltip,
    .ch-popover {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
}

/* Scrollbar styling */
.ch-scrollable::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

.ch-scrollable::-webkit-scrollbar-track {
    background: var(--ch-color-bg);
}

.ch-scrollable::-webkit-scrollbar-thumb {
    background: var(--ch-color-border);
    border-radius: var(--ch-radius-full);
}

.ch-scrollable::-webkit-scrollbar-thumb:hover {
    background: var(--ch-color-border-strong);
}

/* Selection styling */
.ch-selectable::selection {
    background: var(--ch-color-primary-light);
    color: var(--ch-color-primary);
}
"""


def get_base_css() -> str:
    """Get the base CSS for all CodyHouse components."""
    return BASE_CSS


# ─── Component Renderer Context Manager ──────────────────────────────────────

@contextmanager
def component_scope(key: str, css: str = ""):
    """Context manager for rendering a component with scoped CSS.
    
    Usage:
        with component_scope("my-component", custom_css) as render:
            st.html(render("<div>Content</div>"))
    
    Args:
        key: Unique component key for CSS deduplication
        css: Component-specific CSS to inject
    """
    if css:
        inject_css(css, key=f"component_{key}")
    yield lambda html: st.html(html)


# ─── Utility Functions ────────────────────────────────────────────────────────

def unique_id(prefix: str = "ch") -> str:
    """Generate a unique ID for component instances."""
    import uuid
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def merge_classes(*classes: Optional[str]) -> str:
    """Merge multiple class strings, filtering None/empty."""
    return " ".join(c for c in classes if c)


def format_attributes(**attrs) -> str:
    """Format HTML attributes from keyword arguments."""
    return " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items() if v is not None)