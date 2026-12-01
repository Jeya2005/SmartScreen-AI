# ui/codyhouse/data_display/chips.py
"""CodyHouse Chips Component for Streamlit.

Based on CodyHouse's Chips component (Data Display > List > Chips).
Provides interactive, selectable, filterable chip groups with categories.
"""

from __future__ import annotations

import streamlit as st
import json
from typing import Optional, Literal
from ui.codyhouse.tokens import get_semantic_colors, SEMANTIC_COLORS
from ui.codyhouse.base import inject_css, unique_id, merge_classes, format_attributes


# ─── Chips CSS ────────────────────────────────────────────────────────────────

CHIPS_CSS = """
/* ============================================================================
   CODYHOUSE CHIPS
   ============================================================================ */

.ch-chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ch-space-2);
    align-items: flex-start;
}

.ch-chips--vertical {
    flex-direction: column;
    align-items: stretch;
}

.ch-chips--compact {
    gap: var(--ch-space-1);
}

/* Category header */
.ch-chips__category {
    width: 100%;
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-xs);
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: var(--ch-space-1);
    padding-left: var(--ch-space-1);
}

.ch-chips--compact .ch-chips__category {
    margin-bottom: var(--ch-space-0);
}

/* Individual Chip */
.ch-chip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--ch-space-1);
    font-family: var(--ch-font-family);
    font-weight: var(--ch-font-medium);
    border-radius: var(--ch-radius-full);
    white-space: nowrap;
    cursor: pointer;
    transition: all var(--ch-transition-fast);
    user-select: none;
    border: 1px solid transparent;
    vertical-align: middle;
}

/* Chip Sizes */
.ch-chip--sm {
    height: 28px;
    padding: 0 10px;
    font-size: 12px;
    gap: 6px;
}

.ch-chip--md {
    height: 32px;
    padding: 0 12px;
    font-size: 13px;
    gap: 8px;
}

.ch-chip--lg {
    height: 36px;
    padding: 0 16px;
    font-size: 14px;
    gap: 8px;
}

/* Chip Variants */
.ch-chip--category {
    background: var(--ch-color-primary-light);
    color: var(--ch-color-primary);
    border-color: var(--ch-color-primary);
}

.ch-chip--matched {
    background: var(--ch-color-success-light);
    color: var(--ch-color-success);
    border-color: var(--ch-color-success);
}

.ch-chip--missing {
    background: var(--ch-color-error-light);
    color: var(--ch-color-error);
    border-color: var(--ch-color-error);
}

.ch-chip--warning {
    background: var(--ch-color-warning-light);
    color: var(--ch-color-warning);
    border-color: var(--ch-color-warning);
}

.ch-chip--info {
    background: var(--ch-color-info-light);
    color: var(--ch-color-info);
    border-color: var(--ch-color-info);
}

.ch-chip--neutral {
    background: var(--ch-color-surface);
    color: var(--ch-color-text);
    border-color: var(--ch-color-border);
}

/* Chip States */
.ch-chip:hover:not(.ch-chip--disabled) {
    transform: translateY(-1px);
    box-shadow: var(--ch-shadow-sm);
}

.ch-chip:active:not(.ch-chip--disabled) {
    transform: translateY(0);
}

.ch-chip--selected {
    background: var(--ch-color-primary);
    color: white;
    border-color: var(--ch-color-primary);
}

.ch-chip--selected:hover {
    background: var(--ch-color-primary-hover);
    border-color: var(--ch-color-primary-hover);
}

.ch-chip--selected.ch-chip--matched {
    background: var(--ch-color-success);
    border-color: var(--ch-color-success);
}

.ch-chip--selected.ch-chip--missing {
    background: var(--ch-color-error);
    border-color: var(--ch-color-error);
}

.ch-chip--selected.ch-chip--warning {
    background: var(--ch-color-warning);
    border-color: var(--ch-color-warning);
}

.ch-chip--disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

/* Chip Icon */
.ch-chip__icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.ch-chip--sm .ch-chip__icon { font-size: 12px; }
.ch-chip--md .ch-chip__icon { font-size: 14px; }
.ch-chip--lg .ch-chip__icon { font-size: 16px; }

/* Chip Count Badge */
.ch-chip__count {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 18px;
    height: 18px;
    padding: 0 6px;
    font-size: 10px;
    font-weight: var(--ch-font-bold);
    border-radius: var(--ch-radius-full);
    background: rgba(0, 0, 0, 0.15);
    color: inherit;
}

.ch-chip--selected .ch-chip__count {
    background: rgba(255, 255, 255, 0.25);
}

/* Chip Remove Button */
.ch-chip__remove {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    border-radius: var(--ch-radius-full);
    margin-left: var(--ch-space-1);
    margin-right: -4px;
    color: inherit;
    opacity: 0.6;
    transition: opacity var(--ch-transition-fast), background var(--ch-transition-fast);
    flex-shrink: 0;
}

.ch-chip__remove:hover {
    opacity: 1;
    background: rgba(0, 0, 0, 0.15);
}

.ch-chip--sm .ch-chip__remove { width: 16px; height: 16px; }

/* Focus visible */
.ch-chip:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-chip {
        transition: none;
    }
}

/* Animation */
@keyframes ch-chip-pop {
    0% { transform: scale(0.8); opacity: 0; }
    50% { transform: scale(1.05); }
    100% { transform: scale(1); opacity: 1; }
}

.ch-chip--animate-in {
    animation: ch-chip-pop 0.2s var(--ch-transition-fast);
}

/* Filter input */
.ch-chips__filter {
    width: 100%;
    margin-bottom: var(--ch-space-3);
    padding: var(--ch-space-2) var(--ch-space-3);
    font-family: var(--ch-font-family);
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text);
    background: var(--ch-color-surface);
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-md);
    transition: border-color var(--ch-transition-fast), box-shadow var(--ch-transition-fast);
}

.ch-chips__filter:focus {
    outline: none;
    border-color: var(--ch-color-primary);
    box-shadow: var(--ch-shadow-focus);
}

.ch-chips__filter::placeholder {
    color: var(--ch-color-text-muted);
}
"""


