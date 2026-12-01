# ui/codyhouse/data_display/tabs.py
"""CodyHouse Tabs Component for Streamlit.

Based on CodyHouse's Tabs component (Data Display > Tabs).
Provides accessible, animated tabs with multiple variants.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id


# ─── Tabs CSS ──────────────────────────────────────────────────────────────────

TABS_CSS = """
/* ============================================================================
   CODYHOUSE TABS
   ============================================================================ */

.ch-tabs {
    font-family: var(--ch-font-family);
}

/* Tab List */
.ch-tabs__list {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ch-space-1);
    border-bottom: 2px solid var(--ch-color-border);
    margin-bottom: var(--ch-space-4);
    padding-bottom: 0;
}

/* Tab Button */
.ch-tabs__tab {
    display: inline-flex;
    align-items: center;
    gap: var(--ch-space-2);
    padding: var(--ch-space-2) var(--ch-space-4);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-sm);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-text-muted);
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: var(--ch-radius-md) var(--ch-radius-md) 0 0;
    cursor: pointer;
    transition: all var(--ch-transition-fast);
    white-space: nowrap;
    margin-bottom: -2px; /* Align with border */
}

.ch-tabs__tab:hover:not(:disabled) {
    color: var(--ch-color-text);
    background: var(--ch-color-surface-hover);
}

.ch-tabs__tab:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

.ch-tabs__tab--active {
    color: var(--ch-color-primary);
    border-bottom-color: var(--ch-color-primary);
    background: var(--ch-color-primary-light);
}

.ch-tabs__tab--disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

/* Tab Icon */
.ch-tabs__tab-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

/* Tab Badge */
.ch-tabs__tab-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 18px;
    height: 18px;
    padding: 0 6px;
    font-size: 10px;
    font-weight: var(--ch-font-bold);
    color: var(--ch-color-primary);
    background: var(--ch-color-primary-light);
    border-radius: var(--ch-radius-full);
}

.ch-tabs__tab--active .ch-tabs__tab-badge {
    color: white;
    background: var(--ch-color-primary);
}

/* Tab Panels */
.ch-tabs__panel {
    display: none;
    animation: ch-tabs-fade-in 0.2s var(--ch-transition-normal) forwards;
}

.ch-tabs__panel--active {
    display: block;
}

@keyframes ch-tabs-fade-in {
    from { opacity: 0; transform: translateY(4px); }
    to { opacity: 1; transform: translateY(0); }
}

/* Variant: Pills */
.ch-tabs--pills .ch-tabs__list {
    border-bottom: none;
    background: var(--ch-color-surface);
    padding: var(--ch-space-1);
    border-radius: var(--ch-radius-lg);
}

.ch-tabs--pills .ch-tabs__tab {
    border: none;
    border-radius: var(--ch-radius-md);
    margin-bottom: 0;
}

.ch-tabs--pills .ch-tabs__tab--active {
    background: var(--ch-color-primary);
    color: white;
    box-shadow: var(--ch-shadow-sm);
}

.ch-tabs--pills .ch-tabs__tab:hover:not(:disabled):not(.ch-tabs__tab--active) {
    background: var(--ch-color-surface-hover);
    color: var(--ch-color-text);
}

/* Variant: Underline */
.ch-tabs--underline .ch-tabs__list {
    border-bottom: 2px solid var(--ch-color-border);
}

.ch-tabs--underline .ch-tabs__tab {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    margin-bottom: -2px;
    padding-bottom: var(--ch-space-3);
}

.ch-tabs--underline .ch-tabs__tab--active {
    background: transparent;
    border-bottom-color: var(--ch-color-primary);
}

/* Variant: Boxed */
.ch-tabs--boxed .ch-tabs__list {
    border: none;
    background: transparent;
}

.ch-tabs--boxed .ch-tabs__tab {
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-md);
    margin-bottom: var(--ch-space-1);
    background: var(--ch-color-surface);
}

.ch-tabs--boxed .ch-tabs__tab--active {
    background: var(--ch-color-primary);
    border-color: var(--ch-color-primary);
    color: white;
}

.ch-tabs--boxed .ch-tabs__tab:hover:not(:disabled):not(.ch-tabs__tab--active) {
    background: var(--ch-color-surface-hover);
    border-color: var(--ch-color-border-strong);
}

/* Vertical Tabs */
.ch-tabs--vertical {
    display: flex;
    gap: var(--ch-space-4);
}

.ch-tabs--vertical .ch-tabs__list {
    flex-direction: column;
    border-bottom: none;
    border-right: 2px solid var(--ch-color-border);
    min-width: 200px;
    padding-right: var(--ch-space-4);
    margin-bottom: 0;
}

