# ui/codyhouse/data_display/collapse.py
"""CodyHouse Collapse Component for Streamlit.

Based on CodyHouse's Collapse component (Data Display > Misc > Collapse).
Provides a simple, accessible expandable/collapsible section.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id


# ─── Collapse CSS ──────────────────────────────────────────────────────────────

COLLAPSE_CSS = """
/* ============================================================================
   CODYHOUSE COLLAPSE
   ============================================================================ */

.ch-collapse {
    font-family: var(--ch-font-family);
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-lg);
    overflow: hidden;
    background: var(--ch-color-surface);
    transition: box-shadow var(--ch-transition-fast);
}

.ch-collapse:hover {
    box-shadow: var(--ch-shadow-sm);
}

/* Header/Trigger */
.ch-collapse__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--ch-space-3);
    width: 100%;
    padding: var(--ch-space-4) var(--ch-space-5);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-base);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-text);
    background: transparent;
    border: none;
    cursor: pointer;
    text-align: left;
    transition: background var(--ch-transition-fast);
}

.ch-collapse__header:hover {
    background: var(--ch-color-surface-hover);
}

.ch-collapse__header:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: -2px;
}

.ch-collapse__title {
    flex: 1;
    text-align: left;
}

.ch-collapse__icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    color: var(--ch-color-text-muted);
    transition: transform var(--ch-transition-normal), color var(--ch-transition-fast);
}

.ch-collapse--open .ch-collapse__icon {
    transform: rotate(180deg);
    color: var(--ch-color-primary);
}

/* Panel/Content */
.ch-collapse__panel {
    max-height: 0;
    overflow: hidden;
    transition: max-height var(--ch-transition-normal) ease-out,
                padding var(--ch-transition-normal) ease-out,
                opacity var(--ch-transition-normal) ease-out;
    opacity: 0;
}

.ch-collapse--open .ch-collapse__panel {
    max-height: 1000px; /* Sufficient for most content */
    padding: 0 var(--ch-space-5) var(--ch-space-5);
    opacity: 1;
}

.ch-collapse__content {
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text-muted);
    line-height: var(--ch-leading-relaxed);
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-collapse__icon,
    .ch-collapse__panel {
        transition: none !important;
    }
}

/* Animation */
@keyframes ch-collapse-fade-in {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
}

.ch-collapse--open .ch-collapse__content {
    animation: ch-collapse-fade-in 0.3s var(--ch-transition-normal) forwards;
}

/* Variant: Borderless */
.ch-collapse--borderless {
    border: none;
    border-radius: 0;
    background: transparent;
}

.ch-collapse--borderless .ch-collapse__header {
    padding-left: 0;
    padding-right: 0;
}

/* Variant: Card */
.ch-collapse--card {
    border: none;
    background: var(--ch-color-surface);
    box-shadow: var(--ch-shadow-sm);
}

.ch-collapse--card .ch-collapse__header {
    padding: var(--ch-space-4) var(--ch-space-5);
}

/* Icon position */
.ch-collapse__header--icon-start .ch-collapse__icon {
    order: -1;
    margin-right: var(--ch-space-2);
}

.ch-collapse__header--icon-end .ch-collapse__icon {
    order: 1;
    margin-left: var(--ch-space-2);
}

/* With description */
.ch-collapse__description {
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text-muted);
    margin-top: var(--ch-space-1);
    margin-bottom: 0;
}
"""


def _inject_collapse_css() -> None:
    """Inject collapse CSS once per session."""
    inject_css(COLLAPSE_CSS, key="collapse")


# ─── Public API ──────────────────────────────────────────────────────────────

CollapseVariant = Literal["default", "borderless", "card"]


def collapse(
    title: str,
    content: str,
    icon: Optional[str] = None,
    description: Optional[str] = None,
    open: bool = False,
    variant: CollapseVariant = "default",
    icon_position: Literal["start", "end"] = "end",
    key: Optional[str] = None,
) -> bool:
    """Render a CodyHouse collapse (expandable section).
    
    Args:
        title: Collapse header title
        content: Content to show when expanded
        icon: Material Symbols icon for header
        description: Optional description under title
        open: Initial open state
        variant: Visual variant (default, borderless, card)
        icon_position: "start" or "end"
        key: Unique key for Streamlit state
    
    Returns:
        Current open state (bool)
    
    Example:
        is_open = collapse(
            "Advanced Settings",
            "Configure advanced options here...",
            icon="settings",
            description="Optional settings for power users"
        )
    """
    _inject_collapse_css()
    
    state_key = f"_ch_collapse_open_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = open
    
    collapse_id = unique_id("collapse") if key is None else f"ch-collapse-{key}"
    is_open = st.session_state[state_key]
    
    # Build HTML
    html_parts = []
    
    variant_classes = {
        "default": "",
        "borderless": "ch-collapse--borderless",
        "card": "ch-collapse--card",
    }
    
    variant_class = variant_classes.get(variant, "")
    icon_pos_class = f"ch-collapse__header--icon-{icon_position}"
    
    classes = ["ch-collapse", variant_class]
    if is_open:
        classes.append("ch-collapse--open")
    
    class_str = ' '.join(classes)
    html_parts.append(f'<div id="{collapse_id}" class="{class_str}">')
    
    icon_html = ""
    if icon:
        icon_html = f'<span class="ch-collapse__icon">{icon}</span>'
    
    desc_html = ""
    if description:
        desc_html = f'<p class="ch-collapse__description">{description}</p>'
    
    html_parts.append(
        f'<button class="ch-collapse__header {icon_pos_class}" '
        f'data-open="{str(is_open).lower()}" '
        f'type="button" '
        f'aria-expanded="{str(is_open).lower()}">'
        f'<span class="ch-collapse__title">{title}</span>'
        f'{desc_html}'
        f'{icon_html}'
        f'</button>'
    )
    
    html_parts.append(f'<div class="ch-collapse__panel">')
    html_parts.append(f'<div class="ch-collapse__content">{content}</div>')
    html_parts.append(f'</div>')
    html_parts.append(f'</div>')
    
    # JavaScript
    js_code = f"""
    <script>
    (function() {{
        const collapse = document.getElementById('{collapse_id}');
        if (!collapse) return;
        
        const header = collapse.querySelector('.ch-collapse__header');
        const stateKey = '{state_key}';
        
        function updateState(open) {{
            if (open) {{
                collapse.classList.add('ch-collapse--open');
                header.setAttribute('aria-expanded', 'true');
            }} else {{
                collapse.classList.remove('ch-collapse--open');
                header.setAttribute('aria-expanded', 'false');
            }}
            
            window.parent.postMessage({{
                type: 'streamlit:setComponentValue',
                key: '{collapse_id}',
                value: open
            }}, '*');
        }}
        
        header.addEventListener('click', function() {{
            const isOpen = collapse.classList.contains('ch-collapse--open');
            updateState(!isOpen);
        }});
        
        // Keyboard support
        header.addEventListener('keydown', function(e) {{
            if (e.key === 'Enter' || e.key === ' ') {{
                e.preventDefault();
                const isOpen = collapse.classList.contains('ch-collapse--open');
                updateState(!isOpen);
            }}
        }});
    }})();
    </script>
    """
    
    html = ''.join(html_parts) + js_code
    st.components.v1.html(html, height=0, scrolling=False)
    
    return st.session_state[state_key]


def simple_collapse(
    title: str,
    content: str,
    **kwargs
) -> bool:
    """Convenience wrapper for simple collapse."""
    return collapse(title, content, **kwargs)