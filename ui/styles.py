"""
UI Stylesheet & Design System
Trending, aesthetic Light Theme design system for the Personal Command Center.
Features high-contrast slate typography, pure white elevated cards,
custom vibrant badges, and crisp responsive buttons.
"""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Root CSS Variables - Light SaaS Palette */
:root {
    --bg-primary: #f8fafc;
    --bg-surface: #ffffff;
    --bg-card: #ffffff;
    --border-subtle: #e2e8f0;
    --border-highlight: #4f46e5;
    --text-primary: #0f172a;
    --text-secondary: #334155;
    --text-muted: #64748b;
    --accent-sky: #0284c7;
    --accent-indigo: #4f46e5;
    --accent-emerald: #059669;
    --accent-amber: #d97706;
    --accent-rose: #e11d48;
    --accent-violet: #7c3aed;
    --shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.06), 0 1px 2px 0 rgba(0, 0, 0, 0.04);
    --shadow-md: 0 4px 16px -2px rgba(15, 23, 42, 0.08), 0 2px 4px -2px rgba(15, 23, 42, 0.04);
}

/* Global Font & Canvas */
html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    color: #0f172a !important;
}

.stApp {
    background-color: #f8fafc !important;
    background-image: 
        radial-gradient(at 0% 0%, rgba(99, 102, 241, 0.06) 0px, transparent 50%),
        radial-gradient(at 100% 0%, rgba(2, 132, 199, 0.06) 0px, transparent 50%),
        radial-gradient(at 50% 100%, rgba(16, 185, 129, 0.04) 0px, transparent 50%);
    background-attachment: fixed;
}

/* Header & Watermark Controls */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {
    background: transparent !important;
}

/* Ensure Streamlit's native sidebar collapse / expand chevron is always visible & styled */
header button[data-testid="baseButton-headerNoPadding"],
div[data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    z-index: 999999 !important;
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 8px !important;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08) !important;
    color: #1e293b !important;
}

div[data-testid="collapsedControl"] svg,
header button[data-testid="baseButton-headerNoPadding"] svg {
    fill: #1e293b !important;
    color: #1e293b !important;
}

/* Hero Banner Card */
.hero-glass-card {
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 40%, #1e40af 80%, #0369a1 100%);
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 16px;
    padding: 24px 30px;
    margin-bottom: 24px;
    box-shadow: 0 12px 28px -6px rgba(30, 27, 75, 0.25);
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
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, transparent, rgba(56, 189, 248, 0.8), transparent);
}

/* Pulse Status Dot */
.pulse-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: #10b981;
    box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7);
    animation: pulse-ring 2s infinite cubic-bezier(0.4, 0, 0.6, 1);
    vertical-align: middle;
    margin-right: 6px;
}

@keyframes pulse-ring {
    0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
    70% { transform: scale(1); box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }
    100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}

/* Metric Tile */
.metric-tile {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 14px;
    padding: 18px 22px;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: var(--shadow-sm);
    border-left: 4px solid var(--accent-sky) !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.metric-tile:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
}

.metric-tile.emerald { border-left-color: var(--accent-emerald) !important; }
.metric-tile.rose { border-left-color: var(--accent-rose) !important; }
.metric-tile.amber { border-left-color: var(--accent-amber) !important; }
.metric-tile.violet { border-left-color: var(--accent-violet) !important; }

.metric-label {
    font-size: 0.76rem;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #475569 !important;
}

.metric-value {
    font-size: 1.85rem;
    font-weight: 800;
    color: #0f172a !important;
    margin: 4px 0;
    letter-spacing: -0.03em;
}

.metric-sub {
    font-size: 0.82rem;
    color: #64748b !important;
    font-weight: 500;
}

/* Standard White Cards */
.cmd-card {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 14px;
    padding: 20px 24px;
    margin-bottom: 18px;
    box-shadow: var(--shadow-sm);
    color: #0f172a !important;
}

.cmd-card h1, .cmd-card h2, .cmd-card h3, .cmd-card h4, .cmd-card h5 {
    color: #0f172a !important;
}

.cmd-card p, .cmd-card span, .cmd-card div {
    color: inherit;
}

/* Dashboard Module Cards */
.module-card {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 14px;
    padding: 14px 16px 18px 16px;
    margin-bottom: 14px;
    box-shadow: var(--shadow-sm);
    transition: all 0.2s ease;
}

.module-card:hover {
    border-color: #cbd5e1 !important;
    box-shadow: var(--shadow-md);
    transform: translateY(-2px);
}

