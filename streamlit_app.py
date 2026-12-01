"""SmartScreen AI application shell.

Professional shell for the Streamlit multi-page application matching the reference design.
The application routing and page logic remain unchanged; this file only owns
the global shell and theme overrides.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="SmartScreen AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# Global design system + shell matching reference design
# Fonts: Space Grotesk (headlines/metrics), Inter (UI/body), Material Symbols Outlined (icons)
# -----------------------------------------------------------------------------
st.html(
    """
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet">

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
    --ss-background:#faf8ff.
    --ss-on-background:#131b2e.
    --ss-surface-variant:#dae2fd.
    --ss-primary-fixed:#89f5e7.
    --ss-primary-fixed-dim:#6bd8cb.
    --ss-on-primary-fixed:#00201d.
    --ss-on-primary-fixed-variant:#005049.
    --ss-secondary-fixed:#ffddb8.
    --ss-secondary-fixed-dim:#ffb95f.
    --ss-on-secondary-fixed:#2a1700;
    --ss-on-secondary-fixed-variant:#653e00;
    --ss-tertiary-fixed:#e1e0ff;
    --ss-tertiary-fixed-dim:#c0c1ff;
    --ss-on-tertiary-fixed:#07006c;
    --ss-on-tertiary-fixed-variant:#2f2ebe;

    /* Streamlit theme overrides */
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

    /* Typography */
    --font-headline: "Space Grotesk", sans-serif;
    --font-body: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --font-icon: "Material Symbols Outlined", sans-serif;
}

/* Global resets */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main,
section.main {
    background: var(--ss-bg) !important;
    font-family: var(--font-body) !important;
}

/* Hide Streamlit's own chrome. Routing is handled by st.navigation(). */
[data-testid="stSidebar"],
[data-testid="stHeader"],
[data-testid="stToolbar"],
#MainMenu,
footer { display: none !important; }

/* Scrollbar styling */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--ss-outline-variant); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--ss-outline); }

/* Main content area - 32px desktop margins, 72px rail, 64px header */
section.main [data-testid="stMainBlockContainer"],
section.main .block-container,
.main .block-container {
    width: 100% !important;
    height: calc(100vh - 96px) !important;
    min-height: calc(100vh - 96px) !important;
    padding-top: 32px !important;
    padding-right: 32px !important;
    padding-bottom: 32px !important;
    padding-left: 104px !important;
    box-sizing: border-box !important;
}

/* ===========================================================================
   Custom 72px navigation rail (matches reference)
   =========================================================================== */
.ss-rail {
    position: fixed;
    left: 0;
    top: 0;
    width: 72px;
    height: 100vh;
    background: var(--ss-surface);
    border-right: 1px solid var(--ss-outline-variant);
    z-index: 100000;
    display: flex;
    flex-direction: column;
    align-items: center;
}

.ss-rail-brand {
    width: 40px; height: 40px;
    margin: 18px auto 18px;
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    background: var(--ss-primary);
    color: var(--ss-on-primary);
    font: 700 20px/1 var(--font-headline);
}

.ss-rail-nav {
    display: flex;
    flex-direction: column;
    width: 100%;
    gap: 8px;
    padding: 0 8px;
    flex: 1;
    align-items: center;
}

.ss-rail-nav a,
.ss-rail-nav button {
    width: 100%;
    padding: 12px;
    display: flex; justify-content: center; align-items: center;
    color: var(--ss-on-surface-variant);
    background: transparent;
    border: none;
    border-radius: 8px;
    transition: all 0.2s ease;
    cursor: pointer;
    text-decoration: none;
}

.ss-rail-nav a:hover,
.ss-rail-nav button:hover {
    background: var(--ss-surface-variant);
    color: var(--ss-on-surface);
}

.ss-rail-nav .active {
    background: var(--ss-surface-container-high);
    color: var(--ss-primary);
    border-left: 2px solid var(--ss-primary);
}

