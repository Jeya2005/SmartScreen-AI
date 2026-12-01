# ui/charts.py
"""Altair chart builders for SmartScreen AI.

All charts use theme-aware colors and consistent styling.
"""

from __future__ import annotations

from typing import Any

import altair as alt
import numpy as np
import pandas as pd

from ui.theme import CHART_CATEGORICAL, CHART_SEQUENTIAL


# =============================================================================
# Chart Configuration
# =============================================================================

CHART_HEIGHT = 280
CHART_FONT = "Inter"
TITLE_FONT_SIZE = 14
AXIS_FONT_SIZE = 11
LEGEND_FONT_SIZE = 11

# Base chart configuration
BASE_CONFIG = {
    "font": CHART_FONT,
    "background": "transparent",
    "view": {"stroke": "transparent"},
    "title": {
        "fontSize": TITLE_FONT_SIZE,
        "fontWeight": 600,
        "color": "#F1F5F9",
        "anchor": "start",
        "offset": 4,
    },
    "axis": {
        "labelFontSize": AXIS_FONT_SIZE,
        "titleFontSize": AXIS_FONT_SIZE,
        "labelColor": "#94A3B8",
        "titleColor": "#94A3B8",
        "gridColor": "#334155",
        "domainColor": "#334155",
        "tickColor": "#334155",
    },
    "legend": {
        "labelFontSize": LEGEND_FONT_SIZE,
        "titleFontSize": LEGEND_FONT_SIZE,
        "labelColor": "#F1F5F9",
        "titleColor": "#F1F5F9",
        "orient": "bottom",
        "direction": "horizontal",
        "padding": 8,
    },
    "range": {
        "category": CHART_CATEGORICAL,
        "heatmap": CHART_SEQUENTIAL,
    },
}


def configure_chart(chart: alt.Chart, height: int = CHART_HEIGHT) -> alt.Chart:
    """Apply standard configuration to a chart."""
    return chart.properties(height=height).configure(**BASE_CONFIG)


# =============================================================================
# Bar Charts (Horizontal)
# =============================================================================

def horizontal_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    title: str | None = None,
    x_title: str | None = None,
    y_title: str | None = None,
    sort: str | list | None = "-x",
    height: int = CHART_HEIGHT,
    tooltip: list[str] | None = None,
    show_values: bool = True,
) -> alt.Chart:
    """Create a horizontal bar chart.

    Args:
        df: DataFrame with data
        x: Column for bar length (quantitative)
        y: Column for categories (nominal)
        color: Optional color encoding column
        title: Chart title
        x_title: X-axis title
        y_title: Y-axis title
        sort: Sort order for y-axis
        height: Chart height
        tooltip: Tooltip columns
        show_values: Show value labels on bars
    """
    encodings = {
        "x": alt.X(f"{x}:Q", title=x_title or x, axis=alt.Axis(grid=True)),
        "y": alt.Y(f"{y}:N", title=y_title or y, sort=sort, axis=alt.Axis(grid=False)),
        "tooltip": [alt.Tooltip(f"{c}:Q" if df[c].dtype in ("int64", "float64") else f"{c}:N", title=c) for c in (tooltip or [x, y])],
    }
    if color:
        encodings["color"] = alt.Color(f"{color}:N", legend=alt.Legend(orient="bottom"))

    bars = alt.Chart(df).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(**encodings)

    if show_values:
        text = alt.Chart(df).mark_text(
            align="left",
            baseline="middle",
            dx=4,
            fontSize=10,
            fontWeight=500,
            color="#F1F5F9",
        ).encode(
            x=alt.X(f"{x}:Q"),
            y=alt.Y(f"{y}:N", sort=sort),
            text=alt.Text(f"{x}:Q", format=",.0f"),
        )
        chart = bars + text
    else:
        chart = bars

    if title:
        chart = chart.properties(title=title)

    return configure_chart(chart, height)


def grouped_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    title: str | None = None,
    x_title: str | None = None,
    y_title: str | None = None,
    height: int = CHART_HEIGHT,
    stacked: bool = False,
) -> alt.Chart:
    """Create a grouped (or stacked) bar chart."""
    encodings = {
        "x": alt.X(f"{x}:Q", title=x_title or x, axis=alt.Axis(grid=True), stack="zero" if stacked else None),
        "y": alt.Y(f"{y}:N", title=y_title or y, axis=alt.Axis(grid=False)),
        "color": alt.Color(f"{color}:N", legend=alt.Legend(orient="bottom")),
        "xOffset": alt.XOffset(f"{color}:N") if not stacked else None,
        "tooltip": [alt.Tooltip(f"{c}:Q" if df[c].dtype in ("int64", "float64") else f"{c}:N", title=c) for c in [x, y, color]],
    }
    # Remove None values
    encodings = {k: v for k, v in encodings.items() if v is not None}

    chart = alt.Chart(df).mark_bar(cornerRadius=3).encode(**encodings)

    if title:
        chart = chart.properties(title=title)

    return configure_chart(chart, height)


