# ui/codyhouse/data_display/avatar.py
"""CodyHouse Avatar Component for Streamlit.

Based on CodyHouse's Avatar component (Data Display > Misc > Avatar).
Provides initials, image, and status indicator avatars with consistent sizing.
"""

from __future__ import annotations

import html
import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.tokens import get_semantic_colors
from ui.codyhouse.base import inject_css, unique_id, merge_classes


# ─── Avatar CSS ────────────────────────────────────────────────────────────────

AVATAR_CSS = """
/* ============================================================================
   CODYHOUSE AVATAR
   ============================================================================ */

.ch-avatar {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    position: relative;
    flex-shrink: 0;
    border-radius: var(--ch-radius-full);
    overflow: hidden;
    background: var(--ch-color-surface);
    border: 2px solid var(--ch-color-border);
    font-family: var(--ch-font-family);
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-text-inverse);
    vertical-align: middle;
}

/* Sizes */
.ch-avatar--xs { width: var(--ch-avatar-size-xs); height: var(--ch-avatar-size-xs); font-size: 10px; }
.ch-avatar--sm { width: var(--ch-avatar-size-sm); height: var(--ch-avatar-size-sm); font-size: 12px; }
.ch-avatar--md { width: var(--ch-avatar-size-md); height: var(--ch-avatar-size-md); font-size: 14px; }
.ch-avatar--lg { width: var(--ch-avatar-size-lg); height: var(--ch-avatar-size-lg); font-size: 18px; }
.ch-avatar--xl { width: var(--ch-avatar-size-xl); height: var(--ch-avatar-size-xl); font-size: 22px; }
.ch-avatar--2xl { width: var(--ch-avatar-size-2xl); height: var(--ch-avatar-size-2xl); font-size: 28px; }

/* Variants */
.ch-avatar--initials {
    background: linear-gradient(135deg, var(--ch-color-primary), var(--ch-color-info));
}

.ch-avatar--image {
    background: var(--ch-color-surface);
}

.ch-avatar--image img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

/* Status indicator */
.ch-avatar__status {
    position: absolute;
    bottom: -2px;
    right: -2px;
    width: 12px;
    height: 12px;
    border-radius: var(--ch-radius-full);
    border: 2px solid var(--ch-color-bg);
    flex-shrink: 0;
}

.ch-avatar--xs .ch-avatar__status,
.ch-avatar--sm .ch-avatar__status { width: 8px; height: 8px; }
.ch-avatar--lg .ch-avatar__status,
.ch-avatar--xl .ch-avatar__status { width: 16px; height: 16px; }
.ch-avatar--2xl .ch-avatar__status { width: 20px; height: 20px; }

.ch-avatar__status--online { background: var(--ch-color-success); }
.ch-avatar__status--offline { background: var(--ch-color-text-muted); }
.ch-avatar__status--busy { background: var(--ch-color-error); }
.ch-avatar__status--away { background: var(--ch-color-warning); }

/* Avatar Group */
.ch-avatar-group {
    display: inline-flex;
}

.ch-avatar-group .ch-avatar {
    margin-left: -8px;
    border-color: var(--ch-color-bg);
    box-shadow: 0 0 0 2px var(--ch-color-bg);
}

.ch-avatar-group .ch-avatar:first-child {
    margin-left: 0;
}

.ch-avatar-group .ch-avatar--xs { margin-left: -4px; }
.ch-avatar-group .ch-avatar--sm { margin-left: -6px; }
.ch-avatar-group .ch-avatar--lg { margin-left: -10px; }
.ch-avatar-group .ch-avatar--xl { margin-left: -12px; }
.ch-avatar-group .ch-avatar--2xl { margin-left: -16px; }

.ch-avatar-group .ch-avatar:first-child { margin-left: 0; }

/* Tooltip for overflow avatars */
.ch-avatar-group__more {
    background: var(--ch-color-surface);
    color: var(--ch-color-text-muted);
    font-weight: var(--ch-font-medium);
}

/* Clickable avatar */
.ch-avatar--clickable {
    cursor: pointer;
    transition: transform var(--ch-transition-fast), box-shadow var(--ch-transition-fast);
}

.ch-avatar--clickable:hover {
    transform: scale(1.05);
    box-shadow: var(--ch-shadow-md);
    z-index: var(--ch-z-tooltip);
}

/* Focus visible */
.ch-avatar:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-avatar--clickable {
        transition: none;
    }
}
"""


def _inject_avatar_css() -> None:
    """Inject avatar CSS (skipped when the global bundle is already loaded)."""
    from ui.codyhouse.base import global_bundle_loaded
    if global_bundle_loaded():
        return
    inject_css(AVATAR_CSS, key="avatar")


# ─── Public API ────────────────────────────────────────────────────────────────

Size = Literal["xs", "sm", "md", "lg", "xl", "2xl"]
Status = Literal["online", "offline", "busy", "away", None]

