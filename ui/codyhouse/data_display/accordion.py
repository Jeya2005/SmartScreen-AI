# ui/codyhouse/data_display/accordion.py
"""CodyHouse Accordion Component for Streamlit.

Based on CodyHouse's Accordion component (Data Display > Accordion).
Provides accessible, animated accordion with multiple open/close modes.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id


# ─── Accordion CSS ─────────────────────────────────────────────────────────────

ACCORDION_CSS = """
/* ============================================================================
   CODYHOUSE ACCORDION
   ============================================================================ */

.ch-accordion {
    font-family: var(--ch-font-family);
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-lg);
    overflow: hidden;
    background: var(--ch-color-surface);
}

.ch-accordion__item {
    border-bottom: 1px solid var(--ch-color-border);
}

.ch-accordion__item:last-child {
    border-bottom: none;
}

/* Header/Button */
.ch-accordion__header {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--ch-space-3);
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

.ch-accordion__header:hover {
    background: var(--ch-color-surface-hover);
}

.ch-accordion__header:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: -2px;
}

.ch-accordion__title {
    flex: 1;
    text-align: left;
}

.ch-accordion__icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    color: var(--ch-color-text-muted);
    transition: transform var(--ch-transition-normal), color var(--ch-transition-fast);
}

.ch-accordion__item--open .ch-accordion__icon {
    transform: rotate(180deg);
    color: var(--ch-color-primary);
}

/* Panel */
.ch-accordion__panel {
    max-height: 0;
    overflow: hidden;
    transition: max-height var(--ch-transition-normal) ease-out, 
                padding var(--ch-transition-normal) ease-out,
                opacity var(--ch-transition-normal) ease-out;
    opacity: 0;
}

.ch-accordion__item--open .ch-accordion__panel {
    max-height: 500px; /* Sufficient for most content */
    padding: 0 var(--ch-space-5) var(--ch-space-5);
    opacity: 1;
}

.ch-accordion__content {
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text-muted);
    line-height: var(--ch-leading-relaxed);
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-accordion__icon,
    .ch-accordion__panel {
        transition: none !important;
    }
}

/* Animation for content */
@keyframes ch-accordion-fade-in {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
}

.ch-accordion__item--open .ch-accordion__content {
    animation: ch-accordion-fade-in 0.3s var(--ch-transition-normal) forwards;
}

/* Variant: flush (no outer border) */
.ch-accordion--flush {
    border: none;
    border-radius: 0;
    background: transparent;
}

.ch-accordion--flush .ch-accordion__item {
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-md);
    margin-bottom: var(--ch-space-2);
    background: var(--ch-color-surface);
}

.ch-accordion--flush .ch-accordion__item:last-child {
    margin-bottom: 0;
}

/* Variant: separated */
.ch-accordion--separated .ch-accordion__item {
    border-bottom: 1px solid var(--ch-color-border);
    border-radius: 0;
}

.ch-accordion--separated .ch-accordion__item:last-child {
    border-bottom: none;
}

/* Icon positioning */
.ch-accordion__header--icon-start .ch-accordion__icon {
    order: -1;
    margin-right: var(--ch-space-2);
}

