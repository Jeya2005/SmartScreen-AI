# ui/codyhouse/layout/card.py
"""CodyHouse Card Component for Streamlit.

Based on CodyHouse's Card component (Content & Layout > Card).
Provides multiple card variants with consistent styling.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from contextlib import contextmanager
from ui.codyhouse.base import inject_css, unique_id, merge_classes, format_attributes


# ─── Card CSS ────────────────────────────────────────────────────────────────

CARD_CSS = """
/* ============================================================================
   CODYHOUSE CARD
   ============================================================================ */

.ch-card {
    display: flex;
    flex-direction: column;
    font-family: var(--ch-font-family);
    background: var(--ch-color-surface);
    border-radius: var(--ch-radius-lg);
    overflow: hidden;
    transition: all var(--ch-transition-normal);
}

/* Variants */
.ch-card--default {
    border: 1px solid var(--ch-color-border);
}

.ch-card--outlined {
    border: 1px solid var(--ch-color-border);
    background: var(--ch-color-bg);
}

.ch-card--elevated {
    border: none;
    box-shadow: var(--ch-shadow-md);
}

.ch-card--ghost {
    border: none;
    background: transparent;
}

.ch-card--surface {
    border: 1px solid var(--ch-color-border);
    background: var(--ch-color-surface);
}

.ch-card--interactive {
    cursor: pointer;
}

.ch-card--interactive:hover {
    transform: translateY(-2px);
    box-shadow: var(--ch-shadow-lg);
    border-color: var(--ch-color-primary);
}

.ch-card--elevated.ch-card--interactive:hover {
    box-shadow: var(--ch-shadow-xl);
}

/* Card Sections */
.ch-card__header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--ch-space-4);
    padding: var(--ch-card-padding-md) var(--ch-card-padding-lg);
    border-bottom: 1px solid var(--ch-color-border);
}

.ch-card--ghost .ch-card__header {
    border-bottom: none;
    padding-top: 0;
}

.ch-card__title-group {
    display: flex;
    align-items: baseline;
    gap: var(--ch-space-2);
    flex: 1;
    min-width: 0;
}

.ch-card__icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 32px;
    height: 32px;
    border-radius: var(--ch-radius-md);
    background: var(--ch-color-primary-light);
    color: var(--ch-color-primary);
}

.ch-card__icon--success { background: var(--ch-color-success-light); color: var(--ch-color-success); }
.ch-card__icon--warning { background: var(--ch-color-warning-light); color: var(--ch-color-warning); }
.ch-card__icon--error { background: var(--ch-color-error-light); color: var(--ch-color-error); }
.ch-card__icon--info { background: var(--ch-color-info-light); color: var(--ch-color-info); }

.ch-card__title {
    font-size: var(--ch-text-lg);
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-text);
    line-height: var(--ch-leading-tight);
    margin: 0;
}

.ch-card__subtitle {
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text-muted);
    line-height: var(--ch-leading-normal);
    margin: var(--ch-space-1) 0 0 0;
}

.ch-card__action {
    flex-shrink: 0;
    margin-top: -4px;
}

.ch-card__content {
    flex: 1;
    padding: var(--ch-card-padding-lg);
}

.ch-card__footer {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: var(--ch-space-2);
    padding: var(--ch-card-padding-md) var(--ch-card-padding-lg);
    border-top: 1px solid var(--ch-color-border);
    background: var(--ch-color-surface-hover);
}

.ch-card--ghost .ch-card__footer {
    border-top: none;
    background: transparent;
}

/* Card with media */
.ch-card__media {
    width: 100%;
    aspect-ratio: 16 / 9;
    object-fit: cover;
}

.ch-card__media--square {
    aspect-ratio: 1 / 1;
}

/* Stats card */
.ch-card--stats {
    flex-direction: row;
    align-items: center;
    padding: var(--ch-card-padding-lg);
}

.ch-card__stat {
    flex: 1;
    text-align: center;
    padding: 0 var(--ch-space-4);
    border-right: 1px solid var(--ch-color-border);
}

.ch-card__stat:last-child {
    border-right: none;
}

.ch-card__stat-value {
    font-size: var(--ch-text-2xl);
    font-weight: var(--ch-font-bold);
    color: var(--ch-color-text);
    line-height: var(--ch-leading-tight);
}

.ch-card__stat-label {
    font-size: var(--ch-text-xs);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: var(--ch-space-1);
}

/* Feature card */
.ch-card--feature {
    text-align: center;
    padding: var(--ch-card-padding-xl) var(--ch-card-padding-lg);
}

.ch-card__feature-icon {
    width: 56px;
    height: 56px;
    border-radius: var(--ch-radius-lg);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: var(--ch-space-4);
    font-size: 24px;
}

