# ui/step_indicator.py
"""Step indicator component for processing pipeline visualization using native Streamlit components."""

from __future__ import annotations

import streamlit as st
from typing import Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class StepStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class PipelineStep:
    """A single step in the processing pipeline."""
    id: str
    label: str
    description: str = ""
    status: StepStatus = StepStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error: Optional[str] = None
    details: dict = field(default_factory=dict)

    @property
    def duration(self) -> Optional[float]:
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        elif self.start_time:
            return (datetime.now() - self.start_time).total_seconds()
        return None


# Default pipeline steps for resume processing
DEFAULT_PIPELINE_STEPS = [
    PipelineStep("parse", "Parse", "Extract text from PDF/DOCX/Image"),
    PipelineStep("clean", "Clean", "Normalize and clean extracted text"),
    PipelineStep("extract", "Extract", "Extract skills, entities, experience"),
    PipelineStep("embed", "Embed", "Create SBERT + TF-IDF vectors"),
    PipelineStep("predict", "Predict", "Predict job category with confidence"),
    PipelineStep("explain", "Explain", "Heuristic model feature-term signals"),
    PipelineStep("match", "Match", "Cosine similarity with job description"),
    PipelineStep("gap", "Gap", "Compare resume skills vs JD requirements"),
    PipelineStep("log", "Log", "Save to screening history"),
]


class PipelineTracker:
    """Track and display pipeline execution progress using native Streamlit."""

    def __init__(
        self,
        steps: list[PipelineStep] = None,
        key: str = "pipeline",
    ):
        self.steps = steps or DEFAULT_PIPELINE_STEPS.copy()
        self.key = key
        self._current_step_index = 0
        self._placeholder = None
        self._completed = False

    def start(self) -> None:
        """Start pipeline tracking."""
        self._current_step_index = 0
        self._completed = False
        for step in self.steps:
            step.status = StepStatus.PENDING
            step.start_time = None
            step.end_time = None
            step.error = None

    def next_step(self, step_id: str = None) -> Optional[PipelineStep]:
        """Advance to next step or specific step."""
        if step_id:
            for i, step in enumerate(self.steps):
                if step.id == step_id:
                    self._current_step_index = i
                    break
        else:
            self._current_step_index += 1

        if self._current_step_index >= len(self.steps):
            self._completed = True
            return None

        step = self.steps[self._current_step_index]
        step.status = StepStatus.RUNNING
        step.start_time = datetime.now()
        self._render()
        return step

    def complete_step(self, step_id: str = None, details: dict = None) -> None:
        """Mark current or specific step as completed."""
        if step_id:
            for step in self.steps:
                if step.id == step_id:
                    step.status = StepStatus.COMPLETED
                    step.end_time = datetime.now()
                    if details:
                        step.details.update(details)
                    break
        elif self._current_step_index < len(self.steps):
            step = self.steps[self._current_step_index]
            step.status = StepStatus.COMPLETED
            step.end_time = datetime.now()
            if details:
                step.details.update(details)

        self._render()

    def error_step(self, step_id: str = None, error: str = "") -> None:
        """Mark current or specific step as error."""
        if step_id:
            for step in self.steps:
                if step.id == step_id:
                    step.status = StepStatus.ERROR
                    step.end_time = datetime.now()
                    step.error = error
                    break
        elif self._current_step_index < len(self.steps):
            step = self.steps[self._current_step_index]
            step.status = StepStatus.ERROR
            step.end_time = datetime.now()
            step.error = error

        self._render()

    def skip_step(self, step_id: str) -> None:
        """Mark a step as skipped (e.g., JD match when no JD provided)."""
        for step in self.steps:
            if step.id == step_id:
                step.status = StepStatus.SKIPPED
                step.end_time = datetime.now()
                break
        self._render()

    def _get_status_icon(self, status: StepStatus) -> str:
        """Get emoji icon for step status."""
        return {
            StepStatus.PENDING: "⏳",
            StepStatus.RUNNING: "⟳",
            StepStatus.COMPLETED: "✓",
            StepStatus.ERROR: "✗",
            StepStatus.SKIPPED: "⏭",
        }.get(status, "❓")

    def _get_status_color(self, status: StepStatus) -> str:
        """Get color for step status badge."""
        return {
            StepStatus.PENDING: "gray",
            StepStatus.RUNNING: "blue",
            StepStatus.COMPLETED: "green",
            StepStatus.ERROR: "red",
            StepStatus.SKIPPED: "orange",
        }.get(status, "gray")

    def _get_status_label(self, status: StepStatus) -> str:
        """Get text label for step status."""
        return {
            StepStatus.PENDING: "pending",
            StepStatus.RUNNING: "running",
            StepStatus.COMPLETED: "done",
            StepStatus.ERROR: "error",
            StepStatus.SKIPPED: "skipped",
        }.get(status, "?")

    # ─── RENDER METHODS ────────────────────────────────────────────────────────

    def _render_horizontal(self) -> None:
        """Render horizontal step indicators (original)."""
        if self._placeholder is None:
            self._placeholder = st.empty()

        with self._placeholder.container():
            cols = st.columns(len(self.steps))

            for i, (step, col) in enumerate(zip(self.steps, cols)):
                with col:
                    icon = self._get_status_icon(step.status)
                    color = self._get_status_color(step.status)

                    if step.status == StepStatus.COMPLETED:
                        circle = "✓"
                    elif step.status == StepStatus.ERROR:
                        circle = "✗"
                    elif step.status == StepStatus.SKIPPED:
                        circle = "⏭"
                    elif step.status == StepStatus.RUNNING:
                        circle = "⟳"
                    else:
                        circle = str(i + 1)

                    st.markdown(f"### {icon}")
                    st.caption(step.label)
                    if step.description:
                        st.caption(step.description, help=step.description)

                    if step.duration is not None:
                        st.caption(f"{step.duration:.1f}s")
                    if step.error:
                        st.error(step.error)

            st.divider()

            with st.expander("Pipeline Details", expanded=False):
                for step in self.steps:
                    icon = self._get_status_icon(step.status)

                    col1, col2, col3 = st.columns([1, 4, 1])
                    with col1:
                        st.write(icon)
                    with col2:
                        st.write(f"**{step.label}**")
                        if step.description:
                            st.caption(step.description)
                        if step.details:
                            for k, v in step.details.items():
                                st.caption(f"  {k}: {v}")
                    with col3:
                        if step.duration is not None:
                            st.caption(f"{step.duration:.1f}s")
                        if step.error:
                            st.error(step.error)

    def _render_vertical_compact(self) -> None:
        """Render vertical compact stepper for sidebar/left panel."""
        if self._placeholder is None:
            self._placeholder = st.empty()

        with self._placeholder.container():
            with st.container(border=True):
                # Header with overall progress
                completed = sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)
                total = len(self.steps)
                running_step = next((s for s in self.steps if s.status == StepStatus.RUNNING), None)

                if running_step:
                    st.caption(f"PROCESSING PIPELINE  ·  {running_step.duration:.1f}s elapsed" if running_step.duration else "PROCESSING PIPELINE")
                elif self._completed:
                    total_duration = sum(s.duration for s in self.steps if s.duration)
                    st.caption(f"PIPELINE COMPLETE  ·  {total_duration:.1f}s total")
                else:
                    st.caption("PIPELINE READY")

                # Step list
                for i, step in enumerate(self.steps):
                    icon = self._get_status_icon(step.status)
                    color = self._get_status_color(step.status)
                    label = self._get_status_label(step.status)

                    # Build row
                    col1, col2, col3 = st.columns([1, 10, 2], gap="small", vertical_alignment="center")

                    with col1:
                        # Status indicator
                        if step.status == StepStatus.RUNNING:
                            st.html(f"<div style='text-align:center; font-size:1.2rem;'>{icon}</div>")
                        else:
                            st.html(f"<div style='text-align:center; font-size:1.1rem;'>{icon}</div>")

                    with col2:
                        # Step label + description
                        st.markdown(f"**{step.label}**")
                        if step.description:
                            st.caption(step.description)

                    with col3:
                        # Duration or status
                        if step.duration is not None:
                            st.caption(f"{step.duration:.1f}s")
                        elif step.status == StepStatus.RUNNING:
                            st.caption("running...")
                        else:
                            st.caption(label)

                    if step.error:
                        st.error(step.error)

                    # Divider between steps (not after last)
                    if i < len(self.steps) - 1:
                        st.html(
                            "<div style='margin: 4px 0; border-top: 1px solid var(--st-border-color, #334155);'></div>"
                        )

    def _render(self) -> None:
        """Default render - use horizontal for backward compatibility."""
        self._render_horizontal()

    def render_horizontal(self) -> None:
        """Render horizontal step indicators."""
        self._render_horizontal()

    def render_vertical_compact(self) -> None:
        """Render vertical compact stepper."""
        self._render_vertical_compact()

    def render_details(self) -> None:
        """Render just the detailed view (expander) part of the pipeline."""
        with st.expander("Pipeline Details", expanded=True):
            for step in self.steps:
                icon = self._get_status_icon(step.status)

                col1, col2, col3 = st.columns([1, 4, 1])
                with col1:
                    st.write(icon)
                with col2:
                    st.write(f"**{step.label}**")
                    if step.description:
                        st.caption(step.description)
                    if step.details:
                        for k, v in step.details.items():
                            st.caption(f"  {k}: {v}")
                with col3:
                    if step.duration is not None:
                        st.caption(f"{step.duration:.1f}s")
                    if step.error:
                        st.error(step.error)