# =============================================================================
# Line / Area Charts (Time Series)
# =============================================================================

def time_series_chart(
    df: pd.DataFrame,
    x: str,
    y: str | list[str],
    color: str | None = None,
    title: str | None = None,
    x_title: str | None = None,
    y_title: str | None = None,
    chart_type: str = "line",  # "line", "area", "point"
    height: int = CHART_HEIGHT,
    stroke_dash: list | None = None,
    tooltip: list[str] | None = None,
) -> alt.Chart:
    """Create a time series chart (line, area, or point).

    Args:
        df: DataFrame with time series data
        x: Date/time column
        y: Value column(s) - single str or list of str
        color: Series column (if y is single column)
        title: Chart title
        x_title: X-axis title
        y_title: Y-axis title
        chart_type: "line" | "area" | "point"
        height: Chart height
        stroke_dash: Dash pattern for specific series
        tooltip: Tooltip columns
    """
    # Prepare data in long format if y is a list
    if isinstance(y, list):
        plot_df = df.melt(id_vars=[x], value_vars=y, var_name="series", value_name="value")
        y_col = "value:Q"
        color_col = "series:N"
    else:
        plot_df = df.copy()
        y_col = f"{y}:Q"
        color_col = f"{color}:N" if color else None

    # Ensure datetime
    plot_df[x] = pd.to_datetime(plot_df[x])

    encodings = {
        "x": alt.X(f"{x}:T", title=x_title or x, axis=alt.Axis(grid=True, format="%b %d")),
        "y": alt.Y(y_col, title=y_title or (y if isinstance(y, str) else "Value"), scale=alt.Scale(zero=False), axis=alt.Axis(grid=True)),
        "tooltip": [alt.Tooltip(f"{c}:Q" if plot_df[c].dtype in ("int64", "float64") else f"{c}:N", title=c) for c in (tooltip or [x, y_col.replace(":Q", "")] + ([color] if color else []))],
    }
    if color_col:
        encodings["color"] = alt.Color(color_col, legend=alt.Legend(orient="bottom"))

    # Choose mark type
    if chart_type == "area":
        mark = alt.Chart(plot_df).mark_area(opacity=0.4, line=True, interpolate="monotone")
    elif chart_type == "point":
        mark = alt.Chart(plot_df).mark_point(opacity=0.6, size=30, filled=True)
    else:
        mark = alt.Chart(plot_df).mark_line(interpolate="monotone", strokeWidth=2)

    if stroke_dash and color_col:
        encodings["strokeDash"] = alt.StrokeDash(color_col, legend=None)

    chart = mark.encode(**encodings)

    if title:
        chart = chart.properties(title=title)

    return configure_chart(chart, height)


# =============================================================================
# Histogram / Distribution
# =============================================================================

def histogram(
    df: pd.DataFrame,
    x: str,
    bins: int = 20,
    title: str | None = None,
    x_title: str | None = None,
    y_title: str = "Count",
    height: int = CHART_HEIGHT,
    color: str = CHART_CATEGORICAL[0],
) -> alt.Chart:
    """Create a histogram."""
    chart = alt.Chart(df).mark_bar(
        cornerRadiusTopLeft=3,
        cornerRadiusTopRight=3,
        color=color,
        opacity=0.8,
    ).encode(
        alt.X(f"{x}:Q", bin=alt.Bin(maxbins=bins), title=x_title or x, axis=alt.Axis(grid=True)),
        alt.Y("count()", title=y_title, axis=alt.Axis(grid=True)),
        tooltip=[alt.Tooltip(f"{x}:Q", title=x_title or x, bin=True), alt.Tooltip("count():Q", title="Count")],
    )

    if title:
        chart = chart.properties(title=title)

    return configure_chart(chart, height)


# =============================================================================
# Heuristic Model Feature-Term Signal Chart
# =============================================================================

