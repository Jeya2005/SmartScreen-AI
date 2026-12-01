# ui/codyhouse/navigation/stepper.py
"""CodyHouse Steps Wizard Component for Streamlit.

Based on CodyHouse's Steps component (Navigation > Steps).
Provides a visual stepper for multi-step flows with horizontal/vertical layouts.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id


# ─── Steps CSS ────────────────────────────────────────────────────────────────

STEPS_CSS = """
/* ============================================================================
   CODYHOUSE STEPS / WIZARD
   ============================================================================ */

.ch-stepper {
    font-family: var(--ch-font-family);
}

/* Horizontal Stepper */
.ch-stepper--horizontal {
    display: flex;
    align-items: flex-start;
    gap: 0;
}

.ch-stepper--horizontal .ch-stepper__step {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    position: relative;
    padding: var(--ch-space-4) var(--ch-space-2);
    min-width: 120px;
}

.ch-stepper--horizontal .ch-stepper__step:not(:last-child)::after {
    content: "";
    position: absolute;
    top: 24px;
    right: -50%;
    width: 100%;
    height: 2px;
    background: var(--ch-color-border);
    z-index: 0;
}

.ch-stepper--horizontal .ch-stepper__step--completed:not(:last-child)::after {
    background: var(--ch-color-success);
}

/* Vertical Stepper */
.ch-stepper--vertical {
    display: flex;
    flex-direction: column;
    gap: var(--ch-space-4);
}

.ch-stepper--vertical .ch-stepper__step {
    display: flex;
    align-items: flex-start;
    gap: var(--ch-space-4);
    position: relative;
    padding-left: 36px;
}

.ch-stepper--vertical .ch-stepper__step:not(:last-child)::before {
    content: "";
    position: absolute;
    top: 56px;
    left: 11px;
    width: 2px;
    height: calc(100% + var(--ch-space-4));
    background: var(--ch-color-border);
    z-index: 0;
}

.ch-stepper--vertical .ch-stepper__step--completed:not(:last-child)::before {
    background: var(--ch-color-success);
}

/* Step Circle */
.ch-stepper__circle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 48px;
    height: 48px;
    border-radius: var(--ch-radius-full);
    font-weight: var(--ch-font-bold);
    font-size: var(--ch-text-base);
    color: var(--ch-color-text-muted);
    background: var(--ch-color-surface);
    border: 2px solid var(--ch-color-border);
    transition: all var(--ch-transition-normal);
    z-index: 1;
}

.ch-stepper--vertical .ch-stepper__circle {
    width: 24px;
    height: 24px;
    font-size: var(--ch-text-sm);
}

/* Step States */
.ch-stepper__step--pending .ch-stepper__circle {
    color: var(--ch-color-text-muted);
    border-color: var(--ch-color-border);
    background: var(--ch-color-surface);
}

.ch-stepper__step--active .ch-stepper__circle {
    color: var(--ch-color-primary);
    border-color: var(--ch-color-primary);
    background: var(--ch-color-primary-light);
    box-shadow: 0 0 0 4px var(--ch-color-primary-light);
}

.ch-stepper__step--completed .ch-stepper__circle {
    color: white;
    border-color: var(--ch-color-success);
    background: var(--ch-color-success);
}

.ch-stepper__step--error .ch-stepper__circle {
    color: white;
    border-color: var(--ch-color-error);
    background: var(--ch-color-error);
}

.ch-stepper__step--disabled .ch-stepper__circle {
    opacity: 0.4;
    cursor: not-allowed;
}

/* Completed checkmark */
.ch-stepper__step--completed .ch-stepper__circle::after {
    content: "✓";
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

/* Error icon */
.ch-stepper__step--error .ch-stepper__circle::after {
    content: "✕";
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

/* Step Label */
.ch-stepper__label {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--ch-space-1);
    margin-top: var(--ch-space-3);
    text-align: center;
}

.ch-stepper--vertical .ch-stepper__label {
    align-items: flex-start;
    margin-top: 0;
    text-align: left;
}

/* Step Title */
.ch-stepper__title {
    font-size: var(--ch-text-sm);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-text);
    line-height: var(--ch-leading-tight);
}

/* Step Description */
.ch-stepper__description {
    font-size: var(--ch-text-xs);
    color: var(--ch-color-text-muted);
    line-height: var(--ch-leading-normal);
}