# ─── Streamlit Integration Helpers ─────────────────────────────────────────────

def create_pipeline_tracker(
    steps: list[PipelineStep] = None,
    key: str = "pipeline",
) -> PipelineTracker:
    """Create a pipeline tracker with Streamlit session state persistence."""
    if f"{key}_tracker" not in st.session_state:
        st.session_state[f"{key}_tracker"] = PipelineTracker(steps, key)
    return st.session_state[f"{key}_tracker"]


def render_pipeline_status(tracker: PipelineTracker, mode: str = "horizontal") -> None:
    """Render pipeline status - call this in a fragment for live updates."""
    if mode == "vertical":
        tracker.render_vertical_compact()
    else:
        tracker.render_horizontal()


def run_pipeline_with_tracking(
    tracker: PipelineTracker,
    step_functions: dict[str, Callable],
    skip_conditions: dict[str, Callable] = None,
) -> dict:
    """Run pipeline steps with automatic tracking.

    Args:
        tracker: PipelineTracker instance
        step_functions: Dict mapping step_id -> function to execute
        skip_conditions: Dict mapping step_id -> function returning bool to skip

    Returns:
        Dict of step results
    """
    results = {}
    skip_conditions = skip_conditions or {}

    tracker.start()

    for step in tracker.steps:
        # Check skip condition
        if step.id in skip_conditions and skip_conditions[step.id]():
            tracker.skip_step(step.id)
            continue

        # Run step
        if step.id in step_functions:
            try:
                result = step_functions[step.id]()
                results[step.id] = result
                tracker.complete_step(step.id, details={"result": str(result)[:100]})
            except Exception as e:
                tracker.error_step(step.id, str(e))
                results[step.id] = {"error": str(e)}
                break

    return results