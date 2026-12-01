# ui/custom/resume_timeline.py
"""CCv2 Resume Timeline Component - Horizontal timeline for experience entries."""

import streamlit as st


_RESUME_TIMELINE_HTML = """
<div id="timeline-root" style="width: 100%;"></div>
"""

_RESUME_TIMELINE_JS = """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const root = parentElement.querySelector("#timeline-root");
  if (!root) return;

  const entries = data?.entries ?? [];
  const compact = data?.compact ?? false;

  // Clear and rebuild
  root.innerHTML = "";

  const container = document.createElement("div");
  container.style.cssText = `
    position: relative;
    padding-left: 24px;
    font-family: var(--st-font, Inter), sans-serif;
  `;

  // Vertical line
  const line = document.createElement("div");
  line.style.cssText = `
    position: absolute;
    left: 7px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--st-border-color, #334155);
  `;
  container.appendChild(line);

  entries.forEach((entry, index) => {
    const item = document.createElement("div");
    item.style.cssText = `
      position: relative;
      padding-bottom: ${compact ? "16px" : "24px"};
    `;

    // Dot
    const dot = document.createElement("div");
    dot.style.cssText = `
      position: absolute;
      left: -21px;
      top: 1px;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: ${entry.current ? "var(--st-success-color, #34D399)" : "var(--st-primary-color, #60A5FA)"};
      border: 3px solid var(--st-background-color, #0F172A);
      box-shadow: 0 0 0 2px ${entry.current ? "var(--st-success-color, #34D399)" : "var(--st-primary-color, #60A5FA)"};
      cursor: pointer;
      transition: transform 0.15s, box-shadow 0.15s;
    `;
    dot.addEventListener("mouseenter", () => {
      dot.style.transform = "scale(1.2)";
      dot.style.boxShadow = `0 0 0 3px ${entry.current ? "var(--st-success-color, #34D399)" : "var(--st-primary-color, #60A5FA)"}`;
    });
    dot.addEventListener("mouseleave", () => {
      dot.style.transform = "scale(1)";
      dot.style.boxShadow = `0 0 0 2px ${entry.current ? "var(--st-success-color, #34D399)" : "var(--st-primary-color, #60A5FA)"}`;
    });
    dot.addEventListener("click", () => {
      setTriggerValue("entry_click", { index, ...entry });
    });
    item.appendChild(dot);

    // Content
    const content = document.createElement("div");
    content.style.cssText = `
      background: var(--st-secondary-background-color, #1E293B);
      border: 1px solid var(--st-border-color, #334155);
      border-radius: 8px;
      padding: ${compact ? "10px 12px" : "12px 16px"};
    `;

    // Header row
    const header = document.createElement("div");
    header.style.cssText = `
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 8px;
      gap: 12px;
    `;

    const titleGroup = document.createElement("div");
    const role = document.createElement("div");
    role.style.cssText = `
      font-weight: 600;
      font-size: ${compact ? "13px" : "14px"};
      color: var(--st-text-color, #F1F5F9);
    `;
    role.textContent = entry.role;
    titleGroup.appendChild(role);

    if (entry.company) {
      const company = document.createElement("div");
      company.style.cssText = `
        font-size: ${compact ? "12px" : "13px"};
        color: var(--st-primary-color, #60A5FA);
        font-weight: 500;
        margin-top: 2px;
      `;
      company.textContent = entry.company;
      titleGroup.appendChild(company);
    }
    header.appendChild(titleGroup);

    // Date range
    const dateRange = document.createElement("div");
    dateRange.style.cssText = `
      font-size: ${compact ? "11px" : "12px"};
      color: var(--st-text-muted-color, #94A3B8);
      white-space: nowrap;
      flex-shrink: 0;
      padding-top: 2px;
    `;
    const start = entry.start_date ? new Date(entry.start_date).toLocaleDateString("en-US", { month: "short", year: "numeric" }) : "?";
    const end = entry.current ? "Present" : (entry.end_date ? new Date(entry.end_date).toLocaleDateString("en-US", { month: "short", year: "numeric" }) : "?");
    dateRange.textContent = `${start} – ${end}`;
    
    // Calculate and format duration from dates if available
    if (entry.start_date && (entry.end_date || entry.current)) {
      const startDate = new Date(entry.start_date);
      const endDate = entry.current ? new Date() : new Date(entry.end_date);
      const diffMs = endDate - startDate;
      const diffYears = diffMs / (1000 * 60 * 60 * 24 * 365.25);
      if (diffYears >= 1) {
        const years = Math.floor(diffYears);
        const months = Math.round((diffYears - years) * 12);
        let durationStr = "";
        if (years > 0 && months > 0) {
          durationStr = `${years}.${months > 5 ? 5 : 0} years`;
        } else if (years > 0) {
          durationStr = `${years} years`;
        } else {
          durationStr = `${months} months`;
        }
        dateRange.textContent += ` · ${durationStr}`;
      } else if (entry.duration) {
        // Fallback to provided duration
        dateRange.textContent += ` · ${entry.duration}`;
      }
    }
    header.appendChild(dateRange);

    content.appendChild(header);

    // Description
    if (entry.description) {
      const desc = document.createElement("div");
      desc.style.cssText = `
        font-size: ${compact ? "12px" : "13px"};
        color: var(--st-text-color, #F1F5F9);
        line-height: 1.5;
        white-space: pre-wrap;
      `;
      desc.textContent = entry.description;
      content.appendChild(desc);
    }

    // Skills tags
    if (entry.skills && entry.skills.length > 0) {
      const skillsWrap = document.createElement("div");
      skillsWrap.style.cssText = `
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 10px;
      `;
      entry.skills.slice(0, compact ? 5 : 8).forEach(skill => {
        const tag = document.createElement("span");
        tag.style.cssText = `
          font-size: 10px;
          padding: 2px 8px;
          background: var(--st-background-color, #0F172A);
          border: 1px solid var(--st-border-color, #334155);
          border-radius: 99px;
          color: var(--st-text-muted-color, #94A3B8);
        `;
        tag.textContent = skill;
        skillsWrap.appendChild(tag);
      });
      if (entry.skills.length > (compact ? 5 : 8)) {
        const more = document.createElement("span");
        more.style.cssText = `
          font-size: 10px;
          padding: 2px 8px;
          background: transparent;
          border: 1px dashed var(--st-border-color, #334155);
          border-radius: 99px;
          color: var(--st-text-muted-color, #94A3B8);
        `;
        more.textContent = `+${entry.skills.length - (compact ? 5 : 8)} more`;
        skillsWrap.appendChild(more);
      }
      content.appendChild(skillsWrap);
    }

    item.appendChild(content);
    container.appendChild(item);
  });

  root.appendChild(container);
}
"""