.ss-rail-nav .material-symbols-outlined {
    font-size: 24px;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

.ss-rail-nav .active .material-symbols-outlined {
    font-variation-settings: 'FILL' 1, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

.ss-rail-footer {
    display: flex;
    flex-direction: column;
    width: 100%;
    gap: 8px;
    padding: 0 8px 16px;
    align-items: center;
}

.ss-rail-footer button {
    width: 100%;
    padding: 12px;
    display: flex; justify-content: center; align-items: center;
    color: var(--ss-on-surface-variant);
    background: transparent;
    border: none;
    border-radius: 8px;
    transition: all 0.2s ease;
    cursor: pointer;
}

.ss-rail-footer button:hover {
    background: var(--ss-surface-variant);
    color: var(--ss-on-surface);
}

/* ===========================================================================
   Native Streamlit navigation rail
   IMPORTANT: use st.button callbacks so navigation stays inside the
   st.navigation() app instead of opening /pages/*.py directly.
   =========================================================================== */
div.st-key-global_rail {
    position:fixed!important;
    left:0!important;
    top:0!important;
    width:72px!important;
    height:100vh!important;
    min-height:100vh!important;
    margin:0!important;
    padding:18px 8px 16px!important;
    box-sizing:border-box!important;
    background:var(--ss-surface)!important;
    border-right:1px solid var(--ss-outline-variant)!important;
    z-index:100000!important;
}

div.st-key-global_rail > [data-testid="stVerticalBlock"] {
    width:100%!important;
    height:100%!important;
    min-height:100%!important;
    margin:0!important;
    padding:0!important;
    display:flex!important;
    flex-direction:column!important;
}

div.st-key-global_rail .stButton {
    width:100%!important;
    margin:0!important;
    padding:0!important;
}

div.st-key-global_rail .stButton > button {
    width:100%!important;
    height:50px!important;
    min-height:50px!important;
    margin:0!important;
    padding:12px!important;
    border:none!important;
    border-left:2px solid transparent!important;
    border-radius:8px!important;
    background:transparent!important;
    color:var(--ss-on-surface-variant)!important;
    box-shadow:none!important;
    display:flex!important;
    align-items:center!important;
    justify-content:center!important;
}

div.st-key-global_rail .stButton > button:hover {
    background:var(--ss-surface-variant)!important;
    color:var(--ss-on-surface)!important;
}

div.st-key-global_rail .stButton > button span {
    color:inherit!important;
}

/* Active page buttons */
div.st-key-rail_dashboard:has(.ss-rail-active-marker) .stButton > button,
div.st-key-rail_single:has(.ss-rail-active-marker) .stButton > button,
div.st-key-rail_batch:has(.ss-rail-active-marker) .stButton > button,
div.st-key-rail_settings:has(.ss-rail-active-marker) .stButton > button,
div.st-key-rail_help:has(.ss-rail-active-marker) .stButton > button {
    background:var(--ss-surface-container-high)!important;
    color:var(--ss-primary)!important;
    border-left-color:var(--ss-primary)!important;
}

div.st-key-rail_logout {
    margin-top:auto!important;
}

div.st-key-rail_logout .stButton > button {
    color:var(--ss-on-surface-variant)!important;
}

/* ===========================================================================
   Glass header (matches reference)
   =========================================================================== */
div.st-key-global_header {
    position: fixed !important;
    left: 72px !important; right: 0 !important; top: 0 !important;
    height: 64px !important;
    z-index: 99990 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    padding: 0 32px !important;
    margin: 0 !important;
    background: rgba(255, 255, 255, 0.7) !important;
    border-bottom: 1px solid rgba(188, 201, 198, 0.3) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
}

div.st-key-global_header > div { max-width: none !important; }

.ss-header-brand {
    display: flex;
    align-items: center;
    gap: 12px;
}

.ss-header-title {
    color: var(--ss-primary);
    font: 600 32px/1.2 var(--font-headline);
    letter-spacing: -0.02em;
}

.ss-header-actions { display: flex; align-items: center; gap: 8px; }

.ss-header-icon {
    width: 40px; height: 40px;
    border-radius: 999px;
    display: flex; align-items: center; justify-content: center;
    color: var(--ss-on-surface-variant);
    background: transparent;
    border: none;
    cursor: pointer;
    transition: all 0.2s ease;
}

.ss-header-icon:hover {
    background: var(--ss-surface-variant);
    color: var(--ss-on-surface);
}

.ss-header-icon .material-symbols-outlined {
    font-size: 20px;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

.ss-header-primary {
    background: var(--ss-primary) !important;
    color: var(--ss-on-primary) !important;
    font: 600 14px/20px var(--font-body) !important;
    padding: 10px 16px !important;
    border-radius: 8px !important;
    border: none !important;
    cursor: pointer;
    display: flex !important;
    align-items: center !important;
    gap: 8px !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05) !important;
    transition: background 0.2s ease !important;
}

.ss-header-primary:hover {
    background: var(--ss-primary-container) !important;
}

.ss-header-primary .material-symbols-outlined {
    font-size: 18px;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

.ss-avatar {
    width: 32px; height: 32px;
    border-radius: 50%;
    border: 1px solid var(--ss-outline-variant);
    display: flex; align-items: center; justify-content: center;
    background: var(--ss-surface-container-high);
    color: var(--ss-primary);
    font: 700 12px/1 var(--font-body);
    overflow: hidden;
}

.ss-avatar img { width: 100%; height: 100%; object-fit: cover; }

/* Native widgets in the app inherit the design system palette. */
button, input, textarea, select { font-family: var(--font-body) !important; }
[data-baseweb="input"]>div,
[data-baseweb="select"]>div,
.stTextInput input,
.stTextArea textarea {
    background: var(--ss-surface) !important;
    color: var(--ss-on-surface) !important;
    border-color: var(--ss-outline-variant) !important;
}

.material-symbols-outlined {
    font-family: var(--font-icon) !important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

/* Typography classes */
.font-headline { font-family: var(--font-headline) !important; }
.font-body { font-family: var(--font-body) !important; }
.font-icon { font-family: var(--font-icon) !important; }

.text-headline-lg { font: 600 32px/1.2 var(--font-headline); letter-spacing: -0.02em; }
.text-headline-md { font: 600 24px/1.2 var(--font-headline); }
.text-title-md { font: 600 18px/28px var(--font-body); }
.text-body-md { font: 400 16px/24px var(--font-body); }
.text-body-sm { font: 400 14px/20px var(--font-body); }
.text-label-caps { font: 700 12px/16px var(--font-body); letter-spacing: 0.05em; text-transform: uppercase; }
.text-metric-xl { font: 700 40px/1 var(--font-headline); letter-spacing: -0.01em; }

@media (max-width: 767px) {
    div.st-key-global_rail { display: none !important; }
    div.st-key-global_header { left: 0 !important; padding: 0 16px !important; }
    section.main [data-testid="stMainBlockContainer"],
    section.main .block-container,
    .main .block-container {
        padding-left: 16px !important;
        padding-right: 16px !important;
        padding-top: 80px !important;
    }
}
</style>
"""
)

# -----------------------------------------------------------------------------
# Navigation
# -----------------------------------------------------------------------------
single_page = st.Page("pages/single_resume.py", title="Single Resume", icon=":material/description:", default=True)
batch_page = st.Page("pages/batch_screening.py", title="Batch Screening", icon=":material/layers:")
dashboard_page = st.Page("pages/dashboard.py", title="Dashboard", icon=":material/dashboard:")
settings_page = st.Page("pages/settings.py", title="Settings", icon=":material/settings:")
help_page = st.Page("pages/help.py", title="Help & Support", icon=":material/help:")

pg = st.navigation(
    [single_page, batch_page, dashboard_page, settings_page, help_page],
    position="hidden",
)

if "_nav_active" not in st.session_state:
    st.session_state["_nav_active"] = "single"


def _switch_page(nav_key: str, page_path: str) -> None:
    st.session_state["_nav_active"] = nav_key
    st.switch_page(page_path)

active = st.session_state.get("_nav_active", "single")

# Navigation rail — use native Streamlit buttons so navigation remains
# inside st.navigation() instead of navigating the browser to /pages/*.py.
nav_items = [
    ("dashboard", "dashboard", "Dashboard", "pages/dashboard.py"),
    ("single", "description", "Single Resume", "pages/single_resume.py"),
    ("batch", "layers", "Batch Screening", "pages/batch_screening.py"),
    ("settings", "settings", "Settings", "pages/settings.py"),
    ("help", "help", "Help", "pages/help.py"),
]

with st.container(key="global_rail"):
    st.html('<div class="ss-rail-brand">S</div>')
    for nav_key, icon, label, page_path in nav_items:
        with st.container(key=f"rail_{nav_key}"):
            if nav_key == active:
                st.html('<span class="ss-rail-active-marker" aria-hidden="true"></span>')
            st.button(
                "",
                key=f"rail_button_{nav_key}",
                icon=f":material/{icon}:",
                help=label,
                type="tertiary",
                width="stretch",
                on_click=_switch_page,
                args=(nav_key, page_path),
            )
    with st.container(key="rail_logout"):
        st.button(
            "",
            key="rail_button_logout",
            icon=":material/logout:",
            help="Logout",
            type="tertiary",
            width="stretch",
        )

# Header
with st.container(key="global_header"):
    left, right = st.columns([1, 0.34], vertical_alignment="center")
    with left:
        st.html('<div class="ss-header-brand"><h1 class="ss-header-title">SmartScreen AI</h1></div>')
    with right:
        c1, c2, c3, c4 = st.columns([0.55, 0.55, 2.20, 0.55], vertical_alignment="center", gap="small")
        with c1:
            st.button("☾", key="global_theme", help="Theme", type="tertiary", width="stretch")
        with c2:
            st.button("♧", key="global_notifications", help="Notifications", type="tertiary", width="stretch")
        with c3:
            st.button(
                "＋ Add Candidate",
                key="global_add_candidate",
                type="primary",
                width="stretch",
                on_click=_switch_page,
                args=("single", "pages/single_resume.py"),
            )
        with c4:
            st.html('<div class="ss-avatar" title="User profile">SS</div>')

pg.run()
