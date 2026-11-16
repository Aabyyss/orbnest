"""
UI Stylesheet & Design System
Trending, aesthetic Light Theme design system for the Personal Command Center.
Modern SaaS aesthetic: Slate-50 canvas, pure white elevated cards, soft shadows,
vibrant Indigo/Sky/Emerald/Amber accents, and crystal-clear contrast.
"""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Root CSS Variables - Trending Light Theme */
:root {
    --bg-primary: #f8fafc;
    --bg-surface: #ffffff;
    --bg-card: #ffffff;
    --border-subtle: #e2e8f0;
    --border-highlight: #6366f1;
    --text-primary: #0f172a;
    --text-secondary: #475569;
    --text-muted: #94a3b8;
    --accent-sky: #0284c7;
    --accent-indigo: #4f46e5;
    --accent-emerald: #059669;
    --accent-amber: #d97706;
    --accent-rose: #e11d48;
    --accent-violet: #7c3aed;
    --shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.06), 0 1px 2px 0 rgba(0, 0, 0, 0.04);
    --shadow-md: 0 4px 16px -2px rgba(15, 23, 42, 0.08), 0 2px 4px -2px rgba(15, 23, 42, 0.04);
    --shadow-lg: 0 10px 25px -3px rgba(15, 23, 42, 0.1), 0 4px 6px -4px rgba(15, 23, 42, 0.05);
}

/* Global Font & App Canvas */
html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: var(--text-primary);
}

.stApp {
    background-color: #f8fafc;
    background-image: 
        radial-gradient(at 0% 0%, rgba(99, 102, 241, 0.05) 0px, transparent 50%),
        radial-gradient(at 100% 0%, rgba(2, 132, 199, 0.05) 0px, transparent 50%),
        radial-gradient(at 50% 100%, rgba(16, 185, 129, 0.03) 0px, transparent 50%);
    background-attachment: fixed;
}

/* Clean Watermarks but keep native collapse header controls visible */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {
    background: transparent !important;
}
header button[data-testid="baseButton-headerNoPadding"],
div[data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    z-index: 999999 !important;
}

/* Hero Banner Card - Vibrant Modern Gradient */
.hero-glass-card {
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 40%, #1e40af 80%, #0369a1 100%);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 16px;
    padding: 24px 30px;
    margin-bottom: 24px;
    box-shadow: 0 12px 28px -6px rgba(30, 27, 75, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.2);
    position: relative;
    overflow: hidden;
    color: #ffffff;
}

.hero-glass-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, transparent, rgba(56, 189, 248, 0.8), transparent);
}

/* Live Pulse Dot */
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

/* Crisp Clean Metric Tile */
.metric-tile {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px 22px;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: var(--shadow-sm);
    border-left: 4px solid var(--accent-sky);
    transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}

.metric-tile:hover {
    transform: translateY(-2px);
    border-color: #cbd5e1;
    box-shadow: var(--shadow-md);
}

.metric-tile.emerald { border-left-color: var(--accent-emerald); }
.metric-tile.rose { border-left-color: var(--accent-rose); }
.metric-tile.amber { border-left-color: var(--accent-amber); }
.metric-tile.violet { border-left-color: var(--accent-violet); }

.metric-label {
    font-size: 0.76rem;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--text-secondary);
}

.metric-value {
    font-size: 1.9rem;
    font-weight: 800;
    color: var(--text-primary);
    margin: 4px 0;
    letter-spacing: -0.03em;
}

.metric-sub {
    font-size: 0.82rem;
    color: var(--text-secondary);
    font-weight: 500;
}

/* Feature Showcase Cards (Dashboard Overview) */
.feature-showcase-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 12px;
    transition: all 0.2s ease;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: var(--shadow-sm);
}

.feature-showcase-card:hover {
    border-color: #c7d2fe;
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
}

/* Standard White Container Card */
.cmd-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 22px 26px;
    margin-bottom: 20px;
    box-shadow: var(--shadow-sm);
}

/* Alert Notification Banners */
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

.cmd-alert-danger {
    background: #fef2f2;
    border-color: #fecaca;
    color: #991b1b;
}

.cmd-alert-warning {
    background: #fffbeb;
    border-color: #fde68a;
    color: #92400e;
}

.cmd-alert-info {
    background: #f0f9ff;
    border-color: #bae6fd;
    color: #0369a1;
}

.cmd-alert-success {
    background: #ecfdf5;
    border-color: #a7f3d0;
    color: #065f46;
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

.badge-urgent { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }
.badge-high { background: #ffedd5; color: #c2410c; border: 1px solid #fdba74; }
.badge-medium { background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; }
.badge-low { background: #e0f2fe; color: #0369a1; border: 1px solid #7dd3fc; }
.badge-completed { background: #d1fae5; color: #047857; border: 1px solid #6ee7b7; }

/* Task Row Card */
.task-row {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 8px;
    transition: all 0.15s ease;
    box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.03);
}

.task-row:hover {
    border-color: #cbd5e1;
    background: #f8fafc;
    box-shadow: var(--shadow-sm);
}

.task-overdue {
    border-left: 4px solid #e11d48 !important;
    background: #fff5f5;
}

/* Polished Streamlit Buttons */
.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    letter-spacing: 0.01em;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    color: #1e293b;
    box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
    transition: all 0.2s ease;
}

.stButton > button:hover {
    border-color: #6366f1;
    background: #f8fafc;
    color: #4338ca;
    box-shadow: 0 3px 10px rgba(99, 102, 241, 0.12);
}

/* Primary Form Submit Buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4f46e5 0%, #4338ca 100%);
    border: 1px solid #4338ca;
    color: #ffffff !important;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25);
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #4338ca 0%, #3730a3 100%);
    border-color: #3730a3;
    color: #ffffff !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
}

/* Polished Inputs */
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
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
}

/* Polished Tabs */
button[data-baseweb="tab"] {
    font-weight: 600;
    font-size: 0.95rem;
    padding: 8px 18px;
    border-radius: 8px 8px 0 0;
    color: #64748b;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #4f46e5 !important;
    border-bottom: 2px solid #4f46e5 !important;
}

/* ========================================================================= */
/* SIDE PANEL / SIDEBAR STYLING ENHANCEMENTS                                  */
/* ========================================================================= */
section[data-testid="stSidebar"] {
    background-color: #ffffff !important;
    border-right: 1px solid #e2e8f0 !important;
    box-shadow: 2px 0 12px rgba(15, 23, 42, 0.04) !important;
}

/* Sidebar header area */
.sidebar-header-card {
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 12px;
}

/* Sidebar section header */
.sidebar-section-title {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94a3b8;
    margin: 16px 0 8px 4px;
}

/* Sidebar Radio Nav Item custom appearance */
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
    color: #334155;
}

div[data-testid="stSidebar"] .stRadio > div > label:hover {
    background: #f1f5f9;
    border-color: #e2e8f0;
    color: #0f172a;
}

div[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"],
div[data-testid="stSidebar"] .stRadio > div > label:has(input:checked) {
    background: #eff6ff !important;
    border-color: #bfdbfe !important;
    color: #1d4ed8 !important;
    font-weight: 700 !important;
    box-shadow: 0 1px 3px rgba(37, 99, 235, 0.08);
}

/* Sidebar drawer cards */
.sidebar-card-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 12px;
    margin-top: 10px;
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
