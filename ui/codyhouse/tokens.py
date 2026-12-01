# ui/codyhouse/tokens.py
"""CodyHouse Design Tokens mapped to Streamlit CSS Variables.

This module provides a centralized mapping of CodyHouse design tokens
to Streamlit's CSS custom properties for consistent theming.
"""

from __future__ import annotations


# ─── Color Tokens ──────────────────────────────────────────────────────────────
# Maps CodyHouse semantic colors → Streamlit CSS variables
COLOR_TOKENS = {
    # Primary brand colors
    "color-primary": "var(--st-primary-color, #60A5FA)",
    "color-primary-hover": "var(--st-primary-hover, #3B82F6)",
    "color-primary-light": "rgba(96, 165, 250, 0.15)",
    
    # Semantic colors
    "color-success": "var(--st-success-color, #34D399)",
    "color-success-light": "rgba(52, 211, 153, 0.15)",
    "color-warning": "var(--st-yellow-color, #FBBF24)",
    "color-warning-light": "rgba(251, 191, 36, 0.15)",
    "color-error": "var(--st-red-color, #F87171)",
    "color-error-light": "rgba(248, 113, 113, 0.15)",
    "color-info": "var(--st-info-color, #60A5FA)",
    "color-info-light": "rgba(96, 165, 250, 0.15)",
    
    # Surface colors
    "color-bg": "var(--st-background-color, #0F1117)",
    "color-surface": "var(--st-secondary-background-color, #1E2130)",
    "color-surface-hover": "var(--st-surface-hover, #272A3A)",
    "color-surface-elevated": "var(--st-surface-elevated, #1E293B)",
    "color-border": "var(--st-border-color, #334155)",
    "color-border-strong": "var(--st-border-strong, #475569)",
    
    # Text colors
    "color-text": "var(--st-text-color, #F1F5F9)",
    "color-text-muted": "var(--st-text-muted-color, #94A3B8)",
    "color-text-subtle": "var(--st-text-subtle, #64748B)",
    "color-text-inverse": "var(--st-background-color, #0F1117)",
    
    # Overlay
    "color-overlay": "rgba(0, 0, 0, 0.5)",
    "color-overlay-strong": "rgba(0, 0, 0, 0.7)",
}

# ─── Spacing Tokens (4px base) ────────────────────────────────────────────────
SPACING_TOKENS = {
    "space-0": "0",
    "space-1": "4px",
    "space-2": "8px",
    "space-3": "12px",
    "space-4": "16px",
    "space-5": "20px",
    "space-6": "24px",
    "space-8": "32px",
    "space-10": "40px",
    "space-12": "48px",
    "space-16": "64px",
}

# ─── Border Radius Tokens ─────────────────────────────────────────────────────
RADIUS_TOKENS = {
    "radius-none": "0",
    "radius-sm": "4px",
    "radius-md": "8px",
    "radius-lg": "12px",
    "radius-xl": "16px",
    "radius-2xl": "24px",
    "radius-full": "9999px",
}

# ─── Typography Tokens ────────────────────────────────────────────────────────
TYPOGRAPHY_TOKENS = {
    "font-family": "var(--st-font, 'Inter', system-ui, -apple-system, sans-serif)",
    "font-family-mono": "var(--st-font-mono, 'JetBrains Mono', monospace)",
    
    # Font sizes
    "text-xs": "0.75rem",      # 12px
    "text-sm": "0.875rem",     # 14px
    "text-base": "1rem",       # 16px
    "text-lg": "1.125rem",     # 18px
    "text-xl": "1.25rem",      # 20px
    "text-2xl": "1.5rem",      # 24px
    "text-3xl": "1.875rem",    # 30px
    "text-4xl": "2.25rem",     # 36px
    
    # Font weights
    "font-normal": "400",
    "font-medium": "500",
    "font-semibold": "600",
    "font-bold": "700",
    
    # Line heights
    "leading-tight": "1.25",
    "leading-normal": "1.5",
    "leading-relaxed": "1.75",
}

# ─── Shadow Tokens ────────────────────────────────────────────────────────────
SHADOW_TOKENS = {
    "shadow-xs": "0 1px 2px -1px rgb(0 0 0 / 0.1), 0 1px 3px -1px rgb(0 0 0 / 0.06)",
    "shadow-sm": "0 1px 2px 0 rgb(0 0 0 / 0.05)",
    "shadow-md": "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
    "shadow-lg": "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
    "shadow-xl": "0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)",
    "shadow-inner": "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
    "shadow-focus": "0 0 0 2px var(--st-primary-color, #60A5FA)",
}

