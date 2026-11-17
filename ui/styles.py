"""
UI Stylesheet & Design System
Inspired by Extej UI/UX Design Agency & Abron Studio.
Features luxury architectural warm cream backgrounds (#f7f4ee),
crisp white elevated cards (#ffffff), glowing warm amber/caramel accents (#e67a1e),
and ultra-high contrast espresso/charcoal typography (#1c1712) for perfect visibility.
"""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

/* Root CSS Variables - Extej & Abron Studio Palette */
:root {
    --bg-primary: #f7f4ee;
    --bg-surface: #ffffff;
    --bg-card: #ffffff;
    --border-subtle: #eae3d7;
    --border-highlight: #e67a1e;
    --text-primary: #1c1712;
    --text-secondary: #4a3e33;
    --text-muted: #726556;
    --accent-amber: #e67a1e;
    --accent-gold: #c89524;
    --accent-emerald: #2e7d5b;
    --accent-rose: #c04848;
    --accent-plum: #7c4d99;
    --accent-sky: #2b7da8;
    --shadow-sm: 0 2px 6px 0 rgba(45, 36, 24, 0.04), 0 1px 3px 0 rgba(45, 36, 24, 0.02);
    --shadow-md: 0 8px 24px -4px rgba(45, 36, 24, 0.08), 0 3px 8px -2px rgba(45, 36, 24, 0.04);
    --shadow-lg: 0 14px 34px -6px rgba(45, 36, 24, 0.12), 0 4px 12px -2px rgba(45, 36, 24, 0.05);
}

/* Global Font & Canvas */
html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    color: #1c1712 !important;
}

.stApp {
    background-color: #f7f4ee !important;
    background-image:
        radial-gradient(at 0% 0%, rgba(230, 122, 30, 0.04) 0px, transparent 50%),
        radial-gradient(at 100% 0%, rgba(200, 149, 36, 0.04) 0px, transparent 50%),
        radial-gradient(at 50% 100%, rgba(46, 125, 91, 0.03) 0px, transparent 50%);
    background-attachment: fixed;
}

/* Header & Watermark Controls */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {
    background: transparent !important;
}

/* Sidebar collapse/expand chevron */
header button[data-testid="baseButton-headerNoPadding"],
div[data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    z-index: 999999 !important;
    background-color: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 12px !important;
    box-shadow: 0 3px 10px rgba(45,36,24,0.08) !important;
    color: #1c1712 !important;
}

div[data-testid="collapsedControl"] svg,
header button[data-testid="baseButton-headerNoPadding"] svg {
    fill: #1c1712 !important;
    color: #1c1712 !important;
}

/* Hero Banner Card - Abron Studio Dark Architectural Card */
.hero-glass-card {
    background: linear-gradient(135deg, #1f1b16 0%, #2b241d 45%, #382e24 100%);
    border: 1.5px solid rgba(230, 122, 30, 0.3);
    border-radius: 20px;
    padding: 26px 32px;
    margin-bottom: 24px;
    box-shadow: 0 14px 34px -4px rgba(31, 27, 22, 0.35);
    position: relative;
    overflow: hidden;
    color: #ffffff !important;
}

.hero-glass-card h1, .hero-glass-card h2, .hero-glass-card h3, .hero-glass-card p {
    color: #ffffff !important;
}

.hero-glass-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, transparent, #e67a1e, #f08c28, transparent);
}

/* Pulse Status Dot */
.pulse-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background-color: #2e7d5b;
    box-shadow: 0 0 0 0 rgba(46, 125, 91, 0.7);
    animation: pulse-ring 2s infinite cubic-bezier(0.4, 0, 0.6, 1);
    vertical-align: middle;
    margin-right: 6px;
}

@keyframes pulse-ring {
    0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(46, 125, 91, 0.7); }
    70% { transform: scale(1); box-shadow: 0 0 0 8px rgba(46, 125, 91, 0); }
    100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(46, 125, 91, 0); }
}