def _inject_chips_css() -> None:
    """Inject chips CSS (skipped when the global bundle is already loaded)."""
    from ui.codyhouse.base import global_bundle_loaded
    if global_bundle_loaded():
        return
    inject_css(CHIPS_CSS, key="chips")


# ─── Type Definitions ────────────────────────────────────────────────────────

ChipVariant = Literal["category", "matched", "missing", "warning", "info", "neutral"]
ChipSize = Literal["sm", "md", "lg"]
SelectionMode = Literal["none", "single", "multiple"]


# ─── Data Classes ────────────────────────────────────────────────────────────

class Chip:
    """Represents a single chip in a chip group."""
    
    def __init__(
        self,
        label: str,
        value: Optional[str] = None,
        variant: ChipVariant = "category",
        count: Optional[int] = None,
        icon: Optional[str] = None,
        disabled: bool = False,
        removable: bool = False,
        data: Optional[dict] = None,
    ):
        self.label = label
        self.value = value or label
        self.variant = variant
        self.count = count
        self.icon = icon
        self.disabled = disabled
        self.removable = removable
        self.data = data or {}
        self.selected = False
    
    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "value": self.value,
            "variant": self.variant,
            "count": self.count,
            "icon": self.icon,
            "disabled": self.disabled,
            "removable": self.removable,
            "data": self.data,
            "selected": self.selected,
        }


class ChipGroup:
    """A group of chips organized by category."""
    
    def __init__(
        self,
        category: str,
        chips: list[Chip],
        variant: ChipVariant = "category",
        collapsible: bool = False,
        collapsed: bool = False,
    ):
        self.category = category
        self.chips = chips
        self.variant = variant
        self.collapsible = collapsible
        self.collapsed = collapsed
    
    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "chips": [c.to_dict() for c in self.chips],
            "variant": self.variant,
            "collapsible": self.collapsible,
            "collapsed": self.collapsed,
        }


# ─── Public API ──────────────────────────────────────────────────────────────

