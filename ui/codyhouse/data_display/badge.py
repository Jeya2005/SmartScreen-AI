# ui/codyhouse/data_display/badge.py
"""CodyHouse Badge Component for Streamlit.

Based on CodyHouse's Badge component (Data Display > Misc > Badge).
Provides semantic badges with variants, sizes, dots, and icons.
"""

from __future__ import annotations

import html
import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.tokens import get_semantic_colors, SEMANTIC_COLORS
from ui.codyhouse.base import inject_css, unique_id, merge_classes, format_attributes


# ─── Badge CSS ────────────────────────────────────────────────────────────────

BADGE_CSS = """
/* ============================================================================
   CODYHOUSE BADGE
   ============================================================================ */

.ch-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--ch-space-1);
    font-family: var(--ch-font-family);
    font-weight: var(--ch-font-medium);
    border-radius: var(--ch-radius-full);
    white-space: nowrap;
    user-select: none;
    vertical-align: middle;
    transition: all var(--ch-transition-fast);
}

/* Sizes */
.ch-badge--xs {
    height: 16px;
    padding: 0 var(--ch-space-1);
    font-size: 10px;
    gap: 4px;
}

.ch-badge--sm {
    height: var(--ch-badge-height-sm);
    padding: 0 var(--ch-badge-padding-x-sm);
    font-size: var(--ch-text-xs);
    gap: var(--ch-space-1);
}

.ch-badge--md {
    height: var(--ch-badge-height-md);
    padding: 0 var(--ch-badge-padding-x-md);
    font-size: var(--ch-text-sm);
    gap: var(--ch-space-1);
}

.ch-badge--lg {
    height: var(--ch-badge-height-lg);
    padding: 0 var(--ch-badge-padding-x-lg);
    font-size: var(--ch-text-base);
    gap: var(--ch-space-2);
}

/* Variants - using semantic color tokens */
.ch-badge--matched {
    background: var(--ch-color-success-light);
    color: var(--ch-color-success);
    border: 1px solid var(--ch-color-success);
}

.ch-badge--missing {
    background: var(--ch-color-error-light);
    color: var(--ch-color-error);
    border: 1px solid var(--ch-color-error);
}

.ch-badge--category {
    background: var(--ch-color-primary-light);
    color: var(--ch-color-primary);
    border: 1px solid var(--ch-color-primary);
}

.ch-badge--warning {
    background: var(--ch-color-warning-light);
    color: var(--ch-color-warning);
    border: 1px solid var(--ch-color-warning);
}

.ch-badge--info {
    background: var(--ch-color-info-light);
    color: var(--ch-color-info);
    border: 1px solid var(--ch-color-info);
}

.ch-badge--neutral {
    background: var(--ch-color-surface);
    color: var(--ch-color-text-muted);
    border: 1px solid var(--ch-color-border);
}

.ch-badge--muted {
    background: var(--ch-color-surface);
    color: var(--ch-color-text-subtle);
    border: 1px solid var(--ch-color-border);
}

/* Dot indicator */
.ch-badge__dot {
    display: inline-flex;
    width: 6px;
    height: 6px;
    border-radius: var(--ch-radius-full);
    flex-shrink: 0;
}

.ch-badge--xs .ch-badge__dot { width: 4px; height: 4px; }
.ch-badge--lg .ch-badge__dot { width: 8px; height: 8px; }

.ch-badge--matched .ch-badge__dot { background: var(--ch-color-success); }
.ch-badge--missing .ch-badge__dot { background: var(--ch-color-error); }
.ch-badge--category .ch-badge__dot { background: var(--ch-color-primary); }
.ch-badge--warning .ch-badge__dot { background: var(--ch-color-warning); }
.ch-badge--info .ch-badge__dot { background: var(--ch-color-info); }
.ch-badge--neutral .ch-badge__dot { background: var(--ch-color-text-muted); }
.ch-badge--muted .ch-badge__dot { background: var(--ch-color-text-subtle); }

/* Icon */
.ch-badge__icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.ch-badge--xs .ch-badge__icon { font-size: 10px; }
.ch-badge--sm .ch-badge__icon { font-size: 12px; }
.ch-badge--md .ch-badge__icon { font-size: 14px; }
.ch-badge--lg .ch-badge__icon { font-size: 16px; }

/* Clickable badge */
.ch-badge--clickable {
    cursor: pointer;
}

.ch-badge--clickable:hover {
    transform: scale(1.02);
    box-shadow: var(--ch-shadow-sm);
}

/* Removable badge */
.ch-badge__remove {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: var(--ch-radius-full);
    margin-left: var(--ch-space-1);
    margin-right: calc(var(--ch-badge-padding-x-sm) * -1);
    color: inherit;
    opacity: 0.7;
    transition: opacity var(--ch-transition-fast), background var(--ch-transition-fast);
}

.ch-badge__remove:hover {
    opacity: 1;
    background: rgba(0, 0, 0, 0.1);
}

.ch-badge--xs .ch-badge__remove { width: 14px; height: 14px; }
.ch-badge--lg .ch-badge__remove { width: 20px; height: 20px; }

/* Focus visible */
.ch-badge:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-badge {
        transition: none;
    }
}

/* Animation for new badges */
@keyframes ch-badge-pop {
    0% { transform: scale(0.8); opacity: 0; }
    50% { transform: scale(1.05); }
    100% { transform: scale(1); opacity: 1; }
}

.ch-badge--animate-in {
    animation: ch-badge-pop 0.2s var(--ch-transition-fast);
}
"""


