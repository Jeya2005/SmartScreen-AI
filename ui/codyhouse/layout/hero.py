# ui/codyhouse/layout/hero.py
"""CodyHouse Hero Component for Streamlit.

Based on CodyHouse's Hero component (Content & Layout > Hero).
Provides striking page headers with multiple layout variants.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id, format_attributes


# ─── Hero CSS ────────────────────────────────────────────────────────────────

HERO_CSS = """
/* ============================================================================
   CODYHOUSE HERO
   ============================================================================ */

.ch-hero {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: var(--ch-space-12) var(--ch-space-6);
    font-family: var(--ch-font-family);
    position: relative;
    overflow: hidden;
}

/* Variants */
.ch-hero--centered {
    max-width: 800px;
    margin: 0 auto;
}

.ch-hero--split {
    flex-direction: row;
    text-align: left;
    align-items: center;
    justify-content: space-between;
    gap: var(--ch-space-8);
    max-width: 1200px;
    margin: 0 auto;
}

.ch-hero--split > * {
    flex: 1;
}

.ch-hero--split .ch-hero__content {
    max-width: 540px;
}

.ch-hero--split .ch-hero__media {
    flex-shrink: 0;
}

.ch-hero--minimal {
    padding: var(--ch-space-8) var(--ch-space-6);
}

.ch-hero--compact {
    padding: var(--ch-space-6) var(--ch-space-4);
}

/* Hero Sections */
.ch-hero__badge {
    display: inline-flex;
    align-items: center;
    gap: var(--ch-space-1);
    padding: var(--ch-space-1) var(--ch-space-3);
    font-size: var(--ch-text-xs);
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-primary);
    background: var(--ch-color-primary-light);
    border: 1px solid var(--ch-color-primary);
    border-radius: var(--ch-radius-full);
    margin-bottom: var(--ch-space-4);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.ch-hero__badge--success {
    color: var(--ch-color-success);
    background: var(--ch-color-success-light);
    border-color: var(--ch-color-success);
}

.ch-hero__badge--warning {
    color: var(--ch-color-warning);
    background: var(--ch-color-warning-light);
    border-color: var(--ch-color-warning);
}

.ch-hero__badge--error {
    color: var(--ch-color-error);
    background: var(--ch-color-error-light);
    border-color: var(--ch-color-error);
}

.ch-hero__title {
    font-size: var(--ch-text-4xl);
    font-weight: var(--ch-font-bold);
    color: var(--ch-color-text);
    line-height: var(--ch-leading-tight);
    margin: 0 0 var(--ch-space-4) 0;
    letter-spacing: -0.02em;
}

.ch-hero--compact .ch-hero__title {
    font-size: var(--ch-text-3xl);
}

.ch-hero--minimal .ch-hero__title {
    font-size: var(--ch-text-2xl);
}

.ch-hero__subtitle {
    font-size: var(--ch-text-lg);
    color: var(--ch-color-text-muted);
    line-height: var(--ch-leading-relaxed);
    margin: 0 0 var(--ch-space-6) 0;
    max-width: 600px;
}

.ch-hero--compact .ch-hero__subtitle {
    font-size: var(--ch-text-base);
}

.ch-hero__actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ch-space-3);
    justify-content: center;
    margin-top: var(--ch-space-2);
}

.ch-hero--split .ch-hero__actions {
    justify-content: flex-start;
}

.ch-hero__media {
    position: relative;
    border-radius: var(--ch-radius-xl);
    overflow: hidden;
    box-shadow: var(--ch-shadow-xl);
}

.ch-hero__media img {
    width: 100%;
    height: auto;
    display: block;
}

.ch-hero__media--illustration {
    aspect-ratio: 4 / 3;
    background: linear-gradient(135deg, var(--ch-color-primary-light), var(--ch-color-info-light));
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 80px;
    color: var(--ch-color-primary);
}

/* Stats row */
.ch-hero__stats {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ch-space-6);
    justify-content: center;
    margin-top: var(--ch-space-8);
    padding-top: var(--ch-space-6);
    border-top: 1px solid var(--ch-color-border);
    width: 100%;
    max-width: 800px;
}

.ch-hero--split .ch-hero__stats {
    justify-content: flex-start;
    border-top: none;
    padding-top: 0;
    margin-top: var(--ch-space-6);
}

.ch-hero__stat {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--ch-space-1);
}

.ch-hero__stat-value {
    font-size: var(--ch-text-3xl);
    font-weight: var(--ch-font-bold);
    color: var(--ch-color-text);
    line-height: var(--ch-leading-tight);
}