def explanation_chart(
    explanations: list[dict],
    title: str = "Keywords driving prediction",
    height: int = 300,
    max_features: int = 12,
) -> alt.Chart:
    """Create a horizontal bar chart for heuristic model feature-term signals.

    These values are not SHAP attributions or causal explanations.

    Args:
        explanations: List of dicts with 'feature' and 'value' keys
        title: Chart title
        height: Chart height
        max_features: Max features to display
    """
    if not explanations:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    # Validate and clean input data to prevent Vega-Lite scale domain warnings
    valid_explanations = []
    for exp in explanations[:max_features]:
        if not isinstance(exp, dict):
            continue
        feature = exp.get("feature")
        value = exp.get("value")
        # Skip entries with missing or invalid data
        if feature is None or value is None:
            continue
        # Ensure value is a valid finite number
        try:
            value_float = float(value)
            if not (value_float == value_float and abs(value_float) != float('inf')):  # NaN or Inf check
                continue
        except (TypeError, ValueError):
            continue
        # Ensure feature is a non-empty string
        feature_str = str(feature).strip()
        if not feature_str:
            continue
        valid_explanations.append({"feature": feature_str, "value": value_float})

    if not valid_explanations:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No valid data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    df = pd.DataFrame(valid_explanations)
    df["abs_value"] = df["value"].abs()
    df["direction"] = df["value"].apply(lambda v: "positive" if v >= 0 else "negative")
    df = df.sort_values("abs_value", ascending=True)  # For horizontal, smallest at top

    chart = alt.Chart(df).mark_bar(cornerRadius=3).encode(
        x=alt.X("value:Q", title="Heuristic signal value", axis=alt.Axis(grid=True)),
        y=alt.Y("feature:N", title=None, sort=None, axis=alt.Axis(grid=False, labelLimit=200)),
        color=alt.Color(
            "direction:N",
            scale=alt.Scale(
                domain=["positive", "negative"],
                range=["#34D399", "#F87171"],
            ),
            legend=alt.Legend(title="Direction", orient="bottom"),
        ),
        tooltip=[
            alt.Tooltip("feature:N", title="Feature"),
            alt.Tooltip("value:Q", title="Heuristic signal value", format="+.3f"),
        ],
    ).properties(title=title)

    # Add zero line
    zero_line = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(
        color="#94A3B8", strokeWidth=1, strokeDash=[4, 4]
    ).encode(x="x:Q")

    return configure_chart((chart + zero_line), height)


# =============================================================================
# Confidence Distribution / Gauge Charts
# =============================================================================

def confidence_distribution(
    df: pd.DataFrame,
    value_col: str = "confidence",
    bins: list = None,
    labels: list = None,
    title: str = "Confidence Distribution",
    height: int = CHART_HEIGHT,
    threshold: float = None,
) -> alt.Chart:
    """Create a histogram of confidence scores with optional threshold line."""
    if bins is None:
        bins = [0, 50, 70, 85, 95, 100]
    if labels is None:
        labels = ["<50%", "50-70%", "70-85%", "85-95%", "95-100%"]

    # Validate and clean input data
    if df.empty or value_col not in df.columns:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    # Clean the data: drop NaN, inf, and non-numeric values
    df = df.copy()
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna(subset=[value_col])
    # Remove infinite values
    df = df[np.isfinite(df[value_col])]
    
    if df.empty:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No valid data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    df["bucket"] = pd.cut(df[value_col], bins=bins, labels=labels, include_lowest=True)
    bucket_counts = df["bucket"].value_counts().reindex(labels, fill_value=0).reset_index()
    bucket_counts.columns = ["bucket", "count"]

    chart = alt.Chart(bucket_counts).mark_bar(
        cornerRadiusTopLeft=3,
        cornerRadiusTopRight=3,
        color=CHART_CATEGORICAL[0],
    ).encode(
        x=alt.X("bucket:N", title=None, axis=alt.Axis(grid=False)),
        y=alt.Y("count:Q", title="Resumes", axis=alt.Axis(grid=True)),
        tooltip=[alt.Tooltip("bucket:N", title="Range"), alt.Tooltip("count:Q", title="Count")],
    ).properties(title=title)

    # Add threshold marker if provided. The x-axis is ordinal (bucket:N),
    # so a quantitative rule cannot be layered on it; instead draw the
    # rule at the left band boundary of the first bucket that starts at
    # or above the threshold (bandOffset=-0.5).
    if (
        threshold is not None
        and len(bins) > 1
        and len(labels) == len(bins) - 1
    ):
        boundary_label = None
        for lower_edge, label in zip(bins[1:], labels[1:]):
            if lower_edge is not None and threshold <= lower_edge:
                boundary_label = label
                break
        if boundary_label is None:
            boundary_label = labels[-1]
        threshold_line = alt.Chart(
            pd.DataFrame({"bucket": [boundary_label]})
        ).mark_rule(
            color="#FBBF24", strokeWidth=2, strokeDash=[4, 4]
        ).encode(
            x=alt.X("bucket:N", bandPosition=0, axis=None),
        )
        chart = chart + threshold_line

    return configure_chart(chart, height)


