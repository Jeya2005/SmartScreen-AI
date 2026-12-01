# ui/codyhouse/plugins/carousel.py
"""CodyHouse Carousel Component for Streamlit.

Based on CodyHouse's Carousel component (Plugins > Carousel).
Provides an accessible, touch-friendly carousel/slider with multiple variants.
"""

from __future__ import annotations

import streamlit as st
from typing import Optional, Literal
from ui.codyhouse.base import inject_css, unique_id


# ─── Carousel CSS ──────────────────────────────────────────────────────────────

CAROUSEL_CSS = """
/* ============================================================================
   CODYHOUSE CAROUSEL
   ============================================================================ */

.ch-carousel {
    font-family: var(--ch-font-family);
    position: relative;
    overflow: hidden;
}

/* Track */
.ch-carousel__track {
    display: flex;
    transition: transform var(--ch-transition-normal) ease-out;
    will-change: transform;
}

/* Slides */
.ch-carousel__slide {
    flex: 0 0 auto;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: var(--ch-space-4);
    box-sizing: border-box;
}

/* Slide Content */
.ch-carousel__content {
    width: 100%;
    max-width: 100%;
}

/* Navigation Buttons */
.ch-carousel__nav {
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border-radius: var(--ch-radius-full);
    background: var(--ch-color-surface);
    border: 1px solid var(--ch-color-border);
    color: var(--ch-color-text);
    cursor: pointer;
    transition: all var(--ch-transition-fast);
    z-index: 10;
    box-shadow: var(--ch-shadow-md);
}

.ch-carousel__nav:hover {
    background: var(--ch-color-surface-hover);
    border-color: var(--ch-color-border-strong);
    color: var(--ch-color-primary);
}

.ch-carousel__nav:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

.ch-carousel__nav--prev {
    left: var(--ch-space-3);
}

.ch-carousel__nav--next {
    right: var(--ch-space-3);
}

.ch-carousel__nav:disabled {
    opacity: 0.3;
    cursor: not-allowed;
}

/* Dots/Pagination */
.ch-carousel__dots {
    display: flex;
    justify-content: center;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-4);
    padding: var(--ch-space-2);
}

.ch-carousel__dot {
    width: 10px;
    height: 10px;
    border-radius: var(--ch-radius-full);
    background: var(--ch-color-border);
    border: none;
    cursor: pointer;
    transition: all var(--ch-transition-fast);
}

.ch-carousel__dot:hover {
    background: var(--ch-color-border-strong);
    transform: scale(1.2);
}

.ch-carousel__dot--active {
    background: var(--ch-color-primary);
    transform: scale(1.3);
}

.ch-carousel__dot:focus-visible {
    outline: 2px solid var(--ch-color-primary);
    outline-offset: 2px;
}

/* Counter */
.ch-carousel__counter {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-3);
    font-size: var(--ch-text-sm);
    color: var(--ch-color-text-muted);
}

.ch-carousel__counter-current {
    font-weight: var(--ch-font-semibold);
    color: var(--ch-color-text);
}

/* Thumbnails */
.ch-carousel__thumbnails {
    display: flex;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-4);
    overflow-x: auto;
    padding: var(--ch-space-2);
    scroll-snap-type: x mandatory;
}

.ch-carousel__thumb {
    flex: 0 0 auto;
    width: 80px;
    height: 60px;
    border-radius: var(--ch-radius-md);
    overflow: hidden;
    cursor: pointer;
    border: 2px solid transparent;
    transition: all var(--ch-transition-fast);
    scroll-snap-align: center;
}

.ch-carousel__thumb:hover {
    border-color: var(--ch-color-border-strong);
}

.ch-carousel__thumb--active {
    border-color: var(--ch-color-primary);
}

.ch-carousel__thumb img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

/* Autoplay indicator */
.ch-carousel__autoplay {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: var(--ch-space-2);
    margin-top: var(--ch-space-3);
    font-size: var(--ch-text-xs);
    color: var(--ch-color-text-muted);
}

.ch-carousel__progress-ring {
    width: 20px;
    height: 20px;
    transform: rotate(-90deg);
}

.ch-carousel__progress-ring-bg {
    fill: none;
    stroke: var(--ch-color-border);
    stroke-width: 3;
}

.ch-carousel__progress-ring-fill {
    fill: none;
    stroke: var(--ch-color-primary);
    stroke-width: 3;
    stroke-linecap: round;
    stroke-dasharray: 56.52;
    stroke-dashoffset: 56.52;
    transition: stroke-dashoffset var(--ch-transition-fast) linear;
}

/* Fade transition variant */
.ch-carousel--fade .ch-carousel__track {
    display: block;
}

.ch-carousel--fade .ch-carousel__slide {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    opacity: 0;
    visibility: hidden;
    transition: opacity var(--ch-transition-normal) ease-out, 
                visibility var(--ch-transition-normal) ease-out;
}

.ch-carousel--fade .ch-carousel__slide--active {
    opacity: 1;
    visibility: visible;
    position: relative;
}

/* Card variant */
.ch-carousel--card .ch-carousel__slide {
    background: var(--ch-color-surface);
    border: 1px solid var(--ch-color-border);
    border-radius: var(--ch-radius-lg);
    overflow: hidden;
    box-shadow: var(--ch-shadow-sm);
}

.ch-carousel--card .ch-carousel__slide:hover {
    box-shadow: var(--ch-shadow-md);
    transform: translateY(-2px);
    transition: transform var(--ch-transition-fast), box-shadow var(--ch-transition-fast);
}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {
    .ch-carousel__track,
    .ch-carousel__slide,
    .ch-carousel__progress-ring-fill {
        transition: none !important;
        animation: none !important;
    }
}

/* RTL support */
[dir="rtl"] .ch-carousel__track {
    direction: rtl;
}

[dir="rtl"] .ch-carousel__nav--prev {
    left: auto;
    right: var(--ch-space-3);
}

[dir="rtl"] .ch-carousel__nav--next {
    right: auto;
    left: var(--ch-space-3);
}
"""


