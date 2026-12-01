# ui/codyhouse/overlays/popover_v2.py
"""CodyHouse Popover v2 Component for Streamlit.

A bi-directional custom component (v2) for rich popovers with forms,
actions, and flexible positioning.
"""

from __future__ import annotations

import streamlit as st
import os
from typing import Optional, Literal
from dataclasses import dataclass, field


# ─── Component Registration ────────────────────────────────────────────────────

_FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend", "popover")

_popover_v2 = st.components.v2.declare_component(
    "ch_popover_v2",
    path=_FRONTEND_DIR,
)


# ─── Type Definitions ────────────────────────────────────────────────────────

PopoverPosition = Literal["top", "bottom", "left", "right"]
PopoverTrigger = Literal["click", "hover"]
ActionVariant = Literal["primary", "secondary", "ghost", "danger"]


@dataclass
class PopoverAction:
    """An action button in the popover footer."""
    label: str
    key: str = ""
    variant: ActionVariant = "secondary"
    icon: Optional[str] = None
    disabled: bool = False
    keep_open: bool = False


@dataclass
class PopoverProps:
    """Properties for the popover."""
    content: str
    title: Optional[str] = None
    subtitle: Optional[str] = None
    position: PopoverPosition = "bottom"
    trigger: PopoverTrigger = "click"
    interactive: bool = True
    close_on_overlay_click: bool = True
    close_on_escape: bool = True
    show_close: bool = True
    footer_actions: list[PopoverAction] = field(default_factory=list)
    width: int = 320
    offset: int = 8


# ─── Public API ──────────────────────────────────────────────────────────────

def popover_v2(
    trigger_content: str,
    props: PopoverProps,
    open: bool = False,
    key: Optional[str] = None,
) -> dict:
    """Render a bi-directional rich popover.
    
    Args:
        trigger_content: HTML/content for the trigger element
        props: PopoverProps with all popover configuration
        open: Whether popover is open
        key: Unique key for Streamlit
    
    Returns:
        Dict with action info if button clicked
    
    Example:
        result = popover_v2(
            trigger_content='<button class="ch-btn">Options</button>',
            props=PopoverProps(
                title="User Actions",
                content="<p>What would you like to do?</p>",
                position="bottom",
                footer_actions=[
                    PopoverAction("Edit", key="edit", variant="secondary", icon="edit"),
                    PopoverAction("Delete", key="delete", variant="danger", icon="delete"),
                    PopoverAction("Cancel", key="cancel", variant="ghost"),
                ]
            ),
            open=st.session_state.show_popover,
            key="user_popover"
        )
        
        if result.get("action") == "delete":
            # Handle delete
            pass
    """
    popover_data = {
        "content": props.content,
        "title": props.title,
        "subtitle": props.subtitle,
        "position": props.position,
        "trigger": props.trigger,
        "interactive": props.interactive,
        "closeOnOverlayClick": props.close_on_overlay_click,
        "closeOnEscape": props.close_on_escape,
        "showClose": props.show_close,
        "footerActions": [
            {
                "label": a.label,
                "key": a.key,
                "variant": a.variant,
                "icon": a.icon,
                "disabled": a.disabled,
                "keepOpen": a.keep_open,
            }
            for a in props.footer_actions
        ],
        "width": props.width,
        "offset": props.offset,
        "triggerContent": trigger_content,
    }
    
    result = _popover_v2(
        popover=popover_data,
        key=key,
        default={"isOpen": open, "action": None, "actionKey": None},
    )
    
    return result or {"isOpen": open, "action": None, "actionKey": None}


def popover(
    trigger_content: str,
    content: str,
    title: str = "",
    position: PopoverPosition = "bottom",
    actions: list = None,
    key: Optional[str] = None,
) -> dict:
    """Simplified popover function.
    
    Example:
        popover(
            trigger_content='<button class="ch-btn">More</button>',
            content="<p>Choose an action</p>",
            actions=[
                {"label": "Edit", "key": "edit", "variant": "secondary"},
                {"label": "Delete", "key": "delete", "variant": "danger"},
            ]
        )
    """
    props = PopoverProps(
        content=content,
        title=title,
        position=position,
        footer_actions=actions or [],
    )
    return popover_v2(trigger_content, props, key=key)