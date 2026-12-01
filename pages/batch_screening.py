"""Batch Resume Screening page — polished Stitch-inspired Streamlit workspace.

The batch processor, background execution, progress polling, ranking,
filtering, state management and candidate detail flow are preserved. This
version focuses on stable Streamlit-native layout and styling.
"""

from __future__ import annotations

import html
import threading
from pathlib import Path

import pandas as pd
import streamlit as st

from services import create_batch_processor, load_backend
from state import (
    get_batch_results,
    set_batch_results,
    get_batch_sort,
    set_batch_sort,
    get_batch_filters,
    set_batch_filters,
    SessionKeys,
)
from ui import toast_error, toast_info, toast_success

MODE_FILES = "Multiple Files"
MODE_ZIP = "ZIP Archive"

for _key, _default in {
    "batch_processor": None,
    "batch_processing": False,
    "batch_progress": None,
    "batch_processing_lock": False,
    "batch_search": "",
    "batch_view": "Table",
}.items():
    st.session_state.setdefault(_key, _default)

# -----------------------------------------------------------------------------
# Page-specific Stitch styling
# -----------------------------------------------------------------------------
st.html(
    """
<style>
:root {
    /* DESIGN.md color system */
    --ss-bg:#faf8ff;
    --ss-surface:#ffffff;
    --ss-surface-dim:#d2d9f4;
    --ss-surface-bright:#faf8ff;
    --ss-surface-container-lowest:#ffffff;
    --ss-surface-container-low:#f2f3ff;
    --ss-surface-container:#eaedff;
    --ss-surface-container-high:#e2e7ff;
    --ss-surface-container-highest:#dae2fd;
    --ss-on-surface:#131b2e;
    --ss-on-surface-variant:#3d4947;
    --ss-inverse-surface:#283044;
    --ss-inverse-on-surface:#eef0ff;
    --ss-outline:#6d7a77;
    --ss-outline-variant:#bcc9c6;
    --ss-surface-tint:#006a61;
    --ss-primary:#00685f;
    --ss-on-primary:#ffffff;
    --ss-primary-container:#008378;
    --ss-on-primary-container:#f4fffc;
    --ss-inverse-primary:#6bd8cb;
    --ss-secondary:#855300;
    --ss-on-secondary:#ffffff;
    --ss-secondary-container:#fea619;
    --ss-on-secondary-container:#684000;
    --ss-tertiary:#4648d4;
    --ss-on-tertiary:#ffffff;
    --ss-tertiary-container:#6063ee;
    --ss-on-tertiary-container:#fffbff;
    --ss-error:#ba1a1a;
    --ss-on-error:#ffffff;
    --ss-error-container:#ffdad6;
    --ss-on-error-container:#93000a;
    --ss-primary-fixed:#89f5e7;
    --ss-primary-fixed-dim:#6bd8cb;
    --ss-on-primary-fixed:#00201d;
    --ss-on-primary-fixed-variant:#005049;
    --ss-secondary-fixed:#ffddb8;
    --ss-secondary-fixed-dim:#ffb95f;
    --ss-on-secondary-fixed:#2a1700;
    --ss-on-secondary-fixed-variant:#653e00;
    --ss-tertiary-fixed:#e1e0ff;
    --ss-tertiary-fixed-dim:#c0c1ff;
    --ss-on-tertiary-fixed:#07006c;
    --ss-on-tertiary-fixed-variant:#2f2ebe;
    --ss-background:#faf8ff;
    --ss-on-background:#131b2e;
    --ss-surface-variant:#dae2fd;

    --st-background-color:#faf8ff;
    --st-secondary-background-color:#ffffff;
    --st-text-color:#131b2e;
    --st-border-color:#bcc9c6;
    --st-primary-color:#00685f;
    --st-primary-hover-color:#008378;
    --st-font:Inter,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
    --st-success-color:#10b981;
    --st-warning-color:#f59e0b;
    --st-red-color:#ef4444;
    --st-info-color:#0ea5e9;
}

/* ============================================================================
   STITCH BATCH CANVAS ARCHITECTURE
   - Browser/document is NOT the primary scrolling area
   - Viewport -> 64px header -> workspace/canvas (fills remaining viewport)
   - Workspace -> left config card (35%, max 448px) + right results card (flex:1)
   - Config body scrolls internally, footer stays visible
   - Results content scrolls internally
   ============================================================================ */

/* Workspace fills viewport below 64px header with 32px desktop margins */
div.st-key-batch_workspace {
    width:100%!important;
    height:calc(100vh - 96px)!important;
    max-height:calc(100vh - 96px)!important;
    min-height:calc(100vh - 96px)!important;
}

/* Horizontal block inside workspace - full height, stretch children */
div.st-key-batch_workspace > [data-testid="stHorizontalBlock"] {
    width:100%!important;
    flex:1 1 auto!important;
    min-height:0!important;
    align-items:stretch!important;
    gap:24px!important;
    display:flex!important;
}

/* Horizontal block wrapper (direct child of workspace) - full height, flex column */
div.st-key-batch_workspace > div:first-child {
    flex:1 1 auto!important;
    min-height:0!important;
    display:flex!important;
    flex-direction:column!important;
}

/* Streamlit column wrappers inside horizontal block - full height, flex column */
div.st-key-batch_workspace [data-testid="stColumn"] {
    flex:1 1 auto!important;
    min-height:0!important;
    align-self:stretch!important;
    display:flex!important;
    flex-direction:column!important;
}

/* Main cards - full workspace height, overflow hidden at shell */
div.st-key-batch_config_card,
div.st-key-batch_results_card {
    border:1px solid var(--ss-outline)!important;
    border-radius:12px!important;
    background:var(--ss-surface)!important;
    box-shadow:0 4px 20px -2px rgba(15,23,42,.05)!important;
    overflow:hidden!important;
    min-height:0!important;
    height:100%!important;
    display:flex!important;
    flex-direction:column!important;
}

/* Inner vertical block inside bordered wrapper - full height, flex column */
div.st-key-batch_config_card > [data-testid="stVerticalBlock"],
div.st-key-batch_results_card > [data-testid="stVerticalBlock"] {
    height:100%!important;
    min-height:0!important;
    display:flex!important;
    flex-direction:column!important;
}

/* LEFT CONFIG PANEL - 35%, max 448px */
div.st-key-batch_config_card {
    width:35%!important;
    max-width:448px!important;
    min-width:320px!important;
    flex:1 1 0%!important;
    min-height:0!important;
    height:100%!important;
}

/* Config header - fixed at top */
div.st-key-batch_config_header {
    padding:24px!important;
    border-bottom:1px solid rgba(188,201,198,.55)!important;
    background:linear-gradient(180deg,rgba(242,243,255,.78),rgba(255,255,255,.30))!important;
    flex:0 0 auto!important;
}
.batch-card-title {
    color:var(--ss-text);
    font:600 18px/28px Inter,system-ui,sans-serif;
}
.batch-card-subtitle {
    color:var(--ss-muted);
    font:400 14px/20px Inter,system-ui,sans-serif;
    margin-top:2px;
}
.batch-title-icon {
    display:inline-flex;
    width:28px;height:28px;
    align-items:center;justify-content:center;
    margin-right:8px;
    border-radius:8px;
    background:rgba(0,104,95,.10);
    color:var(--ss-primary);
    font:600 16px/1 Inter,sans-serif;
    vertical-align:-4px;
}
.batch-section-label {
    display:block;
    color:var(--ss-muted);
    font:700 12px/16px Inter,system-ui,sans-serif;
    letter-spacing:.05em;
    text-transform:uppercase;
}

/* Config body - SCROLLS INTERNALLY */
div.st-key-batch_config_body {
    padding:24px!important;
    flex:1 1 auto!important;
    overflow-y:auto!important;
    overflow-x:hidden!important;
    display:flex!important;
    flex-direction:column!important;
    gap:24px!important;
    min-height:0!important;
}

/* Segmented control - full width (matches reference) */
div.st-key-batch_mode_radio div[role="radiogroup"] {
    display:flex!important;
    width:100%!important;
    gap:4px!important;
    padding:4px!important;
    border:1px solid var(--ss-outline-variant)!important;
    border-radius:8px!important;
    background:var(--ss-surface-container-high)!important;
}
div.st-key-batch_mode_radio div[role="radiogroup"] label {
    flex:1 1 0!important;
    justify-content:center!important;
    min-height:40px!important;
    padding:8px 12px!important;
    border-radius:6px!important;
    color:var(--ss-on-surface-variant)!important;
    opacity:1!important;
    font:500 14px/20px var(--font-body)!important;
    transition:all .15s ease!important;
}
div.st-key-batch_mode_radio div[role="radiogroup"] label[data-checked="true"] {
    background:var(--ss-surface-container-lowest)!important;
    color:var(--ss-primary)!important;
    box-shadow:0 1px 3px rgba(15,23,42,.09)!important;
    font-weight:600!important;
}
div.st-key-batch_mode_radio div[role="radiogroup"] label p,
div.st-key-batch_mode_radio div[role="radiogroup"] label span {
    color:inherit!important;
    opacity:1!important;
}
div.st-key-batch_mode_radio div[role="radiogroup"] label[data-checked="true"] {
    background:#fff!important;
    box-shadow:0 1px 3px rgba(15,23,42,.09)!important;
    color:var(--ss-primary)!important;
    font-weight:600!important;
}

/* Upload dropzone - matches reference design */
div.st-key-batch_upload {
    margin-top:4px!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] {
    width:100%!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] section {
    min-height:180px!important;
    height:auto!important;
    border:2px dashed var(--ss-outline-variant)!important;
    border-radius:12px!important;
    background:var(--ss-surface-container-lowest)!important;
    display:flex!important;
    flex-direction:column!important;
    align-items:center!important;
    justify-content:center!important;
    padding:32px!important;
    transition:border-color .15s ease, background .15s ease!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] section:hover {
    border-color:var(--ss-primary)!important;
    background:var(--ss-surface-container-low)!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] section::before {
    content:"";
    width:48px;height:48px;
    margin:0 0 12px;
    border-radius:50%;
    display:flex;
    align-items:center;
    justify-content:center;
    background:var(--ss-primary-container)!important;
    color:var(--ss-on-primary-container)!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] section::before {
    content: "cloud_upload";
    font-family: var(--font-icon) !important;
    font-size: 24px;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}
div.st-key-batch_upload [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] {
    text-align:center!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] span {
    color:var(--ss-on-surface)!important;
    font:600 18px/28px var(--font-body)!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] small {
    color:var(--ss-on-surface-variant)!important;
    font:400 14px/20px var(--font-body)!important;
}
div.st-key-batch_upload [data-testid="stFileUploaderDropzoneInstructions"] p {
    color:var(--ss-on-surface)!important;
    font:600 18px/28px var(--font-body)!important;
    margin:0!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] button {
    margin-top:12px!important;
    border-radius:8px!important;
    background:var(--ss-surface-container-high)!important;
    color:var(--ss-on-surface)!important;
    border:1px solid var(--ss-outline-variant)!important;
    font:600 13px/18px var(--font-body)!important;
}
div.st-key-batch_upload [data-testid="stFileUploader"] section > div {
    max-width:100%!important;
}

/* File type pills - matches reference */
.batch-file-types {
    display:flex!important;
    gap:8px!important;
    margin-top:16px!important;
    flex-wrap:wrap!important;
    justify-content:center!important;
}
.batch-file-type {
    padding:4px 10px!important;
    border-radius:999px!important;
    background:var(--ss-surface-container-high)!important;
    color:var(--ss-on-surface-variant)!important;
    font:500 10px/16px var(--font-body)!important;
    border:1px solid transparent!important;
    text-transform:uppercase;
    font-weight:700!important;
}

/* JD field - fills available space, min 150px - matches reference */
div.st-key-batch_jd_section {
    flex:1 1 auto!important;
    display:flex!important;
    flex-direction:column!important;
    min-height:150px!important;
}
div.st-key-batch_jd_section > div:first-child {
    display:flex!important;
    justify-content:space-between!important;
    align-items:end!important;
    gap:8px!important;
    margin-bottom:8px!important;
}
div.st-key-batch_jd_section label {
    color:var(--ss-on-surface-variant)!important;
    font:700 12px/16px var(--font-body)!important;
    letter-spacing:0.05em!important;
    text-transform:uppercase!important;
}
div.st-key-batch_jd_section .batch-generate {
    color:var(--ss-primary)!important;
    font:500 13px/18px var(--font-body)!important;
    margin-top:0!important;
    display:flex!important;
    align-items:center!important;
    gap:4px!important;
    cursor:pointer!important;
}
div.st-key-batch_jd_section .batch-generate .material-symbols-outlined {
    font-size:14px!important;
}
div.st-key-batch_jd_section textarea,
div.st-key-batch_jd_section textarea:focus {
    flex:1 1 auto!important;
    min-height:150px!important;
    border:1px solid var(--ss-outline-variant)!important;
    border-radius:8px!important;
    background:var(--ss-surface-container-lowest)!important;
    color:var(--ss-on-surface)!important;
    box-shadow:none!important;
    padding:12px!important;
    font:400 14px/20px var(--font-body)!important;
    resize:vertical!important;
    outline:none!important;
    transition:border-color .15s ease, box-shadow .15s ease!important;
}
div.st-key-batch_jd_section textarea:focus {
    border-color:var(--ss-primary)!important;
    box-shadow:0 0 0 3px var(--ss-primary-fixed)!important;
}
div.st-key-batch_jd_section textarea::placeholder {
    color:var(--ss-outline-variant)!important;
    opacity:1!important;
}

/* Config footer - stays visible at bottom - matches reference */
div.st-key-batch_config_footer {
    margin-top:16px!important;
    padding-top:24px!important;
    border-top:1px solid rgba(188,201,198,.4)!important;
    flex:0 0 auto!important;
}
div.st-key-batch_config_footer .stButton > button {
    height:48px!important;
    min-height:48px!important;
    border-radius:8px!important;
    font:600 14px/20px var(--font-body)!important;
    background:var(--ss-primary)!important;
    color:var(--ss-on-primary)!important;
    border:1px solid var(--ss-primary)!important;
    width:100%!important;
    display:flex!important;
    align-items:center!important;
    justify-content:center!important;
    gap:8px!important;
    box-shadow:0 1px 2px rgba(15,23,42,0.05)!important;
}
div.st-key-batch_config_footer .stButton > button:hover {
    background:var(--ss-primary-container)!important;
    border-color:var(--ss-primary-container)!important;
}
div.st-key-batch_config_footer .stButton > button:disabled {
    opacity:0.5!important;
    cursor:not-allowed!important;
}
div.st-key-batch_config_footer .stButton > button .material-symbols-outlined {
    font-size:18px!important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

/* RIGHT RESULTS PANEL - flex:1 */
div.st-key-batch_results_card {
    flex:1 1 0%!important;
    min-width:0!important;
    min-height:0!important;
    height:100%!important;
}

/* Results header - fixed at top - matches reference */
div.st-key-batch_results_header {
    padding:16px 20px!important;
    border-bottom:1px solid var(--ss-outline-variant)!important;
    flex:0 0 auto!important;
    background:var(--ss-surface-container-lowest)!important;
}
.batch-results-title {
    color:var(--ss-on-surface)!important;
    font:600 18px/28px var(--font-body)!important;
    display:flex!important;
    align-items:center!important;
    gap:8px!important;
}
.batch-results-count {
    display:inline-flex!important;
    padding:4px 10px!important;
    border-radius:999px!important;
    background:var(--ss-surface-container-high)!important;
    color:var(--ss-on-surface-variant)!important;
    font:700 11px/16px var(--font-body)!important;
    border:1px solid var(--ss-outline-variant)!important;
    vertical-align:middle!important;
}

/* Results toolbar - compact horizontal - matches reference */
div.st-key-batch_results_toolbar {
    padding:12px 16px!important;
    border-bottom:1px solid var(--ss-outline-variant)!important;
    flex:0 0 auto!important;
    display:flex!important;
    align-items:center!important;
    justify-content:space-between!important;
    gap:12px!important;
    flex-wrap:wrap!important;
    background:var(--ss-surface-container-lowest)!important;
}
.batch-table-head {
    color:var(--ss-on-surface-variant)!important;
    font:700 11px/16px var(--font-body)!important;
    letter-spacing:0.05em!important;
    text-transform:uppercase!important;
}

/* Results content - SCROLLS INTERNALLY */
div.st-key-batch_results_content {
    flex:1 1 auto!important;
    overflow-y:auto!important;
    overflow-x:auto!important;
    min-height:0!important;
}

/* Result rows - matches reference */
.batch-row {
    padding:16px 20px!important;
    border-bottom:1px solid rgba(188,201,198,.3)!important;
}
.batch-row-last { border-bottom:none!important; }
.batch-rank {
    width:32px;height:32px;
    display:flex;align-items:center;justify-content:center;
    border-radius:50%;
    background:var(--ss-surface-container-high)!important;
    border:1px solid var(--ss-outline-variant)!important;
    color:var(--ss-on-surface)!important;
    font:700 14px/1 var(--font-body)!important;
}
.batch-rank.top {
    background:var(--ss-secondary-container)!important;
    border-color:var(--ss-secondary-container)!important;
    color:var(--ss-on-secondary-container)!important;
}
.batch-candidate-name { color:var(--ss-on-surface)!important;font:600 15px/20px var(--font-body); }
.batch-candidate-category { color:var(--ss-on-surface-variant)!important;font:400 13px/18px var(--font-body);margin-top:2px; }
.batch-file-name { color:var(--ss-on-surface-variant)!important;font:400 14px/20px var(--font-body);white-space:nowrap;overflow:hidden;text-overflow:ellipsis; }
.batch-fit { display:inline-flex;padding:5px 10px;border-radius:999px;font:700 11px/16px var(--font-body);white-space:nowrap; }
.batch-fit.strong { background:var(--ss-primary-container)!important;color:var(--ss-on-primary-container)!important;border:1px solid var(--ss-primary)!important; }
.batch-fit.potential { background:var(--ss-secondary-container)!important;color:var(--ss-on-secondary-container)!important;border:1px solid var(--ss-secondary)!important; }
.batch-fit.weak { background:var(--ss-error-container)!important;color:var(--ss-on-error-container)!important;border:1px solid var(--ss-error)!important; }
.batch-bar-track { width:100%;height:4px;border-radius:999px;background:var(--ss-surface-container-high)!important;overflow:hidden; }
.batch-bar-fill { height:100%;border-radius:999px;background:var(--ss-primary)!important; }
.batch-bar-fill.warning { background:var(--ss-secondary-container)!important; }
.batch-bar-fill.neutral { background:var(--ss-outline-variant)!important; }
.batch-bar-value { margin-top:4px;color:var(--ss-on-surface-variant)!important;font:500 11px/14px var(--font-body); }
.batch-score { color:var(--ss-primary)!important;font:700 24px/1 var(--font-headline);text-align:right; }
.batch-score.neutral { color:var(--ss-on-surface)!important; }

/* Native controls in the results toolbar - matches reference */
.batch-results-toolbar .stButton > button,
.batch-results-toolbar .stDownloadButton > button,
.batch-results-toolbar [data-baseweb="select"] > div {
    min-height:36px!important;
    border-radius:8px!important;
}
.batch-results-toolbar .stButton > button,
.batch-results-toolbar .stDownloadButton > button {
    background:var(--ss-surface-container-lowest)!important;
    border:1px solid var(--ss-outline-variant)!important;
    color:var(--ss-on-surface)!important;
    font:600 13px/18px var(--font-body)!important;
}
.batch-results-toolbar .stButton > button:hover,
.batch-results-toolbar .stDownloadButton > button:hover { border-color:var(--ss-primary)!important; }
.batch-results-toolbar [data-baseweb="select"] > div {
    background:var(--ss-surface-container-lowest)!important;
    border-color:var(--ss-outline-variant)!important;
    color:var(--ss-on-surface)!important;
}

/* View switcher - matches reference */
.batch-results-toolbar .stRadio > div[role="radiogroup"] {
    display:flex!important;
    background:var(--ss-surface-container-high)!important;
    border:1px solid var(--ss-outline-variant)!important;
    border-radius:8px!important;
    padding:4px!important;
    gap:4px!important;
}
.batch-results-toolbar .stRadio > div[role="radiogroup"] label {
    flex:1 1 0!important;
    justify-content:center!important;
    min-height:36px!important;
    padding:6px 10px!important;
    border-radius:6px!important;
    color:var(--ss-on-surface-variant)!important;
    font:500 13px/18px var(--font-body)!important;
}
.batch-results-toolbar .stRadio > div[role="radiogroup"] label[data-checked="true"] {
    background:var(--ss-surface-container-lowest)!important;
    color:var(--ss-primary)!important;
    box-shadow:0 1px 3px rgba(15,23,42,.09)!important;
    font-weight:600!important;
}

/* Sort select - matches reference */
.batch-results-toolbar .stSelectbox [data-baseweb="select"] > div {
    background:var(--ss-surface-container-lowest)!important;
    border:1px solid var(--ss-outline-variant)!important;
    color:var(--ss-on-surface)!important;
    border-radius:8px!important;
    min-height:36px!important;
}

/* Export button - matches reference */
.batch-results-toolbar .stDownloadButton > button {
    background:var(--ss-surface-container-lowest)!important;
    border:1px solid var(--ss-outline-variant)!important;
    color:var(--ss-on-surface)!important;
    font:600 13px/18px var(--font-body)!important;
    display:flex!important;
    align-items:center!important;
    gap:8px!important;
}
.batch-results-toolbar .stDownloadButton > button .material-symbols-outlined {
    font-size:18px!important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

/* Table min-width for horizontal scrolling */
div.st-key-batch_results_content table {
    min-width:700px!important;
}

/* Sticky table header - matches reference */
div.st-key-batch_results_content thead {
    position:sticky!important;
    top:0!important;
    z-index:10!important;
}
div.st-key-batch_results_content thead th {
    position:sticky!important;
    top:0!important;
    background:var(--ss-surface-container-lowest)!important;
    z-index:10!important;
    border-bottom:1px solid var(--ss-outline-variant)!important;
    padding:16px 20px!important;
    font:700 11px/16px var(--font-body)!important;
    letter-spacing:0.05em!important;
    text-transform:uppercase!important;
    color:var(--ss-on-surface-variant)!important;
}

/* Table body */
div.st-key-batch_results_content tbody {
    background:var(--ss-surface-container-lowest)!important;
}
div.st-key-batch_results_content tbody tr {
    border-bottom:1px solid rgba(188,201,198,.3)!important;
    transition:background .15s ease!important;
}
div.st-key-batch_results_content tbody tr:hover {
    background:rgba(15,23,42,0.02)!important;
}
div.st-key-batch_results_content tbody tr:last-child {
    border-bottom:none!important;
}

/* Empty result - vertically centered in results content area - matches reference */
.batch-empty {
    height:100%!important;
    min-height:300px!important;
    display:flex!important;
    flex-direction:column!important;
    align-items:center!important;
    justify-content:center!important;
    text-align:center!important;
    padding:32px 24px!important;
}
.batch-empty-icon {
    width:54px;height:54px;
    display:flex;align-items:center;justify-content:center;
    margin-bottom:14px;
    color:var(--ss-primary);
    font:400 38px/1 var(--font-icon)!important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}
.batch-empty-title { color:var(--ss-on-surface)!important;font:600 18px/28px var(--font-body); }
.batch-empty-copy { max-width:560px;margin-top:5px;color:var(--ss-on-surface-variant)!important;font:400 14px/20px var(--font-body); }

/* Table min-width for horizontal scrolling */
div.st-key-batch_results_content table {
    min-width:700px!important;
}

/* Sticky table header */
div.st-key-batch_results_content thead th {
    position:sticky!important;
    top:0!important;
    background:var(--ss-surface)!important;
    z-index:10!important;
}

/* Hide Streamlit helper gaps */
div.st-key-batch_config_card > [data-testid="stVerticalBlock"] > div:first-child { margin:0!important; }
div.st-key-batch_results_card > [data-testid="stVerticalBlock"] > div:first-child { margin:0!important; }

/* Mobile responsive */
@media (max-width: 900px) {
    div.st-key-batch_workspace {
        height:auto!important;
        max-height:none!important;
        min-height:0!important;
    }
    div.st-key-batch_workspace > [data-testid="stHorizontalBlock"] {
        height:auto!important;
        flex-direction:column!important;
    }
    div.st-key-batch_config_card {
        width:100%!important;
        max-width:none!important;
        min-width:0!important;
        height:auto!important;
        max-height:60vh!important;
    }
    div.st-key-batch_results_card {
        height:auto!important;
        max-height:60vh!important;
    }
    div.st-key-batch_config_card,
    div.st-key-batch_results_card {
        height:auto!important;
        max-height:none!important;
    }
    div.st-key-batch_config_body {
        max-height:calc(60vh - 120px)!important;
    }
    div.st-key-batch_results_content {
        max-height:calc(60vh - 120px)!important;
    }
}
</style>
"""
)


