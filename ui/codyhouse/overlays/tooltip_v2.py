# ui/codyhouse/overlays/tooltip_v2.py
"""CodyHouse Tooltip v2 Component for Streamlit.

A bi-directional custom component (v2) for rich, interactive tooltips
with multiple positions, variants, and trigger modes.
"""

from __future__ import annotations

import streamlit as st
import os
from typing import Optional, Literal
from dataclasses import dataclass, field


# ─── Component Registration ────────────────────────────────────────────────────

_FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend", "tooltip")

_tooltip_v2 = st.components.v2.declare_component(
    "ch_tooltip_v2",
    path=_FRONTEND_DIR,
)


# ─── Type Definitions ────────────────────────────────────────────────────────

TooltipPosition = Literal["top", "bottom", "left", "right"]
TooltipVariant = Literal["default", "success", "error", "warning", "info"]
TooltipTrigger = Literal["hover", "click", "focus"]


@dataclass
class TooltipAction:
    """An action button in the tooltip."""
    label: str
    icon: Optional[str] = None


@dataclass
class TooltipProps:
    """Properties for the tooltip."""
    content: str
    title: Optional[str] = None
    position: TooltipPosition = "top"
    variant: TooltipVariant = "default"
    trigger: TooltipTrigger = "hover"
    interactive: bool = False
    delay: int = 200
    hide_delay: int = 100
    offset: int = 8
    actions: list[TooltipAction] = field(default_factory=list)


# ─── Public API ──────────────────────────────────────────────────────────────

def tooltip_v2(
    trigger_content: str,
    props: TooltipProps,
    key: Optional[str] = None,
) -> dict:
    """Render a bi-directional rich tooltip.
    
    Args:
        trigger_content: HTML/content for the trigger element
        props: TooltipProps with all tooltip configuration
        key: Unique key for Streamlit
    
    Returns:
        Dict with action info if action button clicked
    
    Example:
        result = tooltip_v2(
            trigger_content='<button class="ch-btn">Hover me</button>',
            props=TooltipProps(
                content="This is a helpful tooltip with <b>rich content</b>!",
                title="Tip",
                position="top",
                variant="info",
                trigger="hover",
                interactive=True,
                actions=[TooltipAction("Learn more", icon="arrow_forward")]
            ),
            key="my_tooltip"
        )
        
        if result.get("action") == "click":
            # Handle action click
            pass
    """
    tooltip_data = {
        "content": props.content,
        "title": props.title,
        "position": props.position,
        "variant": props.variant,
        "trigger": props.trigger,
        "interactive": props.interactive,
        "delay": props.delay,
        "hideDelay": props.hide_delay,
        "offset": props.offset,
        "actions": [
            {"label": a.label, "icon": a.icon}
            for a in props.actions
        ],
        "triggerContent": trigger_content,
    }
    
    result = _tooltip_v2(
        tooltip=tooltip_data,
        key=key,
        default={"action": None, "actionIndex": None},
    )
    
    return result or {"action": None, "actionIndex": None}


def tooltip(
    trigger_content: str,
    content: str,
    title: str = "",
    position: TooltipPosition = "top",
    variant: TooltipVariant = "default",
    trigger: TooltipTrigger = "hover",
    interactive: bool = False,
    key: Optional[str] = None,
) -> dict:
    """Simplified tooltip function.
    
    Example:
        tooltip(
            trigger_content='<span class="ch-icon">help</span>',
            content="This field is required",
            position="right",
            variant="info"
        )
    """
    props = TooltipProps(
        content=content,
        title=title,
        position=position,
        variant=variant,
        trigger=trigger,
        interactive=interactive,
    )
    return tooltip_v2(trigger_content, props, key=key)