/* Step State Classes on Label */
.ch-stepper__step--pending .ch-stepper__title {
    color: var(--ch-color-text-muted);
}

.ch-stepper__step--active .ch-stepper__title {
    color: var(--ch-color-primary);
}

.ch-stepper__step--completed .ch-stepper__title {
    color: var(--ch-color-success);
}

.ch-stepper__step--error .ch-stepper__title {
    color: var(--ch-color-error);
}

/* Step Actions (for clickable steps) */
.ch-stepper__step--clickable .ch-stepper__circle {
    cursor: pointer;
}

.ch-stepper__step--clickable .ch-stepper__circle:hover {
    transform: scale(1.05);
}

/* Progress bar variant */
.ch-stepper--progress {
    display: flex;
    align-items: center;
    gap: var(--ch-space-4);
}

.ch-stepper--progress .ch-stepper__progress-bar {
    flex: 1;
    height: 4px;
    background: var(--ch-color-border);
    border-radius: var(--ch-radius-full);
    overflow: hidden;
}

.ch-stepper--progress .ch-stepper__progress-fill {
    height: 100%;
    background: var(--ch-color-primary);
    border-radius: var(--ch-radius-full);
    transition: width var(--ch-transition-normal);
}

/* Responsive */
@media (max-width: 640px) {
    .ch-stepper--horizontal {
        flex-direction: column;
        gap: var(--ch-space-4);
    }
    
    .ch-stepper--horizontal .ch-stepper__step {
        flex-direction: row;
        align-items: center;
        gap: var(--ch-space-4);
        padding: var(--ch-space-3) var(--ch-space-4);
        min-width: auto;
    }
    
    .ch-stepper--horizontal .ch-stepper__step:not(:last-child)::after {
        display: none;
    }
    
    .ch-stepper--horizontal .ch-stepper__label {
        align-items: flex-start;
        text-align: left;
        margin-top: 0;
    }
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-stepper__circle,
    .ch-stepper__progress-fill {
        transition: none !important;
    }
}

/* Animation */
@keyframes ch-stepper-pulse {
    0%, 100% { box-shadow: 0 0 0 4px var(--ch-color-primary-light); }
    50% { box-shadow: 0 0 0 8px transparent; }
}

