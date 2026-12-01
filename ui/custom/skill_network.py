# ui/custom/skill_network.py
"""CCv2 Skill Network Component - Force-directed graph for skill co-occurrence."""

import streamlit as st


_SKILL_NETWORK_HTML = """
<div id="network-root" style="width: 100%; height: 400px;"></div>
"""

_SKILL_NETWORK_JS = """
export default function (component) {
  const { data, parentElement, setStateValue, setTriggerValue } = component;
  const root = parentElement.querySelector("#network-root");
  if (!root) return;

  // Use D3 from CDN
  if (!window.d3) {
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js";
    script.onload = initNetwork;
    document.head.appendChild(script);
    return;
  }
  initNetwork();

  function initNetwork() {
    const nodes = data?.nodes ?? [];
    const links = data?.links ?? [];
    const categories = data?.categories ?? {};
    const width = root.clientWidth;
    const height = root.clientHeight;

    // Clear previous
    root.innerHTML = "";

    const svg = d3.select(root)
      .append("svg")
      .attr("width", "100%")
      .attr("height", "100%")
      .attr("viewBox", `0 0 ${width} ${height}`)
      .style("font-family", "var(--st-font, Inter), sans-serif");

    // Category colors
    const categoryColors = {
      "programming": "#60A5FA",
      "frameworks": "#A78BFA",
      "databases": "#34D399",
      "cloud": "#FBBF24",
      "tools": "#FB923C",
      "soft_skills": "#F87171",
      "other": "#94A3B8",
    };

    // Create simulation
    const simulation = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id(d => d.id).distance(80).strength(0.5))
      .force("charge", d3.forceManyBody().strength(-200))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide().radius(d => d.radius + 4))
      .force("x", d3.forceX(width / 2).strength(0.05))
      .force("y", d3.forceY(height / 2).strength(0.05));

    // Draw links
    const link = svg.append("g")
      .attr("stroke", "var(--st-border-color, #334155)")
      .attr("stroke-opacity", 0.4)
      .attr("stroke-width", d => Math.sqrt(d.value) * 1.5)
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke-linecap", "round");

    // Draw nodes
    const node = svg.append("g")
      .selectAll("g")
      .data(nodes)
      .join("g")
      .call(drag(simulation));

    node.append("circle")
      .attr("r", d => d.radius)
      .attr("fill", d => categoryColors[d.category] || categoryColors.other)
      .attr("stroke", "var(--st-background-color, #0F172A)")
      .attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("mouseover", function(event, d) {
        d3.select(this).attr("stroke", "var(--st-primary-color, #60A5FA)").attr("stroke-width", 3);
        showTooltip(event, d);
      })
      .on("mouseout", function(event, d) {
        d3.select(this).attr("stroke", "var(--st-background-color, #0F172A)").attr("stroke-width", 2);
        hideTooltip();
      })
      .on("click", function(event, d) {
        setTriggerValue("node_click", { skill: d.id, category: d.category, count: d.count });
      });

    node.append("text")
      .text(d => d.id.length > 12 ? d.id.substring(0, 10) + "…" : d.id)
      .attr("text-anchor", "middle")
      .attr("dy", d => d.radius + 14)
      .attr("font-size", "10")
      .attr("fill", "var(--st-text-color, #F1F5F9)")
      .attr("pointer-events", "none")
      .style("white-space", "nowrap");

    // Tooltip
    const tooltip = d3.select("body").append("div")
      .attr("class", "skill-tooltip")
      .style("position", "absolute")
      .style("padding", "8px 12px")
      .style("background", "var(--st-secondary-background-color, #1E293B)")
      .style("border", "1px solid var(--st-border-color, #334155)")
      .style("border-radius", "6px")
      .style("font-size", "12px")
      .style("color", "var(--st-text-color, #F1F5F9)")
      .style("pointer-events", "none")
      .style("opacity", 0)
      .style("transition", "opacity 0.15s")
      .style("z-index", 1000);

    function showTooltip(event, d) {
      tooltip.style("opacity", 1)
        .html(`<strong>${d.id}</strong><br/>Category: ${d.category}<br/>Count: ${d.count}`)
        .style("left", (event.pageX + 10) + "px")
        .style("top", (event.pageY - 28) + "px");
    }

    function hideTooltip() {
      tooltip.style("opacity", 0);
    }

    // Drag behavior
    function drag(sim) {
      return d3.drag()
        .on("start", (event, d) => {
          if (!event.active) sim.alphaTarget(0.3).restart();
          d.fx = d.x;
          d.fy = d.y;
        })
        .on("drag", (event, d) => {
          d.fx = event.x;
          d.fy = event.y;
        })
        .on("end", (event, d) => {
          if (!event.active) sim.alphaTarget(0);
          d.fx = null;
          d.fy = null;
        });
    }

    // Tick
    simulation.on("tick", () => {
      link
        .attr("x1", d => d.source.x)
        .attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x)
        .attr("y2", d => d.target.y);

      node.attr("transform", d => `translate(${d.x},${d.y})`);
    });

    // Handle updates
    return {
      update(newData) {
        if (!newData) return;
        // Re-run with new data (simplified - full update would be more complex)
        // For now, just trigger a re-render via Streamlit
      },
    };
  }
}
"""

_skill_network = st.components.v2.component(
    "skill_network",
    html=_SKILL_NETWORK_HTML,
    js=_SKILL_NETWORK_JS,
)


from typing import Callable, Optional

def skill_network(
    nodes: list[dict],
    links: list[dict],
    categories: Optional[dict] = None,
    key: Optional[str] = None,
    on_node_click: Optional[Callable] = None,
) -> None:
    """Render a force-directed skill network graph.

    Args:
        nodes: List of {"id": str, "category": str, "count": int}
        links: List of {"source": str, "target": str, "value": int}
        categories: Optional category metadata
        key: Component key
        on_node_click: Callback when node is clicked (receives skill name)
    """
    # Compute radius based on count
    max_count = max((n["count"] for n in nodes), default=1)
    for n in nodes:
        n["radius"] = 8 + (n["count"] / max_count) * 20

    result = _skill_network(
        data={"nodes": nodes, "links": links, "categories": categories or {}},
        key=key,
        default={"nodes": nodes, "links": links},
        on_node_click_change=on_node_click or (lambda: None),
    )

    if result and result.get("node_click"):
        click_data = result.node_click
        if on_node_click:
            on_node_click(click_data["skill"])