.ch-tabs--vertical .ch-tabs__tab {
    border: none;
    border-right: 2px solid transparent;
    border-radius: var(--ch-radius-md) 0 0 var(--ch-radius-md);
    margin-right: -2px;
    margin-bottom: var(--ch-space-1);
    justify-content: flex-start;
}

.ch-tabs--vertical .ch-tabs__tab--active {
    background: var(--ch-color-primary-light);
    border-right-color: var(--ch-color-primary);
    color: var(--ch-color-primary);
}

.ch-tabs--vertical .ch-tabs__panels {
    flex: 1;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-tabs__tab,
    .ch-tabs__panel {
        transition: none !important;
    }
}

/* Indicator (for line/underline variants) */
.ch-tabs__indicator {
    position: absolute;
    bottom: 0;
    left: 0;
    height: 2px;
    background: var(--ch-color-primary);
    border-radius: 2px 2px 0 0;
    transition: transform var(--ch-transition-normal), width var(--ch-transition-normal);
    pointer-events: none;
}
"""


def _inject_tabs_css() -> None:
    """Inject tabs CSS once per session."""
    inject_css(TABS_CSS, key="tabs")


# ─── Type Definitions ────────────────────────────────────────────────────────

TabsVariant = Literal["default", "pills", "underline", "boxed"]
TabsOrientation = Literal["horizontal", "vertical"]


# ─── Data Structure ──────────────────────────────────────────────────────────

class TabItem:
    """Represents a single tab."""
    
    def __init__(
        self,
        label: str,
        content: str,
        icon: Optional[str] = None,
        badge: Optional[str] = None,
        disabled: bool = False,
    ):
        self.label = label
        self.content = content
        self.icon = icon
        self.badge = badge
        self.disabled = disabled
    
    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "content": self.content,
            "icon": self.icon,
            "badge": self.badge,
            "disabled": self.disabled,
        }


# ─── Public API ──────────────────────────────────────────────────────────────

def tabs(
    items: list[TabItem],
    variant: TabsVariant = "default",
    orientation: TabsOrientation = "horizontal",
    default_index: int = 0,
    key: Optional[str] = None,
) -> int:
    """Render CodyHouse tabs.
    
    Args:
        items: List of TabItem objects
        variant: Visual variant (default, pills, underline, boxed)
        orientation: "horizontal" or "vertical"
        default_index: Initially active tab index
        key: Unique key for Streamlit state
    
    Returns:
        Active tab index
    
    Example:
        tabs([
            TabItem("Overview", "Content 1", icon="info"),
            TabItem("Details", "Content 2", badge="3"),
            TabItem("Settings", "Content 3"),
        ], variant="pills")
    """
    _inject_tabs_css()
    
    state_key = f"_ch_tabs_active_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = max(0, min(default_index, len(items) - 1))
    
    tabs_id = unique_id("tabs") if key is None else f"ch-tabs-{key}"
    active_index = st.session_state[state_key]
    
    # Build HTML
    html_parts = []
    
    variant_classes = {
        "default": "",
        "pills": "ch-tabs--pills",
        "underline": "ch-tabs--underline",
        "boxed": "ch-tabs--boxed",
    }
    
    orientation_class = "ch-tabs--vertical" if orientation == "vertical" else ""
    variant_class = variant_classes.get(variant, "")
    
    container_classes = ["ch-tabs"]
    if variant_class:
        container_classes.append(variant_class)
    if orientation_class:
        container_classes.append(orientation_class)
    
    container_class_str = ' '.join(container_classes)
    html_parts.append(f'<div id="{tabs_id}" class="{container_class_str}">')
    
    # Tab List
    html_parts.append('<div class="ch-tabs__list" role="tablist">')
    
    for i, item in enumerate(items):
        is_active = i == active_index
        item_dict = item.to_dict()
        
        tab_classes = ["ch-tabs__tab"]
        if is_active:
            tab_classes.append("ch-tabs__tab--active")
        if item.disabled:
            tab_classes.append("ch-tabs__tab--disabled")
        
        icon_html = ""
        if item.icon:
            icon_html = f'<span class="ch-tabs__tab-icon">{item.icon}</span>'
        
        badge_html = ""
        if item.badge:
            badge_html = f'<span class="ch-tabs__tab-badge">{item.badge}</span>'
        
        disabled_attr = " disabled" if item.disabled else ""
        
        tab_class_str = ' '.join(tab_classes)
        html_parts.append(
            f'<button class="{tab_class_str}" '
            f'data-index="{i}" '
            f'role="tab" '
            f'aria-selected="{str(is_active).lower()}" '
            f'aria-controls="{tabs_id}-panel-{i}" '
            f'id="{tabs_id}-tab-{i}" '
            f'{disabled_attr} '
            f'type="button">'
            f'{icon_html}'
            f'<span class="ch-tabs__tab-label">{item.label}</span>'
            f'{badge_html}'
            f'</button>'
        )
    
    html_parts.append('</div>')
    
    # Panels
    html_parts.append('<div class="ch-tabs__panels">')
    
    for i, item in enumerate(items):
        is_active = i == active_index
        panel_classes = ["ch-tabs__panel"]
        if is_active:
            panel_classes.append("ch-tabs__panel--active")
        
        panel_class_str = ' '.join(panel_classes)
        html_parts.append(
            f'<div id="{tabs_id}-panel-{i}" '
            f'class="{panel_class_str}" '
            f'role="tabpanel" '
            f'aria-labelledby="{tabs_id}-tab-{i}" '
            f'aria-hidden="{str(not is_active).lower()}">'
            f'{item.content}'
            f'</div>'
        )
    
    html_parts.append('</div>')  # panels
    html_parts.append('</div>')  # tabs container
    
    # JavaScript for interactivity
    js_code = f"""
    <script>
    (function() {{
        const tabs = document.getElementById('{tabs_id}');
        if (!tabs) return;
        
        const tabButtons = tabs.querySelectorAll('.ch-tabs__tab');
        const panels = tabs.querySelectorAll('.ch-tabs__panel');
        const stateKey = '{state_key}';
        
        function activateTab(index) {{
            // Update tabs
            tabButtons.forEach((btn, i) => {{
                if (i === index) {{
                    btn.classList.add('ch-tabs__tab--active');
                    btn.setAttribute('aria-selected', 'true');
                }} else {{
                    btn.classList.remove('ch-tabs__tab--active');
                    btn.setAttribute('aria-selected', 'false');
                }}
            }});
            
            // Update panels
            panels.forEach((panel, i) => {{
                if (i === index) {{
                    panel.classList.add('ch-tabs__panel--active');
                    panel.setAttribute('aria-hidden', 'false');
                }} else {{
                    panel.classList.remove('ch-tabs__panel--active');
                    panel.setAttribute('aria-hidden', 'true');
                }}
            }});
            
            // Notify Streamlit
            window.parent.postMessage({{
                type: 'streamlit:setComponentValue',
                key: '{tabs_id}',
                value: index
            }}, '*');
        }}
        
        tabButtons.forEach((btn, i) => {{
            btn.addEventListener('click', function() {{
                if (this.disabled) return;
                activateTab(i);
            }});
            
            // Keyboard navigation
            btn.addEventListener('keydown', function(e) {{
                let newIndex = i;
                if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {{
                    e.preventDefault();
                    newIndex = (i + 1) % tabButtons.length;
                }} else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {{
                    e.preventDefault();
                    newIndex = (i - 1 + tabButtons.length) % tabButtons.length;
                }} else if (e.key === 'Home') {{
                    e.preventDefault();
                    newIndex = 0;
                }} else if (e.key === 'End') {{
                    e.preventDefault();
                    newIndex = tabButtons.length - 1;
                }}
                
                if (newIndex !== i) {{
                    const nextBtn = tabButtons[newIndex];
                    if (!nextBtn.disabled) {{
                        nextBtn.focus();
                        activateTab(newIndex);
                    }}
                }}
            }});
        }});
    }})();
    </script>
    """
    
    html = ''.join(html_parts) + js_code
    st.components.v1.html(html, height=0, scrolling=False)
    
    return st.session_state[state_key]


def simple_tabs(
    items: list[dict],
    variant: TabsVariant = "default",
    orientation: TabsOrientation = "horizontal",
    default_index: int = 0,
    key: Optional[str] = None,
) -> int:
    """Simplified tabs using dict items.
    
    Args:
        items: List of dicts with keys: label, content, icon, badge, disabled
        variant: Visual variant
        orientation: "horizontal" or "vertical"
        default_index: Initial active tab
        key: Unique key
    
    Example:
        simple_tabs([
            {"label": "Tab 1", "content": "Content 1", "icon": "home"},
            {"label": "Tab 2", "content": "Content 2", "badge": "3"},
        ], variant="pills")
    """
    tab_items = [
        TabItem(
            label=item["label"],
            content=item["content"],
            icon=item.get("icon"),
            badge=item.get("badge"),
            disabled=item.get("disabled", False),
        )
        for item in items
    ]
    return tabs(tab_items, variant=variant, orientation=orientation, default_index=default_index, key=key)