def avatar(
    initials: Optional[str] = None,
    image_url: Optional[str] = None,
    name: Optional[str] = None,
    size: Size = "md",
    variant: Literal["initials", "image"] = "initials",
    status: Status = None,
    status_position: Literal["bottom-right", "top-right", "bottom-left"] = "bottom-right",
    clickable: bool = False,
    key: Optional[str] = None,
    gradient: Optional[str] = None,
    **attrs
) -> None:
    """Render a CodyHouse avatar.
    
    Args:
        initials: Initials to display (auto-generated from name if not provided)
        image_url: Image URL for photo avatar
        name: Full name (used to generate initials if not provided)
        size: Avatar size (xs, sm, md, lg, xl, 2xl)
        variant: "initials" or "image"
        status: Status indicator (online, offline, busy, away)
        status_position: Position of status indicator
        clickable: Whether avatar is clickable (adds hover effect)
        key: Unique key for Streamlit
        gradient: Custom gradient for initials variant
        **attrs: Additional HTML attributes
    
    Example:
        avatar(name="John Doe", size="lg", status="online")
        avatar(image_url="https://example.com/photo.jpg", size="xl")
        avatar(initials="JD", size="2xl", gradient="linear-gradient(135deg, #60A5FA, #A78BFA)")
    """
    _inject_avatar_css()
    
    # Generate initials from name if not provided
    if not initials and name:
        parts = name.strip().split()
        if len(parts) >= 2:
            initials = f"{parts[0][0]}{parts[-1][0]}".upper()
        elif parts:
            initials = parts[0][0].upper()
        else:
            initials = "?"
    elif not initials:
        initials = "?"
    
    # Build classes
    classes = [
        "ch-avatar",
        f"ch-avatar--{size}",
        f"ch-avatar--{variant}",
    ]
    if clickable:
        classes.append("ch-avatar--clickable")
    
    # Generate unique ID for potential click handling
    avatar_id = unique_id("avatar") if key is None else f"ch-avatar-{key}"
    
    # Status indicator
    status_html = ""
    if status:
        status_classes = [
            "ch-avatar__status",
            f"ch-avatar__status--{status}",
        ]
        if status_position == "top-right":
            status_classes.append("ch-avatar__status--top-right")
        elif status_position == "bottom-left":
            status_classes.append("ch-avatar__status--bottom-left")
        status_class_str = ' '.join(status_classes)
        status_html = f'<span class="{status_class_str}" aria-label="{status}"></span>'
    
    # Content
    if variant == "image" and image_url:
        content = f'<img src="{image_url}" alt="{name or initials}" loading="lazy">'
    else:
        # Gradient background for initials
        style = ""
        if gradient:
            style = f' style="background: {gradient};"'
        content = f'<span{style}>{html.escape(initials)}</span>'

    html_content = f"""
    <div id="{avatar_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        {content}
        {status_html}
    </div>
    """

    st.html(html_content)



def avatar_group(
    avatars: list[dict],
    max_visible: int = 5,
    size: Size = "md",
    show_tooltip: bool = True,
    **attrs
) -> None:
    """Render a group of overlapping avatars.
    
    Args:
        avatars: List of dicts with keys: initials, image_url, name, status
        max_visible: Maximum avatars to show before "+N" indicator
        size: Size for all avatars
        show_tooltip: Show tooltip on hover for overflow
        **attrs: Additional HTML attributes for container
    
    Example:
        avatar_group([
            {"name": "John Doe", "status": "online"},
            {"name": "Jane Smith", "image_url": "https://..."},
            {"initials": "JD"},
        ], max_visible=3)
    """
    _inject_avatar_css()
    
    visible = avatars[:max_visible]
    overflow = len(avatars) - max_visible
    
    avatar_htmls = []
    for av in visible:
        initials = av.get("initials")
        image_url = av.get("image_url")
        name = av.get("name")
        status = av.get("status")
        
        if not initials and name:
            parts = name.strip().split()
            initials = f"{parts[0][0]}{parts[-1][0]}".upper() if len(parts) >= 2 else parts[0][0].upper() if parts else "?"
        elif not initials:
            initials = "?"
        
        classes = ["ch-avatar", f"ch-avatar--{size}"]
        if image_url:
            classes.append("ch-avatar--image")
            content = f'<img src="{image_url}" alt="{name or initials}" loading="lazy">'
        else:
            classes.append("ch-avatar--initials")
            content = f'<span>{initials}</span>'
        
        status_html = ""
        if status:
            status_html = f'<span class="ch-avatar__status ch-avatar__status--{status}" aria-label="{status}"></span>'
        
        class_str = ' '.join(classes)
        avatar_htmls.append(f'<div class="{class_str}">{content}{status_html}</div>')
    
    if overflow > 0:
        avatar_htmls.append(
            f'<div class="ch-avatar ch-avatar--{size} ch-avatar--initials ch-avatar-group__more">+{overflow}</div>'
        )
    
    html_content = f"""
    <div class="ch-avatar-group" {format_attributes(**attrs)}>
        {''.join(avatar_htmls)}
    </div>
    """
    
    st.html(html_content)



# Need to import format_attributes from base
from ui.codyhouse.base import format_attributes