def _inject_carousel_css() -> None:
    """Inject carousel CSS once per session."""
    inject_css(CAROUSEL_CSS, key="carousel")


# ─── Type Definitions ────────────────────────────────────────────────────────

CarouselVariant = Literal["default", "fade", "card"]
CarouselNavigation = Literal["arrows", "dots", "both", "none"]


# ─── Data Structure ──────────────────────────────────────────────────────────

class CarouselSlide:
    """Represents a single carousel slide."""
    
    def __init__(
        self,
        content: str,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        image_url: Optional[str] = None,
        image_alt: Optional[str] = None,
    ):
        self.content = content
        self.title = title
        self.subtitle = subtitle
        self.image_url = image_url
        self.image_alt = image_alt
    
    def to_dict(self) -> dict:
        return {
            "content": self.content,
            "title": self.title,
            "subtitle": self.subtitle,
            "image_url": self.image_url,
            "image_alt": self.image_alt,
        }


# ─── Public API ──────────────────────────────────────────────────────────────

def carousel(
    slides: list[CarouselSlide],
    variant: CarouselVariant = "default",
    navigation: CarouselNavigation = "both",
    autoplay: bool = False,
    autoplay_interval: int = 5000,
    loop: bool = True,
    slides_per_view: int = 1,
    gap: str = "space-4",
    show_counter: bool = False,
    show_thumbnails: bool = False,
    key: Optional[str] = None,
) -> int:
    """Render a CodyHouse carousel.
    
    Args:
        slides: List of CarouselSlide objects
        variant: Visual variant (default, fade, card)
        navigation: Navigation style (arrows, dots, both, none)
        autoplay: Enable auto-advance
        autoplay_interval: Autoplay interval in ms
        loop: Loop infinitely
        slides_per_view: Number of slides visible at once
        gap: Gap between slides (space-1 to space-6)
        show_counter: Show slide counter (e.g., "1 / 5")
        show_thumbnails: Show thumbnail navigation
        key: Unique key for Streamlit state
    
    Returns:
        Current slide index
    
    Example:
        slides = [
            CarouselSlide("Content 1", title="Slide 1"),
            CarouselSlide("Content 2", title="Slide 2", image_url="https://..."),
        ]
        carousel(slides, variant="card", navigation="both")
    """
    _inject_carousel_css()
    
    state_key = f"_ch_carousel_index_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 0
    
    carousel_id = unique_id("carousel") if key is None else f"ch-carousel-{key}"
    current_index = st.session_state[state_key]
    
    # Validate index
    if current_index >= len(slides):
        current_index = 0
        st.session_state[state_key] = 0
    
    # Build HTML
    html_parts = []
    
    variant_classes = {
        "default": "",
        "fade": "ch-carousel--fade",
        "card": "ch-carousel--card",
    }
    
    variant_class = variant_classes.get(variant, "")
    
    html_parts.append(
        f'<div id="{carousel_id}" class="ch-carousel {variant_class}">'
    )
    
    # Track
    html_parts.append('<div class="ch-carousel__track">')
    
    for i, slide in enumerate(slides):
        slide_dict = slide.to_dict()
        is_active = i == current_index
        
        slide_classes = ["ch-carousel__slide"]
        if is_active and variant == "fade":
            slide_classes.append("ch-carousel__slide--active")
        
        slide_class_str = ' '.join(slide_classes)
        html_parts.append(f'<div class="{slide_class_str}" data-index="{i}">')
        
        # Image
        if slide.image_url:
            html_parts.append(
                f'<div class="ch-carousel__image">'
                f'<img src="{slide.image_url}" alt="{slide.image_alt or slide.title or ""}" loading="lazy">'
                f'</div>'
            )
        
        # Title/Subtitle
        if slide.title or slide.subtitle:
            html_parts.append('<div class="ch-carousel__caption">')
            if slide.title:
                html_parts.append(f'<h4 class="ch-carousel__title">{slide.title}</h4>')
            if slide.subtitle:
                html_parts.append(f'<p class="ch-carousel__subtitle">{slide.subtitle}</p>')
            html_parts.append('</div>')
        
        # Content
        html_parts.append(f'<div class="ch-carousel__content">{slide.content}</div>')
        
        html_parts.append('</div>')
    
    html_parts.append('</div>')  # track
    
    # Navigation arrows
    if navigation in ("arrows", "both"):
        html_parts.append(f'''
        <button class="ch-carousel__nav ch-carousel__nav--prev" 
                data-action="prev" 
                aria-label="Previous slide"
                {"disabled" if not loop and current_index == 0 else ""}>
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="15 18 9 12 15 6"></polyline>
            </svg>
        </button>
        <button class="ch-carousel__nav ch-carousel__nav--next" 
                data-action="next" 
                aria-label="Next slide"
                {"disabled" if not loop and current_index == len(slides) - 1 else ""}>
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
        </button>
        ''')
    
    # Dots
    if navigation in ("dots", "both"):
        dots_html = ['<div class="ch-carousel__dots" role="tablist" aria-label="Slide navigation">']
        for i in range(len(slides)):
            active = "ch-carousel__dot--active" if i == current_index else ""
            dots_html.append(
                f'<button class="ch-carousel__dot {active}" '
                f'data-index="{i}" '
                f'role="tab" '
                f'aria-selected="{str(i == current_index).lower()}" '
                f'aria-label="Go to slide {i + 1}"></button>'
            )
        dots_html.append('</div>')
        html_parts.append(''.join(dots_html))
    
    # Counter
    if show_counter:
        html_parts.append(f'''
        <div class="ch-carousel__counter">
            <span class="ch-carousel__counter-current">{current_index + 1}</span>
            <span aria-hidden="true">/</span>
            <span>{len(slides)}</span>
        </div>
        ''')
    
    # Thumbnails
    if show_thumbnails:
        thumbs_html = ['<div class="ch-carousel__thumbnails" role="tablist">']
        for i, slide in enumerate(slides):
            active = "ch-carousel__thumb--active" if i == current_index else ""
            thumb_img = slide.image_url or "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 80 60'%3E%3Crect fill='%23334155' width='80' height='60'/%3E%3C/svg%3E"
            thumbs_html.append(
                f'<button class="ch-carousel__thumb {active}" '
                f'data-index="{i}" '
                f'aria-label="{slide.title or f"Slide {i + 1}"}">'
                f'<img src="{thumb_img}" alt="" loading="lazy">'
                f'</button>'
            )
        thumbs_html.append('</div>')
        html_parts.append(''.join(thumbs_html))
    
    # Autoplay progress ring
    if autoplay:
        html_parts.append(f'''
        <div class="ch-carousel__autoplay">
            <svg class="ch-carousel__progress-ring" viewBox="0 0 20 20">
                <circle class="ch-carousel__progress-ring-bg" cx="10" cy="10" r="9"></circle>
                <circle class="ch-carousel__progress-ring-fill" cx="10" cy="10" r="9" style="stroke-dashoffset: 56.52;"></circle>
            </svg>
            <span>Auto-advance: {autoplay_interval // 1000}s</span>
        </div>
        ''')
    
    html_parts.append('</div>')  # carousel container
    
    # JavaScript
    js_code = f"""
    <script>
    (function() {{
        const carousel = document.getElementById('{carousel_id}');
        if (!carousel) return;
        
        const track = carousel.querySelector('.ch-carousel__track');
        const slides = carousel.querySelectorAll('.ch-carousel__slide');
        const dots = carousel.querySelectorAll('.ch-carousel__dot');
        const thumbs = carousel.querySelectorAll('.ch-carousel__thumb');
        const prevBtn = carousel.querySelector('.ch-carousel__nav--prev');
        const nextBtn = carousel.querySelector('.ch-carousel__nav--next');
        
        const totalSlides = {len(slides)};
        const slidesPerView = {slides_per_view};
        const loop = {str(loop).lower()};
        const variant = '{variant}';
        const autoplay = {str(autoplay).lower()};
        const autoplayInterval = {autoplay_interval};
        const stateKey = '{state_key}';
        
        let currentIndex = {current_index};
        let autoplayTimer = null;
        let progressTimer = null;
        const progressRing = carousel.querySelector('.ch-carousel__progress-ring-fill');
        
        // Calculate slide width
        function getSlideWidth() {{
            const carouselRect = carousel.getBoundingClientRect();
            return carouselRect.width / slidesPerView;
        }}
        
        function updateCarousel(animate = true) {{
            const slideWidth = getSlideWidth();
            const maxIndex = totalSlides - slidesPerView;
            
            // Clamp index
            if (currentIndex < 0) {{
                currentIndex = loop ? maxIndex : 0;
            }} else if (currentIndex > maxIndex) {{
                currentIndex = loop ? 0 : maxIndex;
            }}
            
            const translateX = -currentIndex * slideWidth;
            
            if (variant === 'fade') {{
                slides.forEach((slide, i) => {{
                    if (i === currentIndex) {{
                        slide.classList.add('ch-carousel__slide--active');
                    }} else {{
                        slide.classList.remove('ch-carousel__slide--active');
                    }}
                }});
            }} else {{
                track.style.transition = animate ? 'transform 0.3s ease-out' : 'none';
                track.style.transform = `translateX(${{translateX}}px)`;
            }}
            
            // Update dots
            dots.forEach((dot, i) => {{
                if (i === currentIndex) {{
                    dot.classList.add('ch-carousel__dot--active');
                    dot.setAttribute('aria-selected', 'true');
                }} else {{
                    dot.classList.remove('ch-carousel__dot--active');
                    dot.setAttribute('aria-selected', 'false');
                }}
            }});
            
            // Update thumbnails
            thumbs.forEach((thumb, i) => {{
                if (i === currentIndex) {{
                    thumb.classList.add('ch-carousel__thumb--active');
                }} else {{
                    thumb.classList.remove('ch-carousel__thumb--active');
                }}
            }});
            
            // Update counter
            const counterCurrent = carousel.querySelector('.ch-carousel__counter-current');
            if (counterCurrent) {{
                counterCurrent.textContent = currentIndex + 1;
            }}
            
            // Update nav buttons
            if (!loop) {{
                if (prevBtn) prevBtn.disabled = currentIndex === 0;
                if (nextBtn) nextBtn.disabled = currentIndex >= maxIndex;
            }}
            
            // Notify Streamlit
            window.parent.postMessage({{
                type: 'streamlit:setComponentValue',
                key: '{carousel_id}',
                value: currentIndex
            }}, '*');
        }}
        
        function goToSlide(index, animate = true) {{
            currentIndex = index;
            updateCarousel(animate);
            resetAutoplay();
        }}
        
        function nextSlide() {{
            goToSlide(currentIndex + 1);
        }}
        
        function prevSlide() {{
            goToSlide(currentIndex - 1);
        }}
        
        function resetAutoplay() {{
            if (!autoplay) return;
            
            clearInterval(autoplayTimer);
            clearInterval(progressTimer);
            
            if (progressRing) {{
                progressRing.style.strokeDashoffset = 56.52;
                progressRing.style.transition = 'none';
                // Force reflow
                progressRing.getBoundingClientRect();
                progressRing.style.transition = `stroke-dashoffset ${{autoplayInterval}}ms linear`;
                progressRing.style.strokeDashoffset = 0;
            }}
            
            autoplayTimer = setInterval(() => {{
                nextSlide();
            }}, autoplayInterval);
            
            progressTimer = setInterval(() => {{
                if (progressRing) {{
                    progressRing.style.transition = 'stroke-dashoffset 100ms linear';
                }}
            }}, 100);
        }}
        
        function pauseAutoplay() {{
            clearInterval(autoplayTimer);
            clearInterval(progressTimer);
            if (progressRing) {{
                progressRing.style.transition = 'none';
            }}
        }}
        
        // Event listeners
        if (prevBtn) {{
            prevBtn.addEventListener('click', () => {{
                prevSlide();
            }});
        }}
        
        if (nextBtn) {{
            nextBtn.addEventListener('click', () => {{
                nextSlide();
            }});
        }}
        
        // Dot navigation
        dots.forEach((dot, i) => {{
            dot.addEventListener('click', () => goToSlide(i));
        }});
        
        // Thumbnail navigation
        thumbs.forEach((thumb, i) => {{
            thumb.addEventListener('click', () => goToSlide(i));
        }});
        
        // Keyboard navigation
        carousel.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowLeft') {{
                e.preventDefault();
                prevSlide();
            }} else if (e.key === 'ArrowRight') {{
                e.preventDefault();
                nextSlide();
            }}
        }});
        
        // Pause on hover
        carousel.addEventListener('mouseenter', pauseAutoplay);
        carousel.addEventListener('mouseleave', resetAutoplay);
        
        // Touch/swipe support
        let touchStartX = 0;
        let touchEndX = 0;
        
        carousel.addEventListener('touchstart', (e) => {{
            touchStartX = e.changedTouches[0].screenX;
        }}, {{ passive: true }});
        
        carousel.addEventListener('touchend', (e) => {{
            touchEndX = e.changedTouches[0].screenX;
            handleSwipe();
        }}, {{ passive: true }});
        
        function handleSwipe() {{
            const diff = touchStartX - touchEndX;
            if (Math.abs(diff) > 50) {{
                if (diff > 0) {{
                    nextSlide();
                }} else {{
                    prevSlide();
                }}
            }}
        }}
        
        // Resize handler
        let resizeTimeout;
        window.addEventListener('resize', () => {{
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => updateCarousel(false), 100);
        }});
        
        // Initialize
        updateCarousel(false);
        
        if (autoplay) {{
            resetAutoplay();
        }}
        
        // Expose goToSlide for external calls
        window.goToSlide_{carousel_id} = goToSlide;
    }})();
    </script>
    """
    
    html = ''.join(html_parts) + js_code
    st.components.v1.html(html, height=0, scrolling=False)
    
    return st.session_state[state_key]


def simple_carousel(
    slides: list[dict],
    **kwargs
) -> int:
    """Simplified carousel using dict items.
    
    Args:
        slides: List of dicts with keys: content, title, subtitle, image_url, image_alt
        **kwargs: Additional args passed to carousel()
    
    Example:
        simple_carousel([
            {"title": "Slide 1", "content": "Content 1", "image_url": "https://..."},
            {"title": "Slide 2", "content": "Content 2"},
        ], variant="card")
    """
    slide_objects = [
        CarouselSlide(
            content=s["content"],
            title=s.get("title"),
            subtitle=s.get("subtitle"),
            image_url=s.get("image_url"),
            image_alt=s.get("image_alt"),
        )
        for s in slides
    ]
    return carousel(slide_objects, **kwargs)