# =============================================================================
# Daily Volume Time Series
# =============================================================================

def daily_volume_chart(
    df: pd.DataFrame,
    date_col: str = "date",
    count_col: str = "count",
    title: str = "Daily Volume",
    height: int = CHART_HEIGHT,
    show_area: bool = True,
) -> alt.Chart:
    """Create a daily volume chart with line + area."""
    # Validate and clean input data
    if df.empty or date_col not in df.columns or count_col not in df.columns:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    plot_df = df.copy()
    # Clean date column
    plot_df[date_col] = pd.to_datetime(plot_df[date_col], errors="coerce")
    # Clean count column
    plot_df[count_col] = pd.to_numeric(plot_df[count_col], errors="coerce")
    # Drop invalid rows
    plot_df = plot_df.dropna(subset=[date_col, count_col])
    # Remove infinite values
    plot_df = plot_df[np.isfinite(plot_df[count_col])]
    
    if plot_df.empty:
        return alt.Chart(pd.DataFrame({"x": [0], "y": ["No valid data"]})).mark_text().encode(
            x="x:Q", y="y:N", text="y:N"
        ).properties(title=title, height=height)

    plot_df = plot_df.sort_values(date_col)
    
    line = alt.Chart(plot_df).mark_line(
        color=CHART_CATEGORICAL[0],
        strokeWidth=2,
        interpolate="monotone",
    ).encode(
        x=alt.X(f"{date_col}:T", title=None, axis=alt.Axis(grid=True, format="%b %d")),
        y=alt.Y(f"{count_col}:Q", title="Resumes", axis=alt.Axis(grid=True)),
        tooltip=[
            alt.Tooltip(f"{date_col}:T", title="Date", format="%Y-%m-%d"),
            alt.Tooltip(f"{count_col}:Q", title="Resumes"),
        ],
    )

    if show_area:
        area = alt.Chart(plot_df).mark_area(
            color=CHART_CATEGORICAL[0],
            opacity=0.15,
            interpolate="monotone",
        ).encode(
            x=f"{date_col}:T",
            y=f"{count_col}:Q",
        )
        chart = area + line
    else:
        chart = line

    chart = chart.properties(title=title)
    return configure_chart(chart, height)


# =============================================================================
# Heatmap / Correlation
# =============================================================================

def heatmap(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    title: str | None = None,
    height: int = CHART_HEIGHT,
    x_title: str | None = None,
    y_title: str | None = None,
) -> alt.Chart:
    """Create a heatmap for co-occurrence / correlation matrices."""
    chart = alt.Chart(df).mark_rect().encode(
        x=alt.X(f"{x}:N", title=x_title or x, axis=alt.Axis(grid=False, labelAngle=0)),
        y=alt.Y(f"{y}:N", title=y_title or y, axis=alt.Axis(grid=False), sort=alt.EncodingSortField(field=color, order="descending")),
        color=alt.Color(f"{color}:Q", scale=alt.Scale(scheme="blues"), legend=alt.Legend(orient="bottom", title="Co-occurrence")),
        tooltip=[
            alt.Tooltip(f"{x}:N", title=x_title or x),
            alt.Tooltip(f"{y}:N", title=y_title or y),
            alt.Tooltip(f"{color}:Q", title="Count", format=",.0f"),
        ],
    ).properties(title=title)

    return configure_chart(chart, height)


# =============================================================================
# Sparklines (for metrics)
# =============================================================================

def sparkline_data(values: list[float], dates: list = None) -> list[dict]:
    """Format data for st.metric chart_data."""
    if dates:
        return [{"date": d, "value": v} for d, v in zip(dates, values)]
    return [{"value": v} for v in values]


# =============================================================================
# Utility: Apply theme to existing chart
# =============================================================================

def apply_theme(chart: alt.Chart) -> alt.Chart:
    """Apply standard theme configuration to any Altair chart."""
    return configure_chart(chart)