/* Extej Style KPI Metric Cards */
.metric-tile {
    background: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 18px;
    padding: 20px 24px;
    min-height: 128px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: var(--shadow-sm);
    border-left: 5px solid var(--accent-amber) !important;
    transition: transform 0.2s cubic-bezier(0.2, 0, 0, 1), box-shadow 0.2s cubic-bezier(0.2, 0, 0, 1);
    position: relative;
}

.metric-tile:hover {
    transform: translateY(-3px);
    box-shadow: var(--shadow-md);
    border-color: #d8cec0 !important;
}

.metric-tile.emerald { border-left-color: var(--accent-emerald) !important; }
.metric-tile.rose { border-left-color: var(--accent-rose) !important; }
.metric-tile.amber { border-left-color: var(--accent-amber) !important; }
.metric-tile.sky { border-left-color: var(--accent-sky) !important; }
.metric-tile.violet { border-left-color: var(--accent-plum) !important; }

.metric-label {
    font-size: 0.78rem;
    text-transform: uppercase;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: #726556 !important;
}

.metric-value {
    font-size: 2.15rem;
    font-weight: 850;
    color: #1c1712 !important;
    margin: 6px 0 8px 0;
    letter-spacing: -0.03em;
    line-height: 1.1;
}

.metric-sub {
    font-size: 0.82rem;
    color: #4a3e33 !important;
    font-weight: 650;
    background: #f7f3ec;
    border-radius: 20px;
    padding: 3px 10px;
    display: inline-block;
    width: fit-content;
}

/* Standard Pure White Elevated Cards (Extej Architecture) */
.cmd-card {
    background: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 18px;
    padding: 22px 26px;
    margin-bottom: 20px;
    box-shadow: var(--shadow-sm);
    color: #1c1712 !important;
}

.cmd-card h1, .cmd-card h2, .cmd-card h3, .cmd-card h4, .cmd-card h5 {
    color: #1c1712 !important;
    font-weight: 800 !important;
}

.cmd-card p, .cmd-card span, .cmd-card div {
    color: inherit;
}

/* Dashboard Module Cards - Abron Studio / Extej Style */
.module-card {
    background: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 18px;
    padding: 18px 20px 22px 20px;
    margin-bottom: 16px;
    box-shadow: var(--shadow-sm);
    transition: all 0.22s cubic-bezier(0.2, 0, 0, 1);
}

.module-card:hover {
    border-color: #e67a1e !important;
    box-shadow: 0 8px 26px rgba(230, 122, 30, 0.12) !important;
    transform: translateY(-3px);
}

.module-card-title {
    font-size: 1.12rem;
    font-weight: 850;
    color: #1c1712 !important;
    margin: 10px 0 6px 0;
}

.module-card-desc {
    font-size: 0.88rem;
    color: #4a3e33 !important;
    line-height: 1.5;
    margin-bottom: 14px;
    min-height: 44px;
}