.ch-card__feature-icon--primary { background: var(--ch-color-primary-light); color: var(--ch-color-primary); }
.ch-card__feature-icon--success { background: var(--ch-color-success-light); color: var(--ch-color-success); }
.ch-card__feature-icon--warning { background: var(--ch-color-warning-light); color: var(--ch-color-warning); }
.ch-card__feature-icon--error { background: var(--ch-color-error-light); color: var(--ch-color-error); }
.ch-card__feature-icon--info { background: var(--ch-color-info-light); color: var(--ch-color-info); }

/* Focus visible */
.ch-card:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-card {
        transition: none;
    }
}
"""


def _inject_card_css() -> None:
    """Inject card CSS (skipped when the global bundle is already loaded)."""
    from ui.codyhouse.base import global_bundle_loaded
    if global_bundle_loaded():
        return
    inject_css(CARD_CSS, key="card")


# ─── Type Definitions ────────────────────────────────────────────────────────

CardVariant = Literal["default", "outlined", "elevated", "ghost", "surface"]
CardPadding = Literal["sm", "md", "lg", "xl"]


# ─── Public API ──────────────────────────────────────────────────────────────

@contextmanager
def card_container(
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
    icon: Optional[str] = None,
    icon_variant: Literal["primary", "success", "warning", "error", "info"] = "primary",
    variant: CardVariant = "default",
    padding: CardPadding = "md",
    interactive: bool = False,
    action: Optional[str] = None,
    action_label: Optional[str] = None,
    action_variant: Literal["primary", "secondary", "ghost"] = "secondary",
    footer_actions: Optional[list[dict]] = None,
    key: Optional[str] = None,
    **attrs
):
    """Context manager for a card container.
    
    Args:
        title: Card title
        subtitle: Optional subtitle
        icon: Material Symbols icon for header
        icon_variant: Icon color variant
        variant: Card variant (default, outlined, elevated, ghost)
        padding: Content padding size
        interactive: Add hover effects
        action: Custom action HTML for header
        action_label: Label for default action button
        action_variant: Action button variant
        footer_actions: List of footer action dicts
        key: Unique key
        **attrs: Additional HTML attributes
    
    Example:
        with card_container(title="Candidate", icon="person", variant="elevated"):
            st.write("Card content")
    """
    _inject_card_css()
    
    classes = [
        "ch-card",
        f"ch-card--{variant}",
        f"ch-card--p-{padding}",
    ]
    if interactive:
        classes.append("ch-card--interactive")
    
    card_id = unique_id("card") if key is None else f"ch-card-{key}"
    
    # Build header
    header_html = ""
    if title or icon or action or action_label:
        icon_html = ""
        if icon:
            icon_html = f'<div class="ch-card__icon ch-card__icon--{icon_variant}">{icon}</div>'
        
        title_html = ""
        if title:
            title_html = f'<h3 class="ch-card__title">{title}</h3>'
        if subtitle:
            title_html += f'<p class="ch-card__subtitle">{subtitle}</p>'
        
        action_html = action or ""
        if action_label and not action:
            action_html = f'<button class="ch-btn ch-btn--{action_variant} ch-btn--sm" type="button">{action_label}</button>'
        
        header_html = f"""
        <div class="ch-card__header">
            <div class="ch-card__title-group">
                {icon_html}
                <div>{title_html}</div>
            </div>
            <div class="ch-card__action">{action_html}</div>
        </div>
        """
    
    # Build footer
    footer_html = ""
    if footer_actions:
        actions_html = ""
        for act in footer_actions:
            variant = act.get("variant", "secondary")
            label = act.get("label", "")
            icon = act.get("icon", "")
            onclick = act.get("onclick", "")
            disabled = act.get("disabled", False)
            
            icon_html = f'<span class="ch-btn__icon">{icon}</span>' if icon else ""
            disabled_attr = " disabled" if disabled else ""
            
            actions_html += f'<button class="ch-btn ch-btn--{variant} ch-btn--sm" type="button" onclick="{onclick}"{disabled_attr}>{icon_html}{label}</button>'
        
        footer_html = f'<div class="ch-card__footer">{actions_html}</div>'
    
    # Opening tag
    class_str = ' '.join(classes)
    opening = f'<div id="{card_id}" class="{class_str}" {format_attributes(**attrs)}>'
    closing = '</div>'
    
    # Yield with render function
    content_buffer = []
    
    def render_content(content: str) -> None:
        content_buffer.append(content)
    
    try:
        yield render_content
    finally:
        content_html = ''.join(content_buffer)
        padding_class = f"ch-card__content ch-card__content--{padding}"
        
        full_html = f"""
        {opening}
            {header_html}
            <div class="{padding_class}">
                {content_html}
            </div>
            {footer_html}
        {closing}
        """
        st.html(full_html)


def card(
    title: Optional[str] = None,
    content: str = "",
    subtitle: Optional[str] = None,
    icon: Optional[str] = None,
    icon_variant: Literal["primary", "success", "warning", "error", "info"] = "primary",
    variant: CardVariant = "default",
    padding: CardPadding = "md",
    interactive: bool = False,
    action: Optional[str] = None,
    action_label: Optional[str] = None,
    action_variant: Literal["primary", "secondary", "ghost"] = "secondary",
    footer_actions: Optional[list[dict]] = None,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a complete card (non-context manager version).
    
    Args:
        title: Card title
        content: Card content HTML
        subtitle: Optional subtitle
        icon: Material Symbols icon for header
        icon_variant: Icon color variant
        variant: Card variant (default, outlined, elevated, ghost)
        padding: Content padding size
        interactive: Add hover effects
        action: Custom action HTML for header
        action_label: Label for default action button
        action_variant: Action button variant
        footer_actions: List of footer action dicts
        key: Unique key
        **attrs: Additional HTML attributes
    
    Example:
        card(title="Stats", content="<p>Data here</p>", icon="analytics", variant="elevated")
    """
    with card_container(
        title=title,
        subtitle=subtitle,
        icon=icon,
        icon_variant=icon_variant,
        variant=variant,
        padding=padding,
        interactive=interactive,
        action=action,
        action_label=action_label,
        action_variant=action_variant,
        footer_actions=footer_actions,
        key=key,
        **attrs
    ) as render:
        render(content)