def chips(
    groups: list[ChipGroup],
    selection_mode: SelectionMode = "multiple",
    size: ChipSize = "md",
    compact: bool = False,
    vertical: bool = False,
    filterable: bool = False,
    filter_placeholder: str = "Filter chips...",
    max_height: Optional[str] = None,
    on_change: Optional[str] = None,
    key: Optional[str] = None,
    **attrs
) -> list[str]:
    """Render a CodyHouse chip group with selection support.
    
    Args:
        groups: List of ChipGroup objects
        selection_mode: "none", "single", or "multiple"
        size: Chip size (sm, md, lg)
        compact: Compact spacing
        vertical: Vertical layout
        filterable: Show filter input
        filter_placeholder: Placeholder for filter input
        max_height: Max height for scrollable container
        on_change: JavaScript callback on selection change
        key: Unique key for Streamlit
        **attrs: Additional HTML attributes
    
    Returns:
        List of selected chip values (via session state)
    
    Example:
        groups = [
            ChipGroup("Programming", [
                Chip("Python", variant="matched"),
                Chip("JavaScript", variant="category"),
            ]),
            ChipGroup("Frameworks", [
                Chip("React", variant="matched", count=5),
                Chip("Django", variant="category"),
            ]),
        ]
        selected = chips(groups, selection_mode="multiple")
    """
    _inject_chips_css()
    
    # Store selected values in session state
    state_key = f"_ch_chips_selected_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = []
    
    # Prepare data for rendering
    groups_data = [g.to_dict() for g in groups]
    
    # Filter logic
    filter_id = unique_id("filter")
    chips_id = unique_id("chips") if key is None else f"ch-chips-{key}"
    
    # Build HTML
    html_parts = []
    
    if filterable:
        html_parts.append(
            f'<input type="text" class="ch-chips__filter" id="{filter_id}" '
            f'placeholder="{filter_placeholder}" aria-label="Filter chips">'
        )
    
    container_classes = ["ch-chips"]
    if compact:
        container_classes.append("ch-chips--compact")
    if vertical:
        container_classes.append("ch-chips--vertical")
    
    style_attr = f' style="max-height: {max_height}; overflow-y: auto;"' if max_height else ""
    
    container_class_str = ' '.join(container_classes)
    html_parts.append(f'<div id="{chips_id}" class="{container_class_str}"{style_attr} {format_attributes(**attrs)}>')
    
    for group in groups_data:
        # Category header
        html_parts.append(f'<div class="ch-chips__category">{group["category"]}</div>')
        
        for chip in group["chips"]:
            classes = [
                "ch-chip",
                f"ch-chip--{size}",
                f"ch-chip--{chip['variant']}",
            ]
            
            if chip.get("selected"):
                classes.append("ch-chip--selected")
            if chip.get("disabled"):
                classes.append("ch-chip--disabled")
            
            chip_id = unique_id("chip")
            
            # Icon
            icon_html = ""
            if chip.get("icon"):
                icon_html = f'<span class="ch-chip__icon">{chip["icon"]}</span>'
            
            # Count
            count_html = ""
            if chip.get("count") is not None:
                count_html = f'<span class="ch-chip__count">{chip["count"]}</span>'
            
            # Remove button
            remove_html = ""
            if chip.get("removable") and not chip.get("disabled"):
                remove_html = f'<button class="ch-chip__remove" type="button" aria-label="Remove">✕</button>'
            
            class_str = ' '.join(classes)
            disabled_attr = ' disabled' if chip.get("disabled") else ""
            html_parts.append(
                f'<button id="{chip_id}" class="{class_str}" '
                f'data-value="{chip["value"]}" '
                f'data-category="{group["category"]}" '
                f'data-selected="{str(chip.get("selected", False)).lower()}" '
                f'{disabled_attr} '
                f'type="button">'
                f'{icon_html}'
                f'<span class="ch-chip__label">{chip["label"]}</span>'
                f'{count_html}'
                f'{remove_html}'
                f'</button>'
            )
    
    html_parts.append('</div>')
    
    # JavaScript for interactivity
    if selection_mode != "none":
        js_code = f"""
        <script>
        (function() {{
            const container = document.getElementById('{chips_id}');
            if (!container) return;
            
            const chips = container.querySelectorAll('.ch-chip:not(.ch-chip--disabled)');
            const selectedKey = '{state_key}';
            
            chips.forEach(chip => {{
                chip.addEventListener('click', function(e) {{
                    if (e.target.closest('.ch-chip__remove')) return;
                    
                    const value = this.dataset.value;
                    const category = this.dataset.category;
                    
                    if ('{selection_mode}' === 'single') {{
                        // Deselect all others
                        chips.forEach(c => {{
                            if (c !== this) {{
                                c.classList.remove('ch-chip--selected');
                                c.dataset.selected = 'false';
                            }}
                        }});
                        this.classList.toggle('ch-chip--selected');
                        this.dataset.selected = this.classList.contains('ch-chip--selected');
                    }} else {{
                        this.classList.toggle('ch-chip--selected');
                        this.dataset.selected = this.classList.contains('ch-chip--selected');
                    }}
                    
                    // Update Streamlit via custom event
                    const selected = Array.from(chips)
                        .filter(c => c.classList.contains('ch-chip--selected'))
                        .map(c => c.dataset.value);
                    
                    window.parent.postMessage({{
                        type: 'streamlit:setComponentValue',
                        key: '{chips_id}',
                        value: selected
                    }}, '*');
                    
                    // Call custom on_change if provided
                    {'if (typeof ' + on_change + ' === "function") ' + on_change + '(selected);' if on_change else ''}
                }});
                
                // Handle remove button
                const removeBtn = chip.querySelector('.ch-chip__remove');
                if (removeBtn) {{
                    removeBtn.addEventListener('click', function(e) {{
                        e.stopPropagation();
                        chip.remove();
                    }});
                }}
            }});
            
            // Filter functionality
            {'const filter = document.getElementById("' + filter_id + '");' if filterable else ''}
            {'filter?.addEventListener("input", function() {' if filterable else ''}
            {'    const query = this.value.toLowerCase();' if filterable else ''}
            {'    chips.forEach(chip => {' if filterable else ''}
            {'        const label = chip.querySelector(".ch-chip__label").textContent.toLowerCase();' if filterable else ''}
            {'        const category = chip.closest(".ch-chips").querySelector(".ch-chips__category")?.textContent.toLowerCase();' if filterable else ''}
            {'        const match = label.includes(query) || (category && category.includes(query));' if filterable else ''}
            {'        chip.style.display = match ? "" : "none";' if filterable else ''}
            {'    });' if filterable else ''}
            {'});' if filterable else ''}
        }})();
        </script>
        """
        html_parts.append(js_code)
    
    html = ''.join(html_parts)
    st.html(html)
    
    return st.session_state.get(state_key, [])