# ─── Transition Tokens ────────────────────────────────────────────────────────
TRANSITION_TOKENS = {
    "transition-fast": "120ms ease",
    "transition-normal": "200ms ease",
    "transition-slow": "300ms ease",
}

# ─── Z-Index Tokens ───────────────────────────────────────────────────────────
Z_INDEX_TOKENS = {
    "z-dropdown": "100",
    "z-sticky": "200",
    "z-modal-backdrop": "300",
    "z-modal": "400",
    "z-popover": "500",
    "z-tooltip": "600",
    "z-toast": "700",
}

# ─── Breakpoint Tokens ────────────────────────────────────────────────────────
BREAKPOINT_TOKENS = {
    "bp-sm": "640px",
    "bp-md": "768px",
    "bp-lg": "1024px",
    "bp-xl": "1280px",
    "bp-2xl": "1536px",
}

# ─── Component-Specific Tokens ────────────────────────────────────────────────
COMPONENT_TOKENS = {
    # Avatar
    "avatar-size-xs": "24px",
    "avatar-size-sm": "32px",
    "avatar-size-md": "40px",
    "avatar-size-lg": "48px",
    "avatar-size-xl": "64px",
    "avatar-size-2xl": "80px",
    
    # Badge/Chip
    "badge-height-sm": "20px",
    "badge-height-md": "24px",
    "badge-height-lg": "28px",
    "badge-padding-x-sm": "8px",
    "badge-padding-x-md": "10px",
    "badge-padding-x-lg": "12px",
    
    # Button
    "btn-height-sm": "32px",
    "btn-height-md": "40px",
    "btn-height-lg": "48px",
    "btn-padding-x-sm": "12px",
    "btn-padding-x-md": "16px",
    "btn-padding-x-lg": "24px",
    
    # Card
    "card-padding-sm": "12px",
    "card-padding-md": "16px",
    "card-padding-lg": "24px",
    
    # Input
    "input-height-sm": "32px",
    "input-height-md": "40px",
    "input-height-lg": "48px",
    "input-padding-x": "12px",
    
    # Table
    "table-cell-padding-y": "12px",
    "table-cell-padding-x": "16px",
    "table-header-height": "48px",
}

# ─── Combined Token Registry ──────────────────────────────────────────────────
ALL_TOKENS = {
    **COLOR_TOKENS,
    **SPACING_TOKENS,
    **RADIUS_TOKENS,
    **TYPOGRAPHY_TOKENS,
    **SHADOW_TOKENS,
    **TRANSITION_TOKENS,
    **Z_INDEX_TOKENS,
    **BREAKPOINT_TOKENS,
    **COMPONENT_TOKENS,
}


def generate_css_variables(prefix: str = "ch") -> str:
    """Generate CSS custom properties for all tokens.
    
    Args:
        prefix: Prefix for CSS variable names (default: "ch")
    
    Returns:
        CSS string with all token variables
    """
    lines = [f":root {{"]
    for name, value in ALL_TOKENS.items():
        css_name = f"--{prefix}-{name}"
        lines.append(f"    {css_name}: {value};")
    lines.append("}")
    return "\n".join(lines)


def get_token(name: str, default: str = "") -> str:
    """Get a token value by name.
    
    Args:
        name: Token name (e.g., "color-primary", "space-4")
        default: Default value if token not found
    
    Returns:
        Token value or default
    """
    return ALL_TOKENS.get(name, default)


# ─── Semantic Color Helpers ───────────────────────────────────────────────────
SEMANTIC_COLORS = {
    "matched": ("color-success", "color-success-light"),
    "missing": ("color-error", "color-error-light"),
    "category": ("color-primary", "color-primary-light"),
    "warning": ("color-warning", "color-warning-light"),
    "info": ("color-info", "color-info-light"),
    "neutral": ("color-text-muted", "color-surface"),
    "muted": ("color-text-subtle", "color-surface"),
}

def get_semantic_colors(variant: str) -> tuple[str, str]:
    """Get (text_color, bg_color) for a semantic variant."""
    return SEMANTIC_COLORS.get(variant, SEMANTIC_COLORS["neutral"])