.module-card-title {
    font-size: 1.05rem;
    font-weight: 800;
    color: #0f172a !important;
    margin: 8px 0 4px 0;
}

.module-card-desc {
    font-size: 0.86rem;
    color: #475569 !important;
    line-height: 1.45;
    margin-bottom: 12px;
    min-height: 42px;
}

/* Badges & Tags */
.badge {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

.badge-urgent { background: #fee2e2 !important; color: #b91c1c !important; border: 1px solid #fca5a5 !important; }
.badge-high { background: #ffedd5 !important; color: #c2410c !important; border: 1px solid #fdba74 !important; }
.badge-medium { background: #fef3c7 !important; color: #b45309 !important; border: 1px solid #fcd34d !important; }
.badge-low { background: #e0f2fe !important; color: #0369a1 !important; border: 1px solid #7dd3fc !important; }
.badge-completed { background: #d1fae5 !important; color: #047857 !important; border: 1px solid #6ee7b7 !important; }

/* Alert Banners */
.cmd-alert {
    border-radius: 12px;
    padding: 14px 20px;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 0.92rem;
    box-shadow: var(--shadow-sm);
    border: 1px solid transparent;
}

.cmd-alert-danger { background: #fef2f2 !important; border-color: #fecaca !important; color: #991b1b !important; }
.cmd-alert-warning { background: #fffbeb !important; border-color: #fde68a !important; color: #92400e !important; }
.cmd-alert-info { background: #f0f9ff !important; border-color: #bae6fd !important; color: #0369a1 !important; }
.cmd-alert-success { background: #ecfdf5 !important; border-color: #a7f3d0 !important; color: #065f46 !important; }

/* Crisp Buttons for Light Theme */
.stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    border: 1px solid #cbd5e1 !important;
    background-color: #ffffff !important;
    background-image: none !important;
    color: #0f172a !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05) !important;
    transition: all 0.2s ease !important;
}

.stButton > button p {
    color: #0f172a !important;
    font-weight: 600 !important;
}

.stButton > button:hover {
    border-color: #4f46e5 !important;
    background-color: #eef2ff !important;
    color: #4338ca !important;
    box-shadow: 0 3px 10px rgba(79, 70, 229, 0.15) !important;
}

.stButton > button:hover p {
    color: #4338ca !important;
}

/* Primary Form Submit Buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4f46e5 0%, #4338ca 100%) !important;
    border: 1px solid #4338ca !important;
    color: #ffffff !important;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25) !important;
}

.stButton > button[kind="primary"] p {
    color: #ffffff !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #4338ca 0%, #3730a3 100%) !important;
    border-color: #3730a3 !important;
    color: #ffffff !important;
}

/* Form Inputs */
.stTextInput > div > div > input, 
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
    color: #0f172a !important;
}

.stTextInput > div > div > input:focus, 
.stTextArea > div > div > textarea:focus {
    border-color: #4f46e5 !important;
    box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15) !important;
}

/* Side Panel / Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: #ffffff !important;
    border-right: 1px solid #e2e8f0 !important;
    box-shadow: 2px 0 12px rgba(15, 23, 42, 0.04) !important;
}

section[data-testid="stSidebar"] * {
    color: #0f172a;
}

.sidebar-header-card {
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 12px 14px;
    display: flex;
    align-items: center;
    gap: 12px;
}

.sidebar-section-title {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #64748b !important;
    margin: 16px 0 8px 4px;
}

/* Sidebar Radio Navigation Items */
div[data-testid="stSidebar"] .stRadio > div {
    gap: 4px;
}

div[data-testid="stSidebar"] .stRadio > div > label {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 8px 12px;
    margin-bottom: 3px;
    transition: all 0.15s ease-in-out;
    cursor: pointer;
    font-weight: 600;
    color: #334155 !important;
}

div[data-testid="stSidebar"] .stRadio > div > label:hover {
    background: #f1f5f9;
    border-color: #e2e8f0;
    color: #0f172a !important;
}

div[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"],
div[data-testid="stSidebar"] .stRadio > div > label:has(input:checked) {
    background: #eff6ff !important;
    border-color: #bfdbfe !important;
    color: #1d4ed8 !important;
    font-weight: 700 !important;
    box-shadow: 0 1px 3px rgba(37, 99, 235, 0.08);
}

div[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"] p,
div[data-testid="stSidebar"] .stRadio > div > label:has(input:checked) p {
    color: #1d4ed8 !important;
    font-weight: 700 !important;
}

/* Custom Scrollbars */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: #f1f5f9;
}
::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #94a3b8;
}
</style>
"""
