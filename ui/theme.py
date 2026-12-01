# ui/theme.py
"""Runtime theme utilities for SmartScreen AI — Design System Tokens."""

from __future__ import annotations

import streamlit as st


# =============================================================================
# DESIGN TOKENS
# =============================================================================

# Spacing Scale (4px base)
SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 24,
    "2xl": 32,
    "3xl": 48,
}

# Border Radius Scale
RADIUS = {
    "sm": 4,
    "md": 8,
    "lg": 12,
    "xl": 16,
    "full": 9999,
}

# Shadow / Elevation Scale
SHADOW = {
    "none": "none",
    "elevation-1": "0 1px 2px -1px rgb(0 0 0 / 0.1), 0 1px 3px -1px rgb(0 0 0 / 0.06)",
    "elevation-2": "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
    "elevation-3": "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
}

# Typography Scale
TYPOGRAPHY = {
    "display": {"size": 28, "weight": 700, "line_height": 1.2},
    "h1": {"size": 24, "weight": 600, "line_height": 1.3},
    "h2": {"size": 20, "weight": 600, "line_height": 1.3},
    "h3": {"size": 16, "weight": 600, "line_height": 1.4},
    "body": {"size": 14, "weight": 400, "line_height": 1.5},
    "body-sm": {"size": 13, "weight": 400, "line_height": 1.5},
    "caption": {"size": 12, "weight": 400, "line_height": 1.4},
    "caption-sm": {"size": 11, "weight": 400, "line_height": 1.4},
    "mono": {"size": 13, "weight": 400, "line_height": 1.5, "family": "JetBrains Mono, monospace"},
}

# Z-Index Scale
Z_INDEX = {
    "base": 0,
    "dropdown": 100,
    "sticky": 200,
    "modal": 300,
    "popover": 400,
    "tooltip": 500,
    "toast": 600,
}

# Transition Durations
TRANSITION = {
    "fast": "120ms ease",
    "normal": "200ms ease",
    "slow": "300ms ease",
}

# =============================================================================
# COLOR TOKENS (mirroring .streamlit/config.toml + semantic extensions)
# =============================================================================

THEME = {
    "primary": "#60A5FA",
    "primary-hover": "#3B82F6",
    "background": "#0F1117",
    "surface": "#1E2130",
    "surface-hover": "#272A3A",
    "surface-elevated": "#1E293B",
    "text": "#F1F5F9",
    "text-muted": "#94A3B8",
    "text-subtle": "#64748B",
    "border": "#334155",
    "border-strong": "#475569",
    "success": "#34D399",
    "success-bg": "#064E3B",
    "warning": "#FBBF24",
    "warning-bg": "#78350F",
    "danger": "#F87171",
    "danger-bg": "#7F1D1D",
    "accent": "#A78BFA",
    "info": "#38BDF8",
    "info-bg": "#1E3A5F",
}

# Semantic color mappings for badges, chips, status indicators
SEMANTIC_COLORS = {
    "matched": ("#064E3B", "#34D399"),      # bg, text
    "missing": ("#7F1D1D", "#F87171"),
    "category": ("#1E3A5F", "#60A5FA"),
    "warning": ("#78350F", "#FBBF24"),
    "info": ("#1E3A5F", "#38BDF8"),
    "neutral": ("#1E293B", "#94A3B8"),
    "muted": ("#272A3A", "#64748B"),
}

# Chart color palette (categorical)
CHART_CATEGORICAL = [
    "#60A5FA",  # blue
    "#34D399",  # emerald
    "#A78BFA",  # violet
    "#F87171",  # red
    "#FBBF24",  # amber
    "#38BDF8",  # sky
    "#94A3B8",  # slate
    "#FB923C",  # orange
]

# Chart sequential palette (for heatmaps)
CHART_SEQUENTIAL = [
    "#0C4A6E", "#075985", "#0369A1", "#0284C7", "#0EA5E9",
    "#38BDF8", "#7DD3FC", "#BAE6FD", "#E0F2FE", "#F0F9FF",
]

# Status → Chart color index mapping
STATUS_CHART_COLOR = {
    "matched": 1,   # emerald
    "missing": 3,   # red
    "category": 0,  # blue
    "warning": 4,   # amber
    "info": 5,      # sky
    "neutral": 6,   # slate
}

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_theme() -> dict:
    """Return the full theme token dictionary."""
    return THEME.copy()


def get_semantic_color(variant: str) -> tuple[str, str]:
    """Return (background, text) color pair for a semantic variant."""
    return SEMANTIC_COLORS.get(variant, SEMANTIC_COLORS["neutral"])


def get_chart_colors(categorical: bool = True) -> list[str]:
    """Return chart color palette."""
    return CHART_CATEGORICAL if categorical else CHART_SEQUENTIAL


def get_status_chart_color(status: str) -> str:
    """Return chart color for a status variant."""
    idx = STATUS_CHART_COLOR.get(status, STATUS_CHART_COLOR["neutral"])
    return CHART_CATEGORICAL[idx]


def is_dark_theme() -> bool:
    """Check if current theme is dark mode."""
    return st.context.theme.type == "dark"


def get_css_var(name: str) -> str:
    """Get a Streamlit theme CSS variable value."""
    return f"var(--st-{name})"


def spacing(key: str) -> int:
    """Get spacing value by key."""
    return SPACING.get(key, SPACING["md"])


def radius(key: str) -> int:
    """Get border radius value by key."""
    return RADIUS.get(key, RADIUS["md"])


def shadow(key: str) -> str:
    """Get shadow value by key."""
    return SHADOW.get(key, SHADOW["none"])


def typography(key: str) -> dict:
    """Get typography config by key."""
    return TYPOGRAPHY.get(key, TYPOGRAPHY["body"])


def transition(key: str) -> str:
    """Get transition duration by key."""
    return TRANSITION.get(key, TRANSITION["normal"])


def z_index(key: str) -> int:
    """Get z-index by key."""
    return Z_INDEX.get(key, Z_INDEX["base"])


# Convenience aliases for common semantic colors
MATCHED_BG, MATCHED_TEXT = SEMANTIC_COLORS["matched"]
MISSING_BG, MISSING_TEXT = SEMANTIC_COLORS["missing"]
CATEGORY_BG, CATEGORY_TEXT = SEMANTIC_COLORS["category"]
WARNING_BG, WARNING_TEXT = SEMANTIC_COLORS["warning"]
INFO_BG, INFO_TEXT = SEMANTIC_COLORS["info"]
NEUTRAL_BG, NEUTRAL_TEXT = SEMANTIC_COLORS["neutral"]
MUTED_BG, MUTED_TEXT = SEMANTIC_COLORS["muted"]