/* Badges & Tags - Ultra-Clear Contrast */
.badge {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 8px;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

.badge-urgent { background: #fee2e2 !important; color: #8c1d1d !important; border: 1.5px solid #fca5a5 !important; }
.badge-high { background: #ffedd5 !important; color: #8c400d !important; border: 1.5px solid #fdba74 !important; }
.badge-medium { background: #fef3c7 !important; color: #7a5808 !important; border: 1.5px solid #fde047 !important; }
.badge-low { background: #e0f2fe !important; color: #0f5959 !important; border: 1.5px solid #7dd3fc !important; }
.badge-completed { background: #dcfce7 !important; color: #14532d !important; border: 1.5px solid #86efac !important; }

/* Alert Banners */
.cmd-alert {
    border-radius: 16px;
    padding: 16px 22px;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 0.94rem;
    box-shadow: var(--shadow-sm);
    border: 1.5px solid transparent;
}

.cmd-alert-danger { background: #fef2f2 !important; border-color: #fecaca !important; color: #8c1d1d !important; }
.cmd-alert-warning { background: #fffbeb !important; border-color: #fde68a !important; color: #78350f !important; }
.cmd-alert-info { background: #f0f9ff !important; border-color: #bae6fd !important; color: #0c4a6e !important; }
.cmd-alert-success { background: #f0fdf4 !important; border-color: #bbf7d0 !important; color: #14532d !important; }

/* Buttons - Crisp Extej Style with Amber Highlights */
.stButton > button {
    border-radius: 14px !important;
    font-weight: 750 !important;
    letter-spacing: 0.01em !important;
    border: 1.5px solid #d8cec0 !important;
    background-color: #ffffff !important;
    background-image: none !important;
    color: #1c1712 !important;
    box-shadow: 0 2px 6px rgba(45, 36, 24, 0.04) !important;
    transition: all 0.2s cubic-bezier(0.2, 0, 0, 1) !important;
    padding: 9px 18px !important;
}

.stButton > button p {
    color: #1c1712 !important;
    font-weight: 750 !important;
}

.stButton > button:hover {
    border-color: #e67a1e !important;
    background-color: #fff8f2 !important;
    color: #d97316 !important;
    box-shadow: 0 4px 14px rgba(230, 122, 30, 0.16) !important;
    transform: translateY(-1px) !important;
}

.stButton > button:hover p {
    color: #d97316 !important;
}

/* Primary Action Buttons (Glowing Amber - Extej Primary CTA) */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #e67a1e 0%, #d97316 100%) !important;
    border: 1.5px solid #c96510 !important;
    color: #ffffff !important;
    box-shadow: 0 4px 14px rgba(230, 122, 30, 0.32) !important;
}

.stButton > button[kind="primary"] p {
    color: #ffffff !important;
    font-weight: 800 !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #f08c28 0%, #e67a1e 100%) !important;
    border-color: #e67a1e !important;
    color: #ffffff !important;
    box-shadow: 0 6px 18px rgba(230, 122, 30, 0.45) !important;
    transform: translateY(-2px) !important;
}

/* Form Inputs */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
    background-color: #ffffff !important;
    border: 1.5px solid #d8cec0 !important;
    border-radius: 14px !important;
    color: #1c1712 !important;
    font-weight: 600 !important;
}

.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #e67a1e !important;
    box-shadow: 0 0 0 3px rgba(230, 122, 30, 0.18) !important;
}

/* ========================================================================= */
/* SIDE PANEL / SIDEBAR (Extej & YouTube / Instagram Hybrid)                 */
/* ========================================================================= */

section[data-testid="stSidebar"] {
    background-color: #f7f4ee !important;
    border-right: 1.5px solid #eae3d7 !important;
    box-shadow: 3px 0 18px rgba(45, 36, 24, 0.06) !important;
    min-width: 320px !important;
    max-width: 360px !important;
}

section[data-testid="stSidebar"] * {
    color: #1c1712;
}

/* Sidebar Brand Header Card */
.sidebar-header-card {
    background: linear-gradient(135deg, #ffffff 0%, #fbf8f3 100%);
    border: 1.5px solid #eae3d7;
    border-radius: 18px;
    padding: 16px 18px;
    display: flex;
    align-items: center;
    gap: 14px;
    box-shadow: var(--shadow-sm);
    margin-bottom: 8px;
}

.sidebar-section-title {
    font-size: 0.76rem;
    font-weight: 850;
    text-transform: uppercase;
    letter-spacing: 0.10em;
    color: #726556 !important;
    margin: 18px 0 12px 6px;
}

/* EXTEJ STYLE BIGGER & BOLDER SIDEBAR NAVIGATION BUTTONS */
div[data-testid="stSidebar"] .stButton > button {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    width: 100% !important;
    min-height: 54px !important;
    padding: 14px 20px !important;
    margin: 4px 0 !important;
    border-radius: 16px !important;
    font-size: 1.15rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.01em !important;
    text-align: left !important;
    border: 1.5px solid #eae3d7 !important;
    background-color: #ffffff !important;
    color: #1c1712 !important;
    box-shadow: 0 2px 6px rgba(45, 36, 24, 0.03) !important;
    transition: all 0.22s cubic-bezier(0.2, 0, 0, 1) !important;
    cursor: pointer !important;
}

div[data-testid="stSidebar"] .stButton > button p {
    font-size: 1.15rem !important;
    font-weight: 800 !important;
    color: #1c1712 !important;
    margin: 0 !important;
    line-height: 1.4 !important;
}

/* Inactive button hover: smooth Extej glide */
div[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #fff8f2 !important;
    border-color: #e67a1e !important;
    color: #d97316 !important;
    transform: translateX(6px) !important;
    box-shadow: 0 6px 18px rgba(230, 122, 30, 0.14) !important;
}

div[data-testid="stSidebar"] .stButton > button:hover p {
    color: #d97316 !important;
    font-weight: 850 !important;
}

/* ACTIVE NAVIGATION ITEM (Extej Vibrant Amber Glow with Crisp White Text) */
div[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #e67a1e 0%, #f08c28 100%) !important;
    border: 1.5px solid #c96510 !important;
    color: #ffffff !important;
    box-shadow: 0 6px 20px rgba(230, 122, 30, 0.38) !important;
    transform: translateX(3px) !important;
}

div[data-testid="stSidebar"] .stButton > button[kind="primary"] p {
    color: #ffffff !important;
    font-weight: 850 !important;
}

/* Utility buttons inside expanders have a neat, compact height */
div[data-testid="stSidebar"] div[data-testid="stExpander"] .stButton > button {
    min-height: 42px !important;
    font-size: 0.95rem !important;
    padding: 8px 14px !important;
    border-radius: 12px !important;
}

div[data-testid="stSidebar"] div[data-testid="stExpander"] .stButton > button p {
    font-size: 0.95rem !important;
    font-weight: 700 !important;
}

/* Sidebar Expanders (Settings / Demo drawers) */
div[data-testid="stSidebar"] .streamlit-expanderHeader {
    background-color: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 14px !important;
    color: #1c1712 !important;
    font-weight: 750 !important;
    font-size: 0.94rem !important;
    padding: 12px 16px !important;
    margin-bottom: 6px !important;
    box-shadow: var(--shadow-sm) !important;
}

div[data-testid="stSidebar"] .streamlit-expanderHeader:hover {
    background-color: #fff8f2 !important;
    border-color: #e67a1e !important;
}

div[data-testid="stSidebar"] .streamlit-expanderContent {
    background-color: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 0 0 14px 14px !important;
    padding: 16px !important;
}

div[data-testid="stSidebar"] .streamlit-expanderContent .stButton > button {
    min-height: 42px !important;
    font-size: 0.92rem !important;
    font-weight: 700 !important;
    justify-content: center !important;
    padding: 8px 14px !important;
    border-radius: 10px !important;
    transform: none !important;
}

/* Hide any residual Baseweb radio circle */
div[data-testid="stSidebar"] [data-baseweb="radio"] input[type="radio"],
div[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child,
div[data-testid="stSidebar"] [data-baseweb="radio"] svg,
div[data-testid="stSidebar"] .stRadio label > div:first-child {
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    height: 0 !important;
    opacity: 0 !important;
}

/* Top Nav Buttons (Quick Switches) */
div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #e67a1e 0%, #d97316 100%) !important;
    border-color: #c96510 !important;
    color: #ffffff !important;
    box-shadow: 0 3px 10px rgba(230, 122, 30, 0.28) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1.5px solid #eae3d7;
}

.stTabs [data-baseweb="tab"] {
    color: #726556 !important;
    font-weight: 750 !important;
    font-size: 0.95rem !important;
    padding: 10px 18px !important;
    border-radius: 12px 12px 0 0 !important;
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: #e67a1e !important;
    border-bottom: 3px solid #e67a1e !important;
}

/* Chat messages */
.stChatMessage {
    background-color: #ffffff !important;
    border: 1.5px solid #eae3d7 !important;
    border-radius: 16px !important;
    box-shadow: var(--shadow-sm);
}

/* Custom Scrollbars */
::-webkit-scrollbar {
    width: 7px;
    height: 7px;
}
::-webkit-scrollbar-track {
    background: #f7f4ee;
}
::-webkit-scrollbar-thumb {
    background: #d8cec0;
    border-radius: 6px;
}
::-webkit-scrollbar-thumb:hover {
    background: #b0a494;
}

/* Hide Streamlit error tracebacks — show a gentle fallback instead */
.stException, .stAlert [data-testid="stNotificationContentError"] {
    display: none !important;
}
</style>
"""