def skill_chips(
    skills: dict[str, list[str]],
    matched_skills: Optional[list[str]] = None,
    missing_skills: Optional[list[str]] = None,
    variant: ChipVariant = "category",
    size: ChipSize = "sm",
    max_per_category: int = 10,
    show_counts: bool = False,
    key: Optional[str] = None,
) -> None:
    """Render categorized skill chips (common pattern for resume screening).
    
    Args:
        skills: Dict of category -> list of skills
        matched_skills: Skills that match JD (shown as "matched" variant)
        missing_skills: Skills missing from JD (shown as "missing" variant)
        variant: Default variant for uncategorized skills
        size: Chip size
        max_per_category: Max chips per category before "+N more"
        show_counts: Show count badge on each chip
        key: Unique key
    
    Example:
        skill_chips(
            skills={"Programming": ["Python", "JS"], "Cloud": ["AWS"]},
            matched_skills=["Python", "AWS"],
            missing_skills=["Docker"],
        )
    """
    _inject_chips_css()
    
    matched = set(matched_skills or [])
    missing = set(missing_skills or [])
    
    groups = []
    for category, skill_list in skills.items():
        if not skill_list:
            continue
        
        chips_list = []
        for i, skill in enumerate(skill_list[:max_per_category]):
            if skill in matched:
                chip_variant = "matched"
            elif skill in missing:
                chip_variant = "missing"
            else:
                chip_variant = variant
            
            count = None
            if show_counts:
                count = 1  # Could be enhanced with actual counts
            
            chips_list.append(Chip(
                label=skill,
                value=skill,
                variant=chip_variant,
                count=count,
            ))
        
        if len(skill_list) > max_per_category:
            # Add "+N more" chip
            chips_list.append(Chip(
                label=f"+{len(skill_list) - max_per_category} more",
                value=f"more_{category}",
                variant="neutral",
                disabled=True,
            ))
        
        groups.append(ChipGroup(category, chips_list, variant=variant))
    
    chips(groups, selection_mode="none", size=size, key=key)


# ─── Simple Chip Rendering (non-interactive) ────────────────────────────────

def chip(
    label: str,
    variant: ChipVariant = "category",
    size: ChipSize = "md",
    count: Optional[int] = None,
    icon: Optional[str] = None,
    selected: bool = False,
    disabled: bool = False,
    removable: bool = False,
    on_remove: Optional[str] = None,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a single chip (non-interactive or with custom JS).
    
    Args:
        label: Chip text
        variant: Visual variant
        size: Chip size
        count: Optional count badge
        icon: Material Symbols icon
        selected: Whether chip appears selected
        disabled: Whether chip is disabled
        removable: Show remove button
        on_remove: JS callback for remove
        key: Unique key
        **attrs: Additional HTML attributes
    """
    _inject_chips_css()
    
    classes = [
        "ch-chip",
        f"ch-chip--{size}",
        f"ch-chip--{variant}",
    ]
    if selected:
        classes.append("ch-chip--selected")
    if disabled:
        classes.append("ch-chip--disabled")
    
    chip_id = unique_id("chip") if key is None else f"ch-chip-{key}"
    
    icon_html = f'<span class="ch-chip__icon">{icon}</span>' if icon else ""
    count_html = f'<span class="ch-chip__count">{count}</span>' if count is not None else ""
    remove_html = ""
    if removable and not disabled:
        remove_js = on_remove or f"this.closest('.ch-chip').remove()"
        remove_html = f'<button class="ch-chip__remove" type="button" onclick="{remove_js}" aria-label="Remove">✕</button>'
    
    html = f"""
    <span id="{chip_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        {icon_html}
        <span class="ch-chip__label">{label}</span>
        {count_html}
        {remove_html}
    </span>
    """
    
    st.html(html)