def _inject_badge_css() -> None:
    """Inject badge CSS (skipped when the global bundle is already loaded)."""
    from ui.codyhouse.base import global_bundle_loaded
    if global_bundle_loaded():
        return
    inject_css(BADGE_CSS, key="badge")


# ─── Type Definitions ────────────────────────────────────────────────────────

BadgeVariant = Literal["matched", "missing", "category", "warning", "info", "neutral", "muted"]
BadgeSize = Literal["xs", "sm", "md", "lg"]


# ─── Public API ──────────────────────────────────────────────────────────────

def badge(
    text: str,
    variant: str = "neutral",
    size: BadgeSize = "md",
    icon: Optional[str] = None,
    dot: bool = False,
    dot_color: Optional[str] = None,
    removable: bool = False,
    on_remove: Optional[str] = None,
    clickable: bool = False,
    animate_in: bool = False,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a CodyHouse badge.
    
    Args:
        text: Badge text content
        variant: Semantic variant (matched, missing, category, warning, info, neutral, muted)
        size: Badge size (xs, sm, md, lg)
        icon: Material Symbols icon name
        dot: Show colored dot indicator
        dot_color: Custom dot color (overrides variant)
        removable: Show remove button
        on_remove: JavaScript callback for remove (e.g., "handleRemove('skill')")
        clickable: Add clickable hover effect
        animate_in: Animate on mount
        key: Unique key for Streamlit
        **attrs: Additional HTML attributes
    
    Example:
        badge("Python", variant="category", icon="code")
        badge("Matched", variant="matched", dot=True)
        badge("React", variant="missing", removable=True, on_remove="removeSkill('React')")
    """
    _inject_badge_css()
    
    classes = [
        "ch-badge",
        f"ch-badge--{size}",
        f"ch-badge--{variant}",
    ]
    if clickable:
        classes.append("ch-badge--clickable")
    if removable:
        classes.append("ch-badge--removable")
    if animate_in:
        classes.append("ch-badge--animate-in")
    
    badge_id = unique_id("badge") if key is None else f"ch-badge-{key}"
    
    # Icon
    icon_html = ""
    if icon:
        icon_html = f'<span class="ch-badge__icon">{icon}</span>'
    
    # Dot
    dot_html = ""
    if dot:
        dot_style = f' style="background: {dot_color};"' if dot_color else ""
        dot_html = f'<span class="ch-badge__dot"{dot_style}></span>'
    
    # Remove button
    remove_html = ""
    if removable:
        remove_js = on_remove or f"this.closest('.ch-badge').remove()"
        remove_html = f'<button class="ch-badge__remove" type="button" onclick="{remove_js}" aria-label="Remove">✕</button>'

    badge_html = f"""
    <span id="{badge_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        {dot_html}
        {icon_html}
        <span class="ch-badge__text">{html.escape(text)}</span>
        {remove_html}
    </span>
    """

    st.html(badge_html)


def badge_inline(
    *badges: tuple[str, str],
    size: BadgeSize = "md",
    gap: str = "space-1",
    **kwargs
) -> None:
    """Render multiple badges inline with consistent spacing.
    
    Args:
        *badges: Tuples of (text, variant)
        size: Badge size for all
        gap: Spacing between badges
        **kwargs: Additional args passed to badge()
    
    Example:
        badge_inline(("Python", "category"), ("React", "matched"), ("Docker", "missing"))
    """
    _inject_badge_css()
    
    badge_htmls = []
    for text, variant in badges:
        badge_htmls.append(
            f'<span class="ch-badge ch-badge--{size} ch-badge--{variant}">{html.escape(text)}</span>'
        )
    
    gap_class = f"ch-gap-{gap}" if gap.startswith("space-") else ""
    
    html_content = f"""
    <div class="ch-badge-inline {gap_class}" style="display: inline-flex; flex-wrap: wrap; gap: var(--ch-{gap});">
        {''.join(badge_htmls)}
    </div>
    """
    
    st.html(html_content)