.ch-hero__stat-label {
    font-size: var(--ch-text-sm);
    font-weight: var(--ch-font-medium);
    color: var(--ch-color-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Decorative elements */
.ch-hero__decor {
    position: absolute;
    pointer-events: none;
    z-index: 0;
}

.ch-hero__decor--blob {
    width: 300px;
    height: 300px;
    border-radius: 50%;
    background: var(--ch-color-primary-light);
    filter: blur(80px);
    opacity: 0.5;
    top: -100px;
    right: -100px;
}

.ch-hero__decor--grid {
    width: 100%;
    height: 100%;
    background-image: 
        linear-gradient(var(--ch-color-border) 1px, transparent 1px),
        linear-gradient(90deg, var(--ch-color-border) 1px, transparent 1px);
    background-size: 40px 40px;
    opacity: 0.3;
}

/* Responsive */
@media (max-width: 768px) {
    .ch-hero--split {
        flex-direction: column;
        text-align: center;
    }
    
    .ch-hero--split .ch-hero__content {
        max-width: 100%;
    }
    
    .ch-hero--split .ch-hero__actions {
        justify-content: center;
    }
    
    .ch-hero--split .ch-hero__stats {
        justify-content: center;
    }
    
    .ch-hero__title {
        font-size: var(--ch-text-3xl);
    }
    
    .ch-hero__subtitle {
        font-size: var(--ch-text-base);
    }
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-hero {
        animation: none !important;
    }
}

/* Animation */
@keyframes ch-hero-fade-up {
    from {
        opacity: 0;
        transform: translateY(20px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.ch-hero--animate > * {
    animation: ch-hero-fade-up 0.6s var(--ch-transition-normal) both;
}

.ch-hero--animate > *:nth-child(1) { animation-delay: 0ms; }
.ch-hero--animate > *:nth-child(2) { animation-delay: 100ms; }
.ch-hero--animate > *:nth-child(3) { animation-delay: 200ms; }
.ch-hero--animate > *:nth-child(4) { animation-delay: 300ms; }
.ch-hero--animate > *:nth-child(5) { animation-delay: 400ms; }
"""


def _inject_hero_css() -> None:
    """Inject hero CSS once per session."""
    inject_css(HERO_CSS, key="hero")


# ─── Type Definitions ────────────────────────────────────────────────────────

HeroVariant = Literal["centered", "split", "minimal", "compact"]


# ─── Public API ──────────────────────────────────────────────────────────────

def hero(
    title: str,
    subtitle: Optional[str] = None,
    badge: Optional[str] = None,
    badge_variant: Literal["primary", "success", "warning", "error"] = "primary",
    variant: HeroVariant = "centered",
    actions: Optional[list[dict]] = None,
    stats: Optional[list[dict]] = None,
    media: Optional[str] = None,
    media_alt: Optional[str] = None,
    media_is_illustration: bool = False,
    decor: bool = False,
    animate: bool = True,
    key: Optional[str] = None,
    **attrs
) -> None:
    """Render a CodyHouse hero section.
    
    Args:
        title: Main headline
        subtitle: Supporting description
        badge: Optional badge text above title
        badge_variant: Badge color variant
        variant: Layout variant (centered, split, minimal, compact)
        actions: List of action dicts with keys: label, variant, icon, onclick, href
        stats: List of stat dicts with keys: value, label
        media: Media URL (image) or HTML for split variant
        media_alt: Alt text for media
        media_is_illustration: Use illustration placeholder instead of image
        decor: Show decorative background elements
        animate: Enable entrance animation
        key: Unique key
        **attrs: Additional HTML attributes
    
    Example:
        hero(
            title="SmartScreen AI",
            subtitle="AI-powered resume screening for modern hiring teams",
            badge="New in v1.0",
            variant="centered",
            actions=[
                {"label": "Get Started", "variant": "primary", "icon": "rocket_launch"},
                {"label": "Watch Demo", "variant": "secondary", "icon": "play_circle"},
            ],
            stats=[
                {"value": "10K+", "label": "Resumes Screened"},
                {"value": "95%", "label": "Accuracy"},
                {"value": "50+", "label": "Categories"},
            ]
        )
    """
    _inject_hero_css()
    
    classes = [
        "ch-hero",
        f"ch-hero--{variant}",
    ]
    if animate:
        classes.append("ch-hero--animate")
    
    hero_id = unique_id("hero") if key is None else f"ch-hero-{key}"
    
    # Badge
    badge_html = ""
    if badge:
        badge_html = f'<span class="ch-hero__badge ch-hero__badge--{badge_variant}">{badge}</span>'
    
    # Title
    title_html = f'<h1 class="ch-hero__title">{title}</h1>'
    
    # Subtitle
    subtitle_html = f'<p class="ch-hero__subtitle">{subtitle}</p>' if subtitle else ""
    
    # Actions
    actions_html = ""
    if actions:
        action_buttons = ""
        for action in actions:
            label = action.get("label", "")
            variant = action.get("variant", "primary")
            icon = action.get("icon", "")
            onclick = action.get("onclick", "")
            href = action.get("href", "")
            
            icon_html = f'<span class="ch-btn__icon">{icon}</span>' if icon else ""
            
            if href:
                action_buttons += f'<a href="{href}" class="ch-btn ch-btn--{variant} ch-btn--lg">{icon_html}<span class="ch-btn__label">{label}</span></a>'
            else:
                onclick_attr = f' onclick="{onclick}"' if onclick else ""
                action_buttons += f'<button class="ch-btn ch-btn--{variant} ch-btn--lg" type="button"{onclick_attr}>{icon_html}<span class="ch-btn__label">{label}</span></button>'
        
        actions_html = f'<div class="ch-hero__actions">{action_buttons}</div>'
    
    # Stats
    stats_html = ""
    if stats:
        stat_items = ""
        for stat in stats:
            value = stat.get("value", "")
            label = stat.get("label", "")
            stat_items += f"""
            <div class="ch-hero__stat">
                <span class="ch-hero__stat-value">{value}</span>
                <span class="ch-hero__stat-label">{label}</span>
            </div>
            """
        stats_html = f'<div class="ch-hero__stats">{stat_items}</div>'
    
    # Media
    media_html = ""
    if media:
        if media_is_illustration:
            media_html = f'<div class="ch-hero__media ch-hero__media--illustration">{media}</div>'
        else:
            media_html = f'<div class="ch-hero__media"><img src="{media}" alt="{media_alt or ""}" loading="lazy"></div>'
    
    # Decor
    decor_html = ""
    if decor:
        decor_html = '<div class="ch-hero__decor ch-hero__decor--blob"></div>'
    
    # Build content based on variant
    if variant == "split" and media:
        content_html = f"""
        <div class="ch-hero__content">
            {badge_html}
            {title_html}
            {subtitle_html}
            {actions_html}
            {stats_html}
        </div>
        {media_html}
        """
    else:
        content_html = f"""
        {badge_html}
        {title_html}
        {subtitle_html}
        {actions_html}
        {stats_html}
        {media_html}
        """
    
    html = f"""
    <div id="{hero_id}" class="{' '.join(classes)}" {format_attributes(**attrs)}>
        {decor_html}
        {content_html}
    </div>
    """
    
    st.html(html)


def page_header(
    title: str,
    subtitle: Optional[str] = None,
    icon: Optional[str] = None,
    badge: Optional[str] = None,
    badge_variant: Literal["primary", "success", "warning", "error"] = "primary",
    actions: Optional[list[dict]] = None,
    key: Optional[str] = None,
) -> None:
    """Render a compact page header (minimal hero variant).
    
    Args:
        title: Page title
        subtitle: Optional description
        icon: Material Symbols icon next to title
        badge: Optional badge
        badge_variant: Badge variant
        actions: Optional action buttons
        key: Unique key
    
    Example:
        page_header(
            "Candidate Screening",
            "Analyze resumes and compare with job descriptions",
            icon="person_search",
            actions=[{"label": "New Screening", "variant": "primary", "icon": "add"}]
        )
    """
    _inject_hero_css()
    
    header_id = unique_id("header") if key is None else f"ch-header-{key}"
    
    icon_html = f'<span class="ch-icon ch-icon--xl" style="color: var(--ch-color-primary);">{icon}</span>' if icon else ""
    badge_html = f'<span class="ch-hero__badge ch-hero__badge--{badge_variant}">{badge}</span>' if badge else ""
    
    actions_html = ""
    if actions:
        action_buttons = ""
        for action in actions:
            label = action.get("label", "")
            variant = action.get("variant", "primary")
            icon = action.get("icon", "")
            onclick = action.get("onclick", "")
            
            icon_html = f'<span class="ch-btn__icon">{icon}</span>' if icon else ""
            onclick_attr = f' onclick="{onclick}"' if onclick else ""
            
            action_buttons += f'<button class="ch-btn ch-btn--{variant} ch-btn--md" type="button"{onclick_attr}>{icon_html}<span class="ch-btn__label">{label}</span></button>'
        
        actions_html = f'<div style="display: flex; gap: var(--ch-space-2);">{action_buttons}</div>'
    
    html = f"""
    <div id="{header_id}" class="ch-hero ch-hero--compact" style="padding: var(--ch-space-4) 0; align-items: flex-start; text-align: left;">
        <div style="display: flex; align-items: flex-start; justify-content: space-between; gap: var(--ch-space-6); width: 100%; flex-wrap: wrap;">
            <div style="display: flex; align-items: baseline; gap: var(--ch-space-3); flex-wrap: wrap;">
                {icon_html}
                <div>
                    {badge_html}
                    <h1 class="ch-hero__title" style="font-size: var(--ch-text-2xl); margin: var(--ch-space-2) 0 0 0;">{title}</h1>
                    {f'<p class="ch-hero__subtitle" style="margin: var(--ch-space-1) 0 0 0;">{subtitle}</p>' if subtitle else ''}
                </div>
            </div>
            <div style="flex-shrink: 0; margin-top: var(--ch-space-2);">
                {actions_html}
            </div>
        </div>
    </div>
    """
    
    st.html(html)