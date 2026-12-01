# ui/custom/confidence_gauge.py
"""CCv2 Confidence Gauge Component - Animated SVG arc gauge with reduced-motion support."""

import streamlit as st
import json


# Inline HTML/JS for the confidence gauge component
_CONFIDENCE_GAUGE_HTML = """
<div id="gauge-root" style="width: 100%; aspect-ratio: 1 / 0.6; max-width: 200px; margin: 0 auto;"></div>
"""

_CONFIDENCE_GAUGE_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector("#gauge-root");
  if (!root) return;

  const value = data?.value ?? 0;
  const label = data?.label ?? "Confidence";
  const size = data?.size ?? 160;
  const strokeWidth = data?.strokeWidth ?? 12;
  const animate = data?.animate ?? true;
  const reducedMotion = data?.reducedMotion ?? false;

  // Check for prefers-reduced-motion
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const shouldAnimate = animate && !reducedMotion && !prefersReducedMotion;

  // Keep the gauge color neutral: the value is a model output, not a
  // candidate-fit or hiring-success classification.
  function getColor(_value) {
    return "var(--st-primary-color, #60A5FA)";
  }

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = Math.max(0, Math.min(1, value / 100));
  const dashOffset = circumference * (1 - progress);

  // Build SVG
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("width", size);
  svg.setAttribute("height", size * 0.65);
  svg.setAttribute("viewBox", `0 0 ${size} ${size * 0.65}`);
  svg.style.transform = "rotate(-90deg)";

  // Background track
  const bgCircle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  bgCircle.setAttribute("cx", size / 2);
  bgCircle.setAttribute("cy", size / 2);
  bgCircle.setAttribute("r", radius);
  bgCircle.setAttribute("fill", "none");
  bgCircle.setAttribute("stroke", "var(--st-secondary-background-color, #1E293B)");
  bgCircle.setAttribute("stroke-width", strokeWidth);
  svg.appendChild(bgCircle);

  // Progress arc
  const progressCircle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  progressCircle.setAttribute("cx", size / 2);
  progressCircle.setAttribute("cy", size / 2);
  progressCircle.setAttribute("r", radius);
  progressCircle.setAttribute("fill", "none");
  progressCircle.setAttribute("stroke", getColor(value));
  progressCircle.setAttribute("stroke-width", strokeWidth);
  progressCircle.setAttribute("stroke-linecap", "round");
  progressCircle.setAttribute("stroke-dasharray", circumference);
  progressCircle.setAttribute("stroke-dashoffset", shouldAnimate ? circumference : dashOffset);
  progressCircle.style.transition = shouldAnimate ? "stroke-dashoffset 1.2s cubic-bezier(0.4, 0, 0.2, 1), stroke 0.3s" : "none";
  svg.appendChild(progressCircle);

  // Center text
  const textGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
  textGroup.setAttribute("transform", `translate(${size / 2}, ${size / 2 + 8})`);

  const valueText = document.createElementNS("http://www.w3.org/2000/svg", "text");
  valueText.setAttribute("text-anchor", "middle");
  valueText.setAttribute("dominant-baseline", "middle");
  valueText.setAttribute("font-size", "28");
  valueText.setAttribute("font-weight", "700");
  valueText.setAttribute("fill", "var(--st-text-color, #F1F5F9)");
  valueText.setAttribute("font-family", "var(--st-font, Inter), sans-serif");
  valueText.textContent = shouldAnimate ? "0" : `${value}%`;
  textGroup.appendChild(valueText);

  const labelText = document.createElementNS("http://www.w3.org/2000/svg", "text");
  labelText.setAttribute("text-anchor", "middle");
  labelText.setAttribute("dominant-baseline", "middle");
  labelText.setAttribute("font-size", "11");
  labelText.setAttribute("fill", "var(--st-text-muted-color, #94A3B8)");
  labelText.setAttribute("font-family", "var(--st-font, Inter), sans-serif");
  labelText.setAttribute("dy", "22");
  labelText.textContent = label;
  textGroup.appendChild(labelText);

  svg.appendChild(textGroup);
  root.appendChild(svg);

  // Animation state - declare at function scope so update() can always access it
  let current = shouldAnimate ? 0 : value;

  // Animate value on mount
  if (shouldAnimate) {
    const target = value;
    const duration = 1200;
    const startTime = performance.now();

    function animateValue(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
      current = target * eased;
      valueText.textContent = `${Math.round(current)}%`;
      progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - current / 100));
      progressCircle.setAttribute("stroke", getColor(current));

      if (progress < 1) {
        requestAnimationFrame(animateValue);
      } else {
        valueText.textContent = `${target}%`;
        progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - target / 100));
        progressCircle.setAttribute("stroke", getColor(target));
      }
    }

    requestAnimationFrame(animateValue);
  }

  // Listen for reduced-motion changes
  const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const handleMotionChange = () => {
    // Component will re-render with new reducedMotion prop
  };
  mediaQuery.addEventListener?.("change", handleMotionChange);

  // Update on data change
  return {
    update(data) {
      const newValue = data?.value ?? 0;
      const newLabel = data?.label ?? label;
      const newReducedMotion = data?.reducedMotion ?? reducedMotion;
      const newAnimate = data?.animate ?? animate;
      
      const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const shouldAnimateNow = newAnimate && !newReducedMotion && !prefersReducedMotion;

      const target = Math.max(0, Math.min(100, newValue));

      // Animate to new value
      const startValue = current || 0;
      const startTime = performance.now();
      const duration = shouldAnimateNow ? 600 : 0;

      function animateUpdate(now) {
        if (duration === 0) {
          current = target;
          valueText.textContent = `${target}%`;
          progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - target / 100));
          progressCircle.setAttribute("stroke", getColor(target));
          labelText.textContent = newLabel;
          return;
        }

        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const interpolated = startValue + (target - startValue) * eased;
        current = interpolated;
        valueText.textContent = `${Math.round(current)}%`;
        progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - current / 100));
        progressCircle.setAttribute("stroke", getColor(current));

        if (progress < 1) {
          requestAnimationFrame(animateUpdate);
        } else {
          current = target;
          valueText.textContent = `${target}%`;
          progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - target / 100));
          progressCircle.setAttribute("stroke", getColor(target));
        }
      }

      if (shouldAnimateNow) {
        requestAnimationFrame(animateUpdate);
      } else {
        // Immediate update
        current = target;
        valueText.textContent = `${target}%`;
        progressCircle.setAttribute("stroke-dashoffset", circumference * (1 - target / 100));
        progressCircle.setAttribute("stroke", getColor(target));
      }
      
      labelText.textContent = newLabel;
    },
    
    destroy() {
      mediaQuery.removeEventListener?.("change", handleMotionChange);
    }
  };
}
"""

# Register the component
_confidence_gauge = st.components.v2.component(
    "confidence_gauge",
    html=_CONFIDENCE_GAUGE_HTML,
    js=_CONFIDENCE_GAUGE_JS,
)


def confidence_gauge(
    value: float,
    label: str = "Confidence",
    size: int = 140,
    stroke_width: int = 10,
    animate: bool = True,
    key: str | None = None,
    reduced_motion: bool | None = None,
) -> None:
    """Render an animated confidence gauge with reduced-motion support.

    Args:
        value: Confidence value (0-100)
        label: Label text
        size: Gauge diameter in pixels (default 140 for integrated use)
        stroke_width: Arc stroke width
        animate: Animate on mount/update
        key: Component key for state persistence
        reduced_motion: Override reduced-motion preference (None = auto-detect)
    """
    # Auto-detect reduced motion if not explicitly set
    if reduced_motion is None:
        # We'll let the component handle auto-detection via matchMedia
        reduced_motion = False
    
    _confidence_gauge(
        data={
            "value": max(0, min(100, value)),
            "label": label,
            "size": size,
            "strokeWidth": stroke_width,
            "animate": animate,
            "reducedMotion": reduced_motion,
        },
        key=key,
        default={"value": 0},
        on_value_change=lambda: None,
    )