.ch-accordion__header--icon-end .ch-accordion__icon {
    order: 1;
    margin-left: var(--ch-space-2);
}
"""


def _inject_accordion_css() -> None:
    """Inject accordion CSS once per session."""
    inject_css(ACCORDION_CSS, key="accordion")


# ─── Type Definitions ────────────────────────────────────────────────────────

AccordionVariant = Literal["default", "flush", "separated"]
AccordionMode = Literal["single", "multiple"]


# ─── Data Structure ──────────────────────────────────────────────────────────

class AccordionItem:
    """Represents a single accordion item."""
    
    def __init__(
        self,
        title: str,
        content: str,
        icon: Optional[str] = None,
        open: bool = False,
        disabled: bool = False,
        icon_position: Literal["start", "end"] = "end",
    ):
        self.title = title
        self.content = content
        self.icon = icon
        self.open = open
        self.disabled = disabled
        self.icon_position = icon_position
    
    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "content": self.content,
            "icon": self.icon,
            "open": self.open,
            "disabled": self.disabled,
            "icon_position": self.icon_position,
        }


# ─── Public API ──────────────────────────────────────────────────────────────

def accordion(
    items: list[AccordionItem],
    variant: AccordionVariant = "default",
    mode: AccordionMode = "multiple",
    key: Optional[str] = None,
) -> list[int]:
    """Render a CodyHouse accordion.
    
    Args:
        items: List of AccordionItem objects
        variant: Visual variant (default, flush, separated)
        mode: "single" (only one open at a time) or "multiple"
        key: Unique key for Streamlit state
    
    Returns:
        List of open item indices
    
    Example:
        items = [
            AccordionItem("Section 1", "Content 1", icon="expand_more"),
            AccordionItem("Section 2", "Content 2", icon="expand_more"),
        ]
        open_indices = accordion(items, mode="single")
    """
    _inject_accordion_css()
    
    state_key = f"_ch_accordion_open_{key or 'default'}"
    if state_key not in st.session_state:
        # Initialize with initially open items
        st.session_state[state_key] = [i for i, item in enumerate(items) if item.open]
    
    accordion_id = unique_id("accordion") if key is None else f"ch-accordion-{key}"
    
    # Build HTML
    html_parts = []
    
    variant_classes = {
        "default": "",
        "flush": "ch-accordion--flush",
        "separated": "ch-accordion--separated",
    }
    
    variant_class = variant_classes.get(variant, "")
    
    html_parts.append(f'<div id="{accordion_id}" class="ch-accordion {variant_class}">')
    
    open_indices = st.session_state.get(state_key, [])
    
    for i, item in enumerate(items):
        is_open = i in open_indices
        item_dict = item.to_dict()
        
        classes = ["ch-accordion__item"]
        if is_open:
            classes.append("ch-accordion__item--open")
        if item.disabled:
            classes.append("ch-accordion__item--disabled")
        
        icon_html = ""
        if item.icon:
            icon_html = f'<span class="ch-accordion__icon">{item.icon}</span>'
        
        icon_pos_class = ""
        if item.icon_position == "start":
            icon_pos_class = "ch-accordion__header--icon-start"
        elif item.icon_position == "end":
            icon_pos_class = "ch-accordion__header--icon-end"
        
        disabled_attr = " disabled" if item.disabled else ""
        
        class_str = ' '.join(classes)
        html_parts.append(f'<div class="{class_str}">')
        html_parts.append(
            f'<button class="ch-accordion__header {icon_pos_class}" '
            f'data-index="{i}" '
            f'data-mode="{mode}" '
            f'{disabled_attr} '
            f'type="button" '
            f'aria-expanded="{str(is_open).lower()}">'
            f'<span class="ch-accordion__title">{item.title}</span>'
            f'{icon_html}'
            f'</button>'
        )
        html_parts.append(f'<div class="ch-accordion__panel">')
        html_parts.append(f'<div class="ch-accordion__content">{item.content}</div>')
        html_parts.append(f'</div>')
        html_parts.append(f'</div>')
    
    html_parts.append('</div>')
    
    # JavaScript for interactivity
    js_code = f"""
    <script>
    (function() {{
        const accordion = document.getElementById('{accordion_id}');
        if (!accordion) return;
        
        const headers = accordion.querySelectorAll('.ch-accordion__header');
        const mode = '{mode}';
        const stateKey = '{state_key}';
        
        function updateState() {{
            const openItems = Array.from(accordion.querySelectorAll('.ch-accordion__item--open'))
                .map(item => parseInt(item.querySelector('.ch-accordion__header').dataset.index));
            
            window.parent.postMessage({{
                type: 'streamlit:setComponentValue',
                key: '{accordion_id}',
                value: openItems
            }}, '*');
        }}
        
        headers.forEach(header => {{
            header.addEventListener('click', function() {{
                if (this.disabled) return;
                
                const item = this.closest('.ch-accordion__item');
                const index = parseInt(this.dataset.index);
                const isOpen = item.classList.contains('ch-accordion__item--open');
                
                if (mode === 'single' && !isOpen) {{
                    // Close all other items
                    accordion.querySelectorAll('.ch-accordion__item--open').forEach(openItem => {{
                        if (openItem !== item) {{
                            openItem.classList.remove('ch-accordion__item--open');
                            openItem.querySelector('.ch-accordion__header').setAttribute('aria-expanded', 'false');
                        }}
                    }});
                }}
                
                // Toggle current item
                if (isOpen) {{
                    item.classList.remove('ch-accordion__item--open');
                    this.setAttribute('aria-expanded', 'false');
                }} else {{
                    item.classList.add('ch-accordion__item--open');
                    this.setAttribute('aria-expanded', 'true');
                }}
                
                updateState();
            }});
        }});
    }})();
    </script>
    """
    
    html = ''.join(html_parts) + js_code
    st.components.v1.html(html, height=0, scrolling=False)
    
    return st.session_state.get(state_key, [])


def simple_accordion(
    items: list[dict],
    mode: AccordionMode = "multiple",
    key: Optional[str] = None,
) -> list[int]:
    """Simplified accordion using dict items.
    
    Args:
        items: List of dicts with keys: title, content, icon, open, disabled
        mode: "single" or "multiple"
        key: Unique key
    
    Example:
        simple_accordion([
            {"title": "FAQ 1", "content": "Answer 1", "icon": "help"},
            {"title": "FAQ 2", "content": "Answer 2", "open": True},
        ])
    """
    accordion_items = [
        AccordionItem(
            title=item["title"],
            content=item["content"],
            icon=item.get("icon"),
            open=item.get("open", False),
            disabled=item.get("disabled", False),
            icon_position=item.get("icon_position", "end"),
        )
        for item in items
    ]
    return accordion(accordion_items, mode=mode, key=key)