def _run_batch_background(mode: str, files: list, zip_file, jd: str, result_store: dict) -> None:
    processor = create_batch_processor(max_workers=4, max_files=50)
    result_store["processor"] = processor
    result_store["status"] = "running"
    try:
        if mode == MODE_ZIP and zip_file:
            batch_results = processor.process_zip(zip_file, jd)
        else:
            batch_results = processor.process_files(files, jd)
        result_store["results"] = _format_batch_results(batch_results, jd)
        result_store["jd"] = jd
        result_store["status"] = "done"
    except Exception as exc:
        result_store["error"] = str(exc)
        result_store["status"] = "error"



def _file_glyph(filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext == ".pdf":
        return "picture_as_pdf"
    if ext in {".docx", ".txt"}:
        return "description"
    return "insert_drive_file"


def _bar_html(value: float) -> str:
    value = max(0.0, min(100.0, float(value)))
    return (
        f'<div class="batch-bar-track"><div class="batch-bar-fill neutral" style="width:{value:.1f}%"></div></div>'
        f'<div class="batch-bar-value">{value:.0f}%</div>'
    )


def _render_config_header() -> None:
    with st.container(key="batch_config_header"):
        st.html(
            """
            <div class="batch-config-header">
                <div class="batch-card-title"><span class="batch-title-icon material-symbols-outlined" style="font-size:18px;font-variation-settings:'FILL' 0,'wght' 400,'GRAD' 0,'opsz' 24;">rule_settings</span>Batch Configuration</div>
                <div class="batch-card-subtitle">Configure parameters for bulk resume screening.</div>
            </div>
            """
        )


def _format_batch_results(raw_results: list, jd: str) -> list:
    sort_key = "jd_match_score" if jd.strip() else "confidence"
    raw_results.sort(key=lambda x: x.get(sort_key, 0) or 0, reverse=True)
    display = []
    for i, result in enumerate(raw_results, 1):
        skills_dict = result.get("skills", {})
        top_skills = ", ".join(
            skill for group in skills_dict.values() for skill in group
        )[:80] if skills_dict else ""
        display.append(
            {
                "Rank": i,
                "File": result.get("_filename") or result.get("filename", "—"),
                "Name": result.get("name") or "—",
                "Category": result.get("predicted_category") or "—",
                "Confidence": round(float(result.get("confidence") or 0), 1),
                "JD Match": round(float(result.get("jd_match_score") or 0), 1),
                "Top Skills": top_skills,
                "Error": result.get("error") or "",
                "_raw": result,
            }
        )
    return display


def _render_candidate_row(row: dict, last: bool, jd_mode: bool) -> None:
    rank = int(row.get("Rank", 0))
    name = row.get("Name", "—")
    category = row.get("Category", "—")
    filename = row.get("File", "—")
    conf = float(row.get("Confidence", 0) or 0)
    jd_match = float(row.get("JD Match", 0) or 0)
    row_class = "batch-row batch-row-last" if last else "batch-row"

    st.html(f'<div class="{row_class}">')
    c_rank, c_candidate, c_file, c_conf, c_match = st.columns(
        [0.08, 0.28, 0.34, 0.16, 0.14], gap="small", vertical_alignment="center"
    )
    with c_rank:
        st.markdown(f'<div class="batch-rank {"top" if rank == 1 else ""}">{rank}</div>', unsafe_allow_html=True)
    with c_candidate:
        st.markdown(
            f'<div class="batch-candidate-name">{html.escape(str(name))}</div>'
            f'<div class="batch-candidate-category">{html.escape(str(category))}</div>',
            unsafe_allow_html=True,
        )
    with c_file:
        st.markdown(
            f'<div class="batch-file-name"><span class="material-symbols-outlined" style="font-size:16px;color:var(--ss-on-surface-variant);font-variation-settings:\'FILL\' 0,\'wght\' 400,\'GRAD\' 0,\'opsz\' 24;">{_file_glyph(filename)}</span>{html.escape(str(filename))}</div>',
            unsafe_allow_html=True,
        )
    with c_conf:
        st.markdown(_bar_html(conf), unsafe_allow_html=True)
    with c_match:
        if jd_mode:
            st.markdown(f'<div class="batch-score neutral">{jd_match:.0f}<span style="font:600 13px/1 Inter,sans-serif;color:#6d7a77;">%</span></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="batch-score neutral">Not assessed</div>', unsafe_allow_html=True)

    with st.popover("Details", use_container_width=True):
        st.subheader(name, icon=":material/person:")
        st.caption(f"File: {filename}")
        m1, m2 = st.columns(2)
        with m1:
            st.metric("Category", category)
            st.metric("Classifier confidence", f"{conf:.1f}%")
        with m2:
            if jd_mode:
                st.metric("JD semantic similarity", f"{jd_match:.1f}%")
            st.metric("Status", "Parsed OK" if not row.get("Error") else "Error")
        if row.get("Error"):
            st.error(row["Error"])
        if row.get("Top Skills"):
            st.caption("Top Skills")
            st.write(row["Top Skills"])


def _render_filters(results: list[dict]) -> tuple[list[dict], str]:
    filters = get_batch_filters()
    search_term = st.session_state.get("batch_search", "")
    filtered = list(results)
    categories = sorted({r.get("Category", "Unknown") for r in results if r.get("Category")})

    with st.popover("Filters", use_container_width=True):
        new_search = st.text_input("Search", value=search_term, placeholder="Search candidates...", key="batch_filter_search")
        selected_categories = st.multiselect(
            "Category", options=categories, default=filters.get("Category", []), key="batch_filter_categories"
        )
        selected_status = st.multiselect(
            "Status", options=["Parsed OK", "Parse Error"], default=filters.get("Status", []), key="batch_filter_status"
        )
        if new_search != search_term:
            st.session_state["batch_search"] = new_search
            search_term = new_search
        set_batch_filters({**filters, "Category": selected_categories, "Status": selected_status})

    if selected_categories:
        filtered = [r for r in filtered if r.get("Category") in selected_categories]
    if selected_status:
        filtered = [r for r in filtered if ("Parsed OK" if not r.get("Error") else "Parse Error") in selected_status]
    needle = search_term.strip().lower()
    if needle:
        filtered = [
            r for r in filtered
            if needle in r.get("Name", "").lower()
            or needle in r.get("File", "").lower()
            or needle in r.get("Category", "").lower()
        ]
    return filtered, search_term


def render_config_panel() -> tuple[str, list, object, str]:
    _, _, _, backend_ok = load_backend()

    with st.container(border=True, key="batch_config_card"):
        _render_config_header()

        with st.container(key="batch_config_body"):
            st.markdown('<span class="batch-section-label">Input Format</span>', unsafe_allow_html=True)
            mode = st.radio(
                "Input Format", [MODE_FILES, MODE_ZIP], horizontal=True,
                label_visibility="collapsed", key="batch_mode_radio"
            )

            st.markdown('<div style="height:18px"></div><span class="batch-section-label">Upload Resumes</span>', unsafe_allow_html=True)

            with st.container(key="batch_upload"):
                if mode == MODE_FILES:
                    files = st.file_uploader(
                        "Upload resume files",
                        type=["pdf", "docx", "txt", "png", "jpg", "jpeg"],
                        accept_multiple_files=True,
                        label_visibility="collapsed",
                        key="batch_files_upload",
                        help="Select up to 50 resume files.",
                    )
                    zip_file = None
                else:
                    zip_file = st.file_uploader(
                        "Upload ZIP archive",
                        type=["zip"],
                        accept_multiple_files=False,
                        label_visibility="collapsed",
                        key="batch_zip_upload",
                        help="ZIP containing PDF, DOCX, TXT, PNG, JPG, or JPEG resumes.",
                    )
                    files = []

            if files:
                st.caption(f"{min(len(files), 50)} file(s) selected · Maximum 50")
            elif zip_file:
                st.caption(f"ZIP selected · {len(zip_file.getvalue()) / 1024 / 1024:.1f} MB")

            # File type pills
            st.html(
                """
                <div class="batch-file-types">
                    <span class="batch-file-type">PDF</span>
                    <span class="batch-file-type">DOCX</span>
                    <span class="batch-file-type">TXT</span>
                    <span class="batch-file-type">PNG</span>
                    <span class="batch-file-type">JPG</span>
                </div>
                """
            )

            st.markdown('<div style="height:14px"></div><span class="batch-section-label">Target Job Description (JD)</span>', unsafe_allow_html=True)
            with st.container(key="batch_jd_section"):
                # JD label with generate button
                label_col, action_col = st.columns([0.85, 0.15], vertical_alignment="end")
                with label_col:
                    st.markdown('<label class="batch-section-label">Target Job Description (JD)</label>', unsafe_allow_html=True)
                with action_col:
                    st.html(
                        """
                        <button class="batch-generate" title="Generate JD">
                            <span class="material-symbols-outlined" style="font-size:14px;">auto_awesome</span>
                            Generate
                        </button>
                        """
                    )
                jd = st.text_area(
                    "Target Job Description",
                    placeholder="Paste the job description here to benchmark candidates against...",
                    key="batch_jd_text",
                    label_visibility="collapsed",
                )

        with st.container(key="batch_config_footer"):
            can_run = bool(files) or zip_file is not None

            if st.session_state.batch_processing:
                left, right = st.columns(2, gap="small")
                with left:
                    if st.button("×  Cancel", width="stretch", type="secondary"):
                        if st.session_state.batch_processor:
                            st.session_state.batch_processor.cancel()
                        st.session_state.batch_processing = False
                        st.session_state.batch_processing_lock = False
                        st.session_state["_batch_result_store"] = None
                        toast_info("Batch processing cancelled")
                        st.rerun()
                with right:
                    st.button("◌  Processing...", width="stretch", disabled=True, type="primary")
            else:
                if st.button(
                    "Screen All Candidates",
                    width="stretch",
                    type="primary" if backend_ok else "secondary",
                    disabled=(not can_run) or (not backend_ok) or st.session_state.batch_processing_lock,
                    icon=":material/play_arrow:",
                ):
                    st.session_state["_batch_mode_cache"] = mode
                    st.session_state["_batch_files_cache"] = files
                    st.session_state["_batch_zip_cache"] = zip_file
                    st.session_state["_batch_jd_cache"] = jd
                    st.session_state.batch_processing_lock = True
                    st.rerun()

            if not backend_ok:
                st.caption("Model backend is unavailable. Start/load the backend before screening.")

    return mode, files, zip_file, jd


@st.fragment(run_every="1s")
def render_processing_progress() -> None:
    result_store = st.session_state.get("_batch_result_store")
    if not result_store:
        return
    status = result_store.get("status", "running")

    if status == "done" and st.session_state.batch_processing:
        results = result_store.get("results", [])
        jd_value = result_store.get("jd", "")
        set_batch_results(results, jd_value, bool(jd_value.strip()))
        st.session_state.batch_processing = False
        st.session_state.batch_processing_lock = False
        st.session_state["_batch_result_store"] = None
        st.session_state.batch_processor = None
        toast_success(f"Batch screening complete: {len(results)} resumes")
        st.rerun()
        return

    if status == "error" and st.session_state.batch_processing:
        error = result_store.get("error", "Unknown error")
        st.session_state.batch_processing = False
        st.session_state.batch_processing_lock = False
        st.session_state["_batch_result_store"] = None
        st.session_state.batch_processor = None
        toast_error(f"Batch screening failed: {error}")
        st.rerun()
        return

    if not st.session_state.batch_processing:
        return

    processor = result_store.get("processor")
    progress = processor._batch_progress if processor else None
    if not progress:
        st.info("Initialising batch processor…")
        return

    total = max(getattr(progress, "total", 0) or len(progress.files), 1)
    completed = getattr(progress, "completed", 0) or 0
    failed = getattr(progress, "failed", 0) or 0
    pct = int(((completed + failed) / total) * 100)

    st.html(
        f"""
        <div style="border:1px solid #bcc9c6;border-radius:12px;background:#fff;padding:14px 16px;margin:12px 0;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div style="font:700 24px/1 Space Grotesk,Inter,sans-serif;color:#131b2e;">{pct}%</div>
                    <div style="font:400 13px/18px Inter,sans-serif;color:#3d4947;">{completed} of {total} files · {failed} failed</div>
                </div>
                <div style="font:700 18px/1 Inter,sans-serif;color:#00685f;">{pct}%</div>
            </div>
        </div>
        """
    )
    st.progress(min(pct / 100, 1.0))


def main() -> None:
    if st.session_state.batch_processing_lock and not st.session_state.batch_processing:
        mode_c = st.session_state.get("_batch_mode_cache", MODE_FILES)
        files_c = st.session_state.get("_batch_files_cache", [])
        zip_c = st.session_state.get("_batch_zip_cache")
        jd_c = st.session_state.get("_batch_jd_cache", "")

        result_store = {"status": "starting", "processor": None, "results": None, "error": None}
        st.session_state["_batch_result_store"] = result_store
        st.session_state.batch_processing = True

        thread = threading.Thread(
            target=_run_batch_background,
            args=(mode_c, files_c, zip_c, jd_c, result_store),
            daemon=True,
        )
        thread.start()

    with st.container(key="batch_workspace"):
        left_col, right_col = st.columns([0.35, 0.65], gap="medium")
        with left_col:
            render_config_panel()
        with right_col:
            if st.session_state.batch_processing:
                render_processing_progress()
            results = get_batch_results()
            jd_mode = st.session_state.get(SessionKeys.BATCH_JD_MODE, False)
            sort_key = get_batch_sort()
            # Results structure ALWAYS exists, even with zero results.
            # Only the contents vary so the card keeps its full workspace height.
            with st.container(border=True, key="batch_results_card"):
                with st.container(key="batch_results_header"):
                    st.html(
                        f"""
                        <div class="batch-results-head">
                            <div class="batch-results-title">Batch Results<span class="batch-results-count">{len(results)} Scored</span></div>
                        </div>
                        """
                    )

                filtered = []
                if results:
                    st.caption(
                        "Ordered by JD semantic similarity. This is a text-similarity signal, not a candidate-fit score."
                        if jd_mode else
                        "Ordered by classifier confidence output. This is not a calibrated hiring or interview-success probability."
                    )
                    with st.container(key="batch_results_toolbar"):
                        t1, t2, t3, t4 = st.columns([0.30, 0.22, 0.24, 0.24], gap="small", vertical_alignment="center")
                        with t1:
                            view = st.radio(
                                "View", ["Table", "Grid"], horizontal=True,
                                index=0 if st.session_state.batch_view == "Table" else 1,
                                label_visibility="collapsed", key="batch_view_radio"
                            )
                            st.session_state.batch_view = view
                        with t2:
                            filtered, _ = _render_filters(results)
                        with t3:
                            options = ["Rank", "JD Match", "Confidence", "Name"]
                            selected_sort = st.selectbox(
                                "Sort", options=options,
                                index=options.index(sort_key) if sort_key in options else 0,
                                label_visibility="collapsed", key="batch_sort_select"
                            )
                            if selected_sort != sort_key:
                                set_batch_sort(selected_sort)
                                st.rerun()
                        with t4:
                            csv_bytes = pd.DataFrame(filtered).to_csv(index=False).encode("utf-8")
                            st.download_button(
                                "Export CSV",
                                csv_bytes,
                                f"batch_results_{pd.Timestamp.now():%Y%m%d_%H%M}.csv",
                                "text/csv",
                                width="stretch",
                                icon=":material/download:",
                            )

                        h_rank, h_candidate, h_file, h_conf, h_match = st.columns(
                            [0.08, 0.28, 0.34, 0.16, 0.14], gap="small", vertical_alignment="center"
                        )
                        for col, label in [
                            (h_rank, "Rank"), (h_candidate, "Candidate / Role"), (h_file, "File Name"),
                            (h_conf, "Classifier Confidence"), (h_match, "JD Similarity" if jd_mode else "JD Similarity — Not Assessed")
                        ]:
                            with col:
                                st.markdown(f'<div class="batch-table-head">{label}</div>', unsafe_allow_html=True)

                with st.container(key="batch_results_content"):
                    if not results:
                        st.html(
                            '<div class="batch-empty">'
                            '<div class="batch-empty-icon material-symbols-outlined" style="font-size:38px;font-variation-settings:\'FILL\' 0,\'wght\' 400,\'GRAD\' 0,\'opsz\' 24;">layers</div>'
                            '<div class="batch-empty-title">No Batch Results Yet</div>'
                            '<div class="batch-empty-copy">Upload resume files or a ZIP archive, optionally add a job description, then click <b>Screen All Candidates</b>.</div>'
                            '</div>'
                        )
                    elif not filtered:
                        st.html(
                            '<div class="batch-empty">'
                            '<div class="batch-empty-icon material-symbols-outlined" style="font-size:38px;font-variation-settings:\'FILL\' 0,\'wght\' 400,\'GRAD\' 0,\'opsz\' 24;">search_off</div>'
                            '<div class="batch-empty-title">No results match your filters</div>'
                            '<div class="batch-empty-copy">Adjust the search or filters to bring candidates back into view.</div>'
                            '</div>'
                        )
                    else:
                        ordered = list(filtered)
                        if sort_key == "JD Match":
                            ordered.sort(key=lambda x: x.get("JD Match", 0), reverse=True)
                        elif sort_key == "Confidence":
                            ordered.sort(key=lambda x: x.get("Confidence", 0), reverse=True)
                        elif sort_key == "Name":
                            ordered.sort(key=lambda x: x.get("Name", ""), reverse=False)
                        else:
                            ordered.sort(key=lambda x: x.get("Rank", 0))

                        for index, row in enumerate(ordered):
                            row = dict(row)
                            row["Rank"] = index + 1
                            _render_candidate_row(row, last=index == len(ordered) - 1, jd_mode=jd_mode)


main()
