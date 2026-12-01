# ui/codyhouse/data_display/chips_v2.py
"""CodyHouse Multi-Select Chips Component for Streamlit.

An interactive chip group component with categories, selection, and filtering.
Uses st.components.v1.html() with bi-directional communication via postMessage.
"""

from __future__ import annotations

import streamlit as st
import os
from typing import Optional, Literal
from dataclasses import dataclass, field
from ui.codyhouse.tokens import get_semantic_colors


# ─── Type Definitions ────────────────────────────────────────────────────────

ChipVariant = Literal["category", "matched", "missing", "warning", "info", "neutral"]
SelectionMode = Literal["none", "single", "multiple"]


@dataclass
class Chip:
    """Represents a single chip in a chip group."""
    label: str
    value: str
    variant: ChipVariant = "category"
    count: Optional[int] = None
    icon: Optional[str] = None
    disabled: bool = False
    removable: bool = False
    selected: bool = False
    data: dict = field(default_factory=dict)
    animate_in: bool = False


@dataclass
class ChipGroup:
    """A group of chips organized by category."""
    category: str
    chips: list[Chip]
    variant: ChipVariant = "category"
    compact: bool = False


# ─── Public API ──────────────────────────────────────────────────────────────

def chips_v2(
    groups: list[ChipGroup],
    selection_mode: SelectionMode = "multiple",
    filterable: bool = False,
    filter_placeholder: str = "Filter chips...",
    key: Optional[str] = None,
) -> list[str]:
    """Render an interactive multi-select chip group.
    
    Args:
        groups: List of ChipGroup objects
        selection_mode: "none", "single", or "multiple"
        filterable: Show filter input
        filter_placeholder: Placeholder for filter input
        key: Unique key for Streamlit
    
    Returns:
        List of selected chip values
    
    Example:
        groups = [
            ChipGroup("Programming", [
                Chip("Python", variant="matched", count=5),
                Chip("JavaScript", variant="category"),
                Chip("TypeScript", variant="category"),
            ]),
            ChipGroup("Frameworks", [
                Chip("React", variant="matched"),
                Chip("Vue", variant="category"),
            ]),
        ]
        selected = chips_v2(groups, selection_mode="multiple")
    """
    # Prepare data for frontend
    groups_data = []
    for group in groups:
        groups_data.append({
            "category": group.category,
            "chips": [
                {
                    "label": chip.label,
                    "value": chip.value,
                    "variant": chip.variant,
                    "count": chip.count,
                    "icon": chip.icon,
                    "disabled": chip.disabled,
                    "removable": chip.removable,
                    "selected": chip.selected,
                    "animateIn": chip.animate_in,
                }
                for chip in group.chips
            ],
            "variant": group.variant,
            "compact": group.compact,
        })
    
    # Initialize session state for selected values
    state_key = f"_ch_chips_v2_selected_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = []
    
    # HTML template
    html_template = r"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        * { box-sizing: border-box; }
        
        .ch-chips-v2 {
            font-family: var(--ch-font-family, 'Inter', system-ui, sans-serif);
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            padding: 4px;
        }
        
        .ch-chip-v2 {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 12px;
            font-size: 13px;
            font-weight: 500;
            border-radius: 9999px;
            border: 1px solid transparent;
            cursor: pointer;
            transition: all 150ms ease;
            user-select: none;
            white-space: nowrap;
        }
        
        .ch-chip-v2:focus-visible {
            outline: 2px solid var(--st-primary-color, #60A5FA);
            outline-offset: 2px;
        }
        
        .ch-chip-v2:hover:not(.ch-chip-v2--disabled) {
            transform: translateY(-1px);
            box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        }
        
        .ch-chip-v2--selected {
            border-width: 2px;
        }
        
        .ch-chip-v2--disabled {
            opacity: 0.4;
            cursor: not-allowed;
        }
        
        .ch-chip-v2__icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        
        .ch-chip-v2__remove {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 18px;
            height: 18px;
            border-radius: 50%;
            margin-left: 4px;
            color: inherit;
            opacity: 0.7;
            transition: all 150ms ease;
            flex-shrink: 0;
            background: transparent;
            border: none;
            cursor: pointer;
        }
        
        .ch-chip-v2__remove:hover {
            opacity: 1;
            background: rgba(0,0,0,0.1);
        }
        
        .ch-chip-v2__count {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 18px;
            height: 18px;
            padding: 0 6px;
            font-size: 10px;
            font-weight: 700;
            border-radius: 9999px;
            background: rgba(0,0,0,0.15);
            color: inherit;
        }
        
        /* Variants */
        .ch-chip-v2--category {
            background: var(--ch-color-primary-light, rgba(96,165,250,0.15));
            color: var(--ch-color-primary, #60A5FA);
            border-color: var(--ch-color-primary, #60A5FA);
        }
        
        .ch-chip-v2--category.ch-chip-v2--selected {
            background: var(--ch-color-primary, #60A5FA);
            color: white;
            border-color: var(--ch-color-primary, #60A5FA);
        }
        
        .ch-chip-v2--matched {
            background: var(--ch-color-success-light, rgba(52,211,153,0.15));
            color: var(--ch-color-success, #34D399);
            border-color: var(--ch-color-success, #34D399);
        }
        
        .ch-chip-v2--matched.ch-chip-v2--selected {
            background: var(--ch-color-success, #34D399);
            color: white;
            border-color: var(--ch-color-success, #34D399);
        }
        
        .ch-chip-v2--missing {
            background: var(--ch-color-error-light, rgba(248,113,113,0.15));
            color: var(--ch-color-error, #F87171);
            border-color: var(--ch-color-error, #F87171);
        }
        
        .ch-chip-v2--missing.ch-chip-v2--selected {
            background: var(--ch-color-error, #F87171);
            color: white;
            border-color: var(--ch-color-error, #F87171);
        }
        
        .ch-chip-v2--warning {
            background: var(--ch-color-warning-light, rgba(251,191,36,0.15));
            color: var(--ch-color-warning, #FBBF24);
            border-color: var(--ch-color-warning, #FBBF24);
        }
        
        .ch-chip-v2--warning.ch-chip-v2--selected {
            background: var(--ch-color-warning, #FBBF24);
            color: white;
            border-color: var(--ch-color-warning, #FBBF24);
        }
        
        .ch-chip-v2--info {
            background: var(--ch-color-info-light, rgba(96,165,250,0.15));
            color: var(--ch-color-info, #60A5FA);
            border-color: var(--ch-color-info, #60A5FA);
        }
        
        .ch-chip-v2--info.ch-chip-v2--selected {
            background: var(--ch-color-info, #60A5FA);
            color: white;
            border-color: var(--ch-color-info, #60A5FA);
        }
        
        .ch-chip-v2--neutral {
            background: var(--ch-color-surface, #1E2130);
            color: var(--ch-color-text, #F1F5F9);
            border-color: var(--ch-color-border, #334155);
        }
        
        .ch-chip-v2--neutral.ch-chip-v2--selected {
            background: var(--ch-color-primary, #60A5FA);
            color: white;
            border-color: var(--ch-color-primary, #60A5FA);
        }
        
        /* Group container */
        .ch-chips-v2__group {
            width: 100%;
        }
        
        .ch-chips-v2__category {
            font-size: 11px;
            font-weight: 600;
            color: var(--ch-color-text-muted, #94A3B8);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 6px;
            padding-left: 4px;
        }
        
        .ch-chips-v2--compact .ch-chips-v2__category {
            margin-bottom: 4px;
        }
        
        /* Filter input */
        .ch-chips-v2__filter {
            width: 100%;
            padding: 8px 12px;
            font-family: inherit;
            font-size: 13px;
            color: var(--ch-color-text, #F1F5F9);
            background: var(--ch-color-surface, #1E2130);
            border: 1px solid var(--ch-color-border, #334155);
            border-radius: 8px;
            margin-bottom: 12px;
            transition: border-color 150ms ease, box-shadow 150ms ease;
        }
        
        .ch-chips-v2__filter:focus {
            outline: none;
            border-color: var(--st-primary-color, #60A5FA);
            box-shadow: 0 0 0 2px var(--st-primary-color, #60A5FA);
        }
        
        .ch-chips-v2__filter::placeholder {
            color: var(--ch-color-text-muted, #94A3B8);
        }
        
        /* Reduced motion */
        @media (prefers-reduced-motion: reduce) {
            .ch-chip-v2 {
                transition: none !important;
            }
        }
        
        /* Animation */
        @keyframes ch-chip-pop {
            0% { transform: scale(0.8); opacity: 0; }
            50% { transform: scale(1.05); }
            100% { transform: scale(1); opacity: 1; }
        }
        
        .ch-chip-v2--animate-in {
            animation: ch-chip-pop 0.2s ease forwards;
        }
    </style>
</head>
<body>
    <div id="root" class="ch-chips-v2"></div>
    
    <script>
        // Component state
        let componentState = {
            groups: %GROUPS_JSON%,
            selectionMode: '%SELECTION_MODE%',
            filterable: %FILTERABLE%,
            filterPlaceholder: '%FILTER_PLACEHOLDER%',
            selectedValues: [],
            filterQuery: '',
        };
        
        const root = document.getElementById('root');
        
        // Helper: Create chip element
        function createChipElement(chip, groupIndex, chipIndex) {
            const el = document.createElement('button');
            el.className = 'ch-chip-v2';
            el.dataset.groupIndex = groupIndex;
            el.dataset.chipIndex = chipIndex;
            el.dataset.value = chip.value;
            el.type = 'button';
            
            if (chip.disabled) {
                el.classList.add('ch-chip-v2--disabled');
                el.disabled = true;
            }
            
            if (chip.selected) {
                el.classList.add('ch-chip-v2--selected');
            }
            
            el.classList.add(`ch-chip-v2--${chip.variant}`);
            
            if (chip.animateIn) {
                el.classList.add('ch-chip-v2--animate-in');
            }
            
            // Icon
            if (chip.icon) {
                const iconEl = document.createElement('span');
                iconEl.className = 'ch-chip-v2__icon';
                iconEl.innerHTML = chip.icon;
                el.appendChild(iconEl);
            }
            
            // Label
            const labelEl = document.createElement('span');
            labelEl.className = 'ch-chip-v2__label';
            labelEl.textContent = chip.label;
            el.appendChild(labelEl);
            
            // Count
            if (chip.count !== null && chip.count !== undefined) {
                const countEl = document.createElement('span');
                countEl.className = 'ch-chip-v2__count';
                countEl.textContent = chip.count;
                el.appendChild(countEl);
            }
            
            // Remove button
            if (chip.removable && !chip.disabled) {
                const removeBtn = document.createElement('button');
                removeBtn.className = 'ch-chip-v2__remove';
                removeBtn.type = 'button';
                removeBtn.innerHTML = '✕';
                removeBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    handleRemove(groupIndex, chipIndex);
                });
                el.appendChild(removeBtn);
            }
            
            // Click handler
            el.addEventListener('click', () => {
                if (chip.disabled) return;
                handleSelect(groupIndex, chipIndex);
            });
            
            return el;
        }
        
        // Render all groups
        function render() {
            root.innerHTML = '';
            
            // Filter input
            if (componentState.filterable) {
                const filterEl = document.createElement('input');
                filterEl.className = 'ch-chips-v2__filter';
                filterEl.placeholder = componentState.filterPlaceholder;
                filterEl.value = componentState.filterQuery;
                filterEl.addEventListener('input', (e) => {
                    componentState.filterQuery = e.target.value;
                    render();
                });
                root.appendChild(filterEl);
            }
            
            // Groups
            componentState.groups.forEach((group, groupIndex) => {
                const groupEl = document.createElement('div');
                groupEl.className = 'ch-chips-v2__group';
                
                // Category label
                const catEl = document.createElement('div');
                catEl.className = 'ch-chips-v2__category';
                catEl.textContent = group.category;
                groupEl.appendChild(catEl);
                
                // Chips container
                const chipsContainer = document.createElement('div');
                chipsContainer.className = 'ch-chips-v2';
                if (group.compact) {
                    chipsContainer.classList.add('ch-chips-v2--compact');
                }
                
                group.chips.forEach((chip, chipIndex) => {
                    // Filter check
                    if (componentState.filterQuery) {
                        const query = componentState.filterQuery.toLowerCase();
                        const label = chip.label.toLowerCase();
                        const cat = group.category.toLowerCase();
                        if (!label.includes(query) && !cat.includes(query)) {
                            return;
                        }
                    }
                    
                    chipsContainer.appendChild(createChipElement(chip, groupIndex, chipIndex));
                });
                
                groupEl.appendChild(chipsContainer);
                root.appendChild(groupEl);
            });
        }
        
        // Handle selection
        function handleSelect(groupIndex, chipIndex) {
            const group = componentState.groups[groupIndex];
            const chip = group.chips[chipIndex];
            
            if (componentState.selectionMode === 'single') {
                // Deselect all other chips in all groups
                componentState.groups.forEach(g => {
                    g.chips.forEach(c => {
                        if (c !== chip) {
                            c.selected = false;
                        }
                    });
                });
                chip.selected = !chip.selected;
            } else {
                chip.selected = !chip.selected;
            }
            
            // Update selected values
            updateSelectedValues();
            
            // Notify Streamlit
            sendUpdate();
            
            render();
        }
        
        // Handle remove
        function handleRemove(groupIndex, chipIndex) {
            const group = componentState.groups[groupIndex];
            group.chips.splice(chipIndex, 1);
            updateSelectedValues();
            sendUpdate();
            render();
        }
        
        // Update selected values array
        function updateSelectedValues() {
            componentState.selectedValues = [];
            componentState.groups.forEach(group => {
                group.chips.forEach(chip => {
                    if (chip.selected) {
                        componentState.selectedValues.push(chip.value);
                    }
                });
            });
        }
        
        // Send update to Streamlit
        function sendUpdate() {
            window.parent.postMessage({
                type: 'streamlit:setComponentValue',
                key: 'ch-chips-v2',
                value: componentState.selectedValues
            }, '*');
        }
        
        // Listen for messages from Streamlit
        window.addEventListener('message', (event) => {
            if (event.data && event.data.type === 'streamlit:render') {
                const data = event.data.args;
                if (data.groups) {
                    componentState.groups = data.groups;
                }
                if (data.selectionMode) {
                    componentState.selectionMode = data.selectionMode;
                }
                if (data.filterable !== undefined) {
                    componentState.filterable = data.filterable;
                }
                if (data.filterPlaceholder) {
                    componentState.filterPlaceholder = data.filterPlaceholder;
                }
                render();
            }
        });
        
        // Initial render
        render();
    </script>
</body>
</html>
"""
    
    # Import json for serialization
    import json
    
    # Prepare the HTML with substituted values
    html = html_template.replace(
        '%GROUPS_JSON%', json.dumps(groups_data)
    ).replace(
        '%SELECTION_MODE%', selection_mode
    ).replace(
        '%FILTERABLE%', str(filterable).lower()
    ).replace(
        '%FILTER_PLACEHOLDER%', filter_placeholder
    )
    
    # Render component
    selected_values = st.components.v1.html(
        html,
        height=0,
        scrolling=False,
        key=key,
    )
    
    return st.session_state.get(state_key, [])


def simple_chips_v2(
    skills: dict[str, list[str]],
    matched_skills: list[str] = None,
    missing_skills: list[str] = None,
    variant: ChipVariant = "category",
    max_per_category: int = 10,
    show_counts: bool = False,
    key: Optional[str] = None,
) -> list[str]:
    """Simplified chips_v2 for skill display with matched/missing highlighting.
    
    Args:
        skills: Dict of category -> list of skills
        matched_skills: Skills that match (shown as "matched" variant)
        missing_skills: Skills missing (shown as "missing" variant)
        variant: Default variant
        max_per_category: Max chips per category
        show_counts: Show count badges
        key: Unique key
    
    Returns:
        List of selected skills
    """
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
            
            count = 1 if show_counts else None
            
            chips_list.append(Chip(
                label=skill,
                value=skill,
                variant=chip_variant,
                count=count,
            ))
        
        if len(skill_list) > max_per_category:
            chips_list.append(Chip(
                label=f"+{len(skill_list) - max_per_category} more",
                value=f"more_{category}",
                variant="neutral",
                disabled=True,
            ))
        
        groups.append(ChipGroup(category, chips_list, variant=variant))
    
    return chips_v2(groups, selection_mode="multiple", key=key)