def stats_card(
    stats: list[dict],
    title: Optional[str] = None,
    variant: CardVariant = "default",
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a horizontal stats card.
    
    Args:
        stats: List of dicts with keys: value, label, icon, icon_variant
        title: Optional card title
        variant: Card variant
        key: Unique key
    
    Example:
        stats_card([
            {"value": "95%", "label": "Match"},
            {"value": "12", "label": "Skills"},
            {"value": "8y", "label": "Experience"},
        ])
    """
    _inject_card_css()
    
    classes = ["ch-card", f"ch-card--{variant}", "ch-card--stats"]
    card_id = unique_id("card") if key is None else f"ch-card-{key}"
    
    stats_html = ""
    for stat in stats:
        value = stat.get("value", "")
        label = stat.get("label", "")
        icon = stat.get("icon", "")
        icon_variant = stat.get("icon_variant", "primary")
        
        icon_html = f'<div class="ch-card__feature-icon ch-card__feature-icon--{icon_variant}">{icon}</div>' if icon else ""
        
        stats_html += f"""
        <div class="ch-card__stat">
            {icon_html}
            <div class="ch-card__stat-value">{value}</div>
            <div class="ch-card__stat-label">{label}</div>
        </div>
        """
    
    header_html = ""
    if title:
        header_html = f'<div class="ch-card__header"><h3 class="ch-card__title">{title}</h3></div>'
    
    html = f"""
    <div id="{card_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        {header_html}
        <div class="ch-card__content" style="padding: 0;">
            {stats_html}
        </div>
    </div>
    """
    
    st.html(html)


def feature_card(
    title: str,
    description: str = "",
    icon: str = "",
    icon_variant: Literal["primary", "success", "warning", "error", "info"] = "primary",
    variant: CardVariant = "default",
    action_label: Optional[str] = None,
    action_onclick: Optional[str] = None,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a feature card (icon + title + description + optional action).
    
    Args:
        title: Feature title
        description: Feature description
        icon: Material Symbols icon
        icon_variant: Icon color variant
        variant: Card variant
        action_label: Optional action button label
        action_onclick: JS callback for action
        key: Unique key
    
    Example:
        feature_card("AI Screening", "Automated resume analysis", "psychology", "primary")
    """
    _inject_card_css()
    
    classes = ["ch-card", f"ch-card--{variant}", "ch-card--feature"]
    card_id = unique_id("card") if key is None else f"ch-card-{key}"
    
    icon_html = f'<div class="ch-card__feature-icon ch-card__feature-icon--{icon_variant}">{icon}</div>' if icon else ""
    
    action_html = ""
    if action_label:
        onclick = action_onclick or ""
        action_html = f'<button class="ch-btn ch-btn--primary ch-btn--sm" type="button" onclick="{onclick}">{action_label}</button>'
    
    html = f"""
    <div id="{card_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        <div class="ch-card__content">
            {icon_html}
            <h3 class="ch-card__title">{title}</h3>
            {f'<p class="ch-card__subtitle">{description}</p>' if description else ''}
            {action_html}
        </div>
    </div>
    """
    
    st.html(html)