.ch-stepper__step--active .ch-stepper__circle {
    animation: ch-stepper-pulse 2s var(--ch-transition-normal) infinite;
}
"""


def _inject_stepper_css() -> None:
    """Inject stepper CSS once per session."""
    inject_css(STEPS_CSS, key="stepper")


# ─── Type Definitions ────────────────────────────────────────────────────────

StepperOrientation = Literal["horizontal", "vertical"]
StepStatus = Literal["pending", "active", "completed", "error"]


# ─── Data Structure ──────────────────────────────────────────────────────────

class Step:
    """Represents a single step in the stepper."""
    
    def __init__(
        self,
        title: str,
        description: Optional[str] = None,
        status: StepStatus = "pending",
        clickable: bool = False,
        icon: Optional[str] = None,
    ):
        self.title = title
        self.description = description
        self.status = status
        self.clickable = clickable
        self.icon = icon
    
    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "clickable": self.clickable,
            "icon": self.icon,
        }


# ─── Public API ──────────────────────────────────────────────────────────────

def stepper(
    steps: list[Step],
    orientation: StepperOrientation = "horizontal",
    current_step: int = 0,
    clickable: bool = False,
    show_progress: bool = False,
    key: Optional[str] = None,
) -> int:
    """Render a CodyHouse stepper/wizard.
    
    Args:
        steps: List of Step objects
        orientation: "horizontal" or "vertical"
        current_step: Current active step index (0-based)
        clickable: Allow clicking steps to navigate
        show_progress: Show progress bar (horizontal only)
        key: Unique key for Streamlit state
    
    Returns:
        Current step index
    
    Example:
        steps = [
            Step("Upload", "Select resume files", status="completed"),
            Step("Job Description", "Add JD for matching", status="active"),
            Step("Process", "Run AI screening", status="pending"),
        ]
        active = stepper(steps, orientation="horizontal", current_step=1)
    """
    _inject_stepper_css()
    
    state_key = f"_ch_stepper_current_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = current_step
    
    stepper_id = unique_id("stepper") if key is None else f"ch-stepper-{key}"
    active_step = st.session_state[state_key]
    
    # Build HTML
    html_parts = []
    
    orientation_class = "ch-stepper--horizontal" if orientation == "horizontal" else "ch-stepper--vertical"
    clickable_class = "ch-stepper--clickable" if clickable else ""
    
    html_parts.append(
        f'<div id="{stepper_id}" class="ch-stepper {orientation_class} {clickable_class}">'
    )
    
    for i, step in enumerate(steps):
        step_dict = step.to_dict()
        step_status = step_dict["status"]
        
        # Determine status for rendering
        if i < active_step:
            render_status = "completed"
        elif i == active_step:
            render_status = "active"
        else:
            render_status = step_status if step_status in ("pending", "error") else "pending"
        
        step_classes = [
            "ch-stepper__step",
            f"ch-stepper__step--{render_status}",
        ]
        if step.clickable or clickable:
            step_classes.append("ch-stepper__step--clickable")
        
        # Circle content
        circle_content = str(i + 1)
        if step.icon and render_status == "pending":
            circle_content = step.icon
        
        step_class_str = ' '.join(step_classes)
        html_parts.append(f'<div class="{step_class_str}">')
        
        # Circle
        html_parts.append(
            f'<div class="ch-stepper__circle">{circle_content}</div>'
        )
        
        # Label
        html_parts.append('<div class="ch-stepper__label">')
        html_parts.append(f'<span class="ch-stepper__title">{step.title}</span>')
        if step.description:
            html_parts.append(f'<span class="ch-stepper__description">{step.description}</span>')
        html_parts.append('</div>')
        
        html_parts.append('</div>')
    
    # Progress bar (horizontal only)
    if show_progress and orientation == "horizontal":
        progress_pct = ((active_step + 1) / len(steps)) * 100 if steps else 0
        html_parts.append(f'''
        <div class="ch-stepper__progress-bar" style="margin-top: var(--ch-space-4);">
            <div class="ch-stepper__progress-fill" style="width: {progress_pct}%;"></div>
        </div>
        ''')
    
    html_parts.append('</div>')
    
    # JavaScript for clickable steps
    if clickable:
        js_code = f"""
        <script>
        (function() {{
            const stepper = document.getElementById('{stepper_id}');
            if (!stepper) return;
            
            const steps = stepper.querySelectorAll('.ch-stepper__step--clickable');
            const stateKey = '{state_key}';
            
            steps.forEach((step, i) => {{
                step.addEventListener('click', function() {{
                    if (i > {active_step} + 1) return; // Can't skip ahead
                    
                    window.parent.postMessage({{
                        type: 'streamlit:setComponentValue',
                        key: '{stepper_id}',
                        value: i
                    }}, '*');
                }});
                
                // Keyboard support
                step.addEventListener('keydown', function(e) {{
                    if (e.key === 'Enter' || e.key === ' ') {{
                        e.preventDefault();
                        this.click();
                    }}
                }});
                step.setAttribute('tabindex', '0');
            }});
        }})();
        </script>
        """
        html_parts.append(js_code)
    
    html = ''.join(html_parts)
    st.components.v1.html(html, height=0, scrolling=False)
    
    return st.session_state[state_key]


def simple_stepper(
    steps: list[dict],
    orientation: StepperOrientation = "horizontal",
    current_step: int = 0,
    **kwargs
) -> int:
    """Simplified stepper using dict items.
    
    Args:
        steps: List of dicts with keys: title, description, status, clickable, icon
        orientation: "horizontal" or "vertical"
        current_step: Initial active step
        **kwargs: Additional args passed to stepper()
    
    Example:
        simple_stepper([
            {"title": "Upload", "description": "Select files", "status": "completed"},
            {"title": "Process", "description": "Run analysis", "status": "active"},
            {"title": "Results", "description": "View output", "status": "pending"},
        ])
    """
    step_objects = [
        Step(
            title=s["title"],
            description=s.get("description"),
            status=s.get("status", "pending"),
            clickable=s.get("clickable", False),
            icon=s.get("icon"),
        )
        for s in steps
    ]
    return stepper(step_objects, orientation=orientation, current_step=current_step, **kwargs)