_resume_timeline = st.components.v2.component(
    "resume_timeline",
    html=_RESUME_TIMELINE_HTML,
    js=_RESUME_TIMELINE_JS,
)


from typing import Callable, Optional

import streamlit as st

def resume_timeline(
    entries: list[dict],
    compact: bool = False,
    key: Optional[str] = None,
    on_entry_click: Optional[Callable] = None,
    show_view_all: bool = True,
    view_all_label: str = "View full timeline",
) -> None:
    """Render a horizontal resume timeline.

    Args:
        entries: List of experience entries with keys:
            - role: str
            - company: str (optional)
            - start_date: str (ISO format)
            - end_date: str (ISO format, optional)
            - current: bool
            - duration: str (optional, e.g., "2 yr 3 mo")
            - description: str (optional)
            - skills: list[str] (optional)
        compact: Compact mode for dense layouts
        key: Component key
        on_entry_click: Callback when entry dot is clicked
        show_view_all: Show "View full timeline" link
        view_all_label: Label for the view all link
    """
    if show_view_all:
        st.link_button(view_all_label, "#", icon=":material/expand_more:", help="View full experience timeline", width='content')
    
    _resume_timeline(
        data={"entries": entries, "compact": compact},
        key=key,
        on_entry_click_change=on_entry_click or (lambda: None),
    )