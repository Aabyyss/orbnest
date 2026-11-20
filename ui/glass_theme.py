"""
Glass Layout Layer
A soft, floating-card aesthetic inspired by the reference design: gradient
canvas, frosted panels with large radii, pill navigation and pill buttons that
match the Study Partner controls.

Loaded after CUSTOM_CSS so it can override the original flat styling without
editing it.
"""

GLASS_CSS = """
<style>
/* ---------------------------------------------------------------- */
/* 1. Canvas: soft lavender -> peach -> cream gradient               */
/* ---------------------------------------------------------------- */
.stApp {
    background-color: #f8f3f7 !important;
    background-image:
        radial-gradient(at 8% 2%, rgba(163, 130, 255, 0.20) 0px, transparent 45%),
        radial-gradient(at 96% 4%, rgba(255, 168, 205, 0.22) 0px, transparent 42%),
        radial-gradient(at 82% 92%, rgba(255, 199, 138, 0.22) 0px, transparent 48%),
        radial-gradient(at 4% 88%, rgba(120, 190, 255, 0.16) 0px, transparent 46%),
        linear-gradient(165deg, #f7f1fb 0%, #fdf3f0 46%, #fdf8f0 100%) !important;
    background-attachment: fixed !important;
}

.block-container {
    padding-top: 1.6rem !important;
    padding-bottom: 3rem !important;
    max-width: 1560px !important;
}

/* ---------------------------------------------------------------- */
/* 2. Frosted panels                                                 */
/* ---------------------------------------------------------------- */
.cmd-card,
.metric-tile,
.module-card,
.sidebar-header-card {
    background: rgba(255, 255, 255, 0.62) !important;
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    backdrop-filter: blur(18px) saturate(140%);
    border: 1px solid rgba(255, 255, 255, 0.85) !important;
    border-radius: 28px !important;
    box-shadow: 0 22px 44px -26px rgba(70, 45, 90, 0.38), 0 2px 10px -4px rgba(45, 36, 24, 0.06) !important;
}

.metric-tile {
    border-left: none !important;
    position: relative;
    overflow: hidden;
    padding: 22px 24px !important;
    min-height: 172px !important;
}

.metric-tile::before {
    content: "";
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 5px;
    background: linear-gradient(180deg, #a482ff, #ef9dc6);
    border-radius: 28px 0 0 28px;
}

.metric-tile.emerald::before { background: linear-gradient(180deg, #2e7d5b, #57b98d); }
.metric-tile.rose::before    { background: linear-gradient(180deg, #c96548, #f0927a); }
.metric-tile.sky::before     { background: linear-gradient(180deg, #2f6f9f, #6fb2dd); }
.metric-tile.violet::before  { background: linear-gradient(180deg, #6d5bb5, #a693e8); }

.metric-tile:hover {
    transform: translateY(-4px) !important;
    box-shadow: 0 30px 54px -28px rgba(70, 45, 90, 0.45) !important;
}

/* Long values stay on one line so a card never grows taller than its row */
.metric-value.tight {
    font-size: 1.5rem !important;
    line-height: 1.25 !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}

/* Hero / page headers: light glass like the reference greeting card,
   tinted with the same lavender + peach wash as the canvas. */
.hero-glass-card {
    border-radius: 32px !important;
    background:
        radial-gradient(120% 150% at 0% 0%, rgba(255, 208, 168, 0.55) 0%, transparent 58%),
        radial-gradient(120% 150% at 100% 0%, rgba(198, 178, 255, 0.5) 0%, transparent 58%),
        linear-gradient(135deg, rgba(255, 255, 255, 0.88), rgba(255, 255, 255, 0.58)) !important;
    border: 1px solid rgba(255, 255, 255, 0.92) !important;
    box-shadow: 0 26px 54px -32px rgba(92, 60, 130, 0.45) !important;
    color: #241d18 !important;
}

.hero-glass-card h1,
.hero-glass-card h2,
.hero-glass-card h3,
.hero-glass-card p {
    color: #241d18 !important;
}

.hero-glass-card::before {
    background: linear-gradient(90deg, transparent, #a482ff, #ef9dc6, transparent) !important;
    height: 3px !important;
}

/* ---------------------------------------------------------------- */
/* 3. Buttons: pill shape, larger, bolder, tactile feel             */
/* ---------------------------------------------------------------- */
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {
    border-radius: 999px !important;
    min-height: 50px !important;
    padding: 12px 26px !important;
    font-weight: 800 !important;
    font-size: 0.98rem !important;
    letter-spacing: 0.01em !important;
    border: 1.5px solid rgba(164, 130, 255, 0.22) !important;
    background: rgba(255, 255, 255, 0.85) !important;
    background-image: none !important;
    color: #2b241d !important;
    box-shadow: 0 8px 20px -10px rgba(70, 45, 90, 0.35) !important;
    transition: transform 0.18s cubic-bezier(0.2, 0, 0, 1), box-shadow 0.18s ease,
                background 0.18s ease, border-color 0.18s ease !important;
}

.stButton > button p,
.stFormSubmitButton > button p,
.stDownloadButton > button p {
    color: inherit !important;
    font-weight: 800 !important;
    font-size: 0.98rem !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
.stDownloadButton > button:hover {
    background: #f8f4ff !important;
    border-color: rgba(164, 130, 255, 0.65) !important;
    color: #5b3e9e !important;
    transform: translateY(-2px) scale(1.01) !important;
    box-shadow: 0 16px 30px -12px rgba(150, 110, 210, 0.6) !important;
}

/* Primary pill: the pastel violet -> pink gradient from the reference.
   Streamlit uses kind="primaryFormSubmit" inside st.form, so both are covered. */
.stButton > button[kind="primary"],
.stButton > button[kind="primaryFormSubmit"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
    min-height: 52px !important;
    padding: 12px 30px !important;
    font-size: 1.05rem !important;
    font-weight: 850 !important;
    background: linear-gradient(135deg, #c9b8ff 0%, #a98bea 50%, #ef9ec8 100%) !important;
    border: 1.5px solid rgba(150, 110, 200, 0.45) !important;
    color: #2d1d52 !important;
    box-shadow: 0 18px 34px -16px rgba(150, 110, 210, 0.8) !important;
}

.stButton > button[kind="primary"] p,
.stButton > button[kind="primaryFormSubmit"] p,
.stFormSubmitButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primaryFormSubmit"] p {
    color: #2d1d52 !important;
    font-size: 1.05rem !important;
    font-weight: 850 !important;
}

.stButton > button[kind="primary"]:hover,
.stButton > button[kind="primaryFormSubmit"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
    background: linear-gradient(135deg, #d6c8ff 0%, #b79bf2 50%, #f4aed2 100%) !important;
    border-color: rgba(150, 110, 200, 0.7) !important;
    color: #2d1d52 !important;
    transform: translateY(-2px) scale(1.02) !important;
    box-shadow: 0 22px 38px -14px rgba(150, 110, 210, 0.9) !important;
}

/* Top quick-nav row behaves like nav chips */
.st-key-top_nav_row .stButton > button {
    border-radius: 999px !important;
    min-height: 38px !important;
    font-size: 0.74rem !important;
    padding: 7px 8px !important;
    background: rgba(255, 255, 255, 0.6) !important;
}

.st-key-top_nav_row .stButton > button p {
    white-space: nowrap !important;
    font-size: 0.74rem !important;
}

.st-key-top_nav_row {
    margin-bottom: 4px;
}

/* ---------------------------------------------------------------- */
/* 4. Sidebar: floating frosted rail                                 */
/* ---------------------------------------------------------------- */
section[data-testid="stSidebar"] {
    background: rgba(255, 255, 255, 0.52) !important;
    -webkit-backdrop-filter: blur(22px) saturate(150%);
    backdrop-filter: blur(22px) saturate(150%);
    border-right: 1px solid rgba(255, 255, 255, 0.7) !important;
    box-shadow: 18px 0 46px -34px rgba(70, 45, 90, 0.45) !important;
    min-width: 300px !important;
    max-width: 330px !important;
}

section[data-testid="stSidebar"] .stButton > button {
    border-radius: 18px !important;
    min-height: 50px !important;
    justify-content: flex-start !important;
    background: rgba(255, 255, 255, 0.55) !important;
    border: 1px solid rgba(255, 255, 255, 0.75) !important;
    box-shadow: none !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #c9b8ff 0%, #a98bea 58%, #ef9ec8 100%) !important;
    border: 1px solid rgba(150, 110, 200, 0.45) !important;
    box-shadow: 0 16px 28px -16px rgba(150, 110, 210, 0.75) !important;
}

.account-chip {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 9px 12px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.9);
    font-size: 0.8rem;
    font-weight: 800;
    color: #2b241d;
    box-shadow: 0 6px 16px -14px rgba(70, 45, 90, 0.6);
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
}

/* ---------------------------------------------------------------- */
/* 5. Inputs, TextAreas & Chat: Spacious, Roomy & High Readability   */
/* ---------------------------------------------------------------- */
/* Base input container */
div[data-baseweb="input"],
div[data-baseweb="base-input"] {
    min-height: 52px !important;
    border-radius: 18px !important;
    background: rgba(255, 255, 255, 0.90) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.28) !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 14px -6px rgba(70, 45, 90, 0.08) !important;
}

div[data-baseweb="input"]:focus-within,
div[data-baseweb="base-input"]:focus-within {
    border-color: #a482ff !important;
    box-shadow: 0 0 0 3px rgba(164, 130, 255, 0.22), 0 8px 20px -8px rgba(120, 80, 190, 0.2) !important;
    background: #ffffff !important;
}

/* Single-line text, number and date inputs */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input {
    min-height: 52px !important;
    padding: 12px 20px !important;
    font-size: 1.05rem !important;
    font-weight: 550 !important;
    color: #241d18 !important;
    border-radius: 18px !important;
    border: none !important;
}

/* Selectbox dropdowns */
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    min-height: 52px !important;
    border-radius: 18px !important;
    background: rgba(255, 255, 255, 0.90) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.28) !important;
    padding: 6px 18px !important;
    font-size: 1.02rem !important;
    font-weight: 600 !important;
    color: #241d18 !important;
    box-shadow: 0 4px 14px -6px rgba(70, 45, 90, 0.08) !important;
}

div[data-testid="stSelectbox"] div[data-baseweb="select"]:focus-within > div {
    border-color: #a482ff !important;
    box-shadow: 0 0 0 3px rgba(164, 130, 255, 0.22) !important;
}

/* Textareas (Notes, Descriptions, Messages) */
.stTextArea textarea,
div[data-testid="stTextArea"] textarea {
    min-height: 145px !important;
    padding: 16px 20px !important;
    font-size: 1.05rem !important;
    line-height: 1.6 !important;
    font-weight: 500 !important;
    color: #241d18 !important;
    border-radius: 20px !important;
    background: rgba(255, 255, 255, 0.92) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.28) !important;
    box-shadow: 0 4px 16px -6px rgba(70, 45, 90, 0.08) !important;
    transition: all 0.2s ease !important;
}

.stTextArea textarea:focus,
div[data-testid="stTextArea"] textarea:focus {
    border-color: #a482ff !important;
    box-shadow: 0 0 0 3px rgba(164, 130, 255, 0.22), 0 8px 24px -8px rgba(120, 80, 190, 0.22) !important;
    background: #ffffff !important;
}

/* Chat Input Bar (AI Nova & Assistants) */
div[data-testid="stChatInput"] {
    border-radius: 28px !important;
    border: 1.5px solid rgba(164, 130, 255, 0.4) !important;
    background: rgba(255, 255, 255, 0.94) !important;
    box-shadow: 0 12px 32px -12px rgba(120, 80, 190, 0.3) !important;
    padding: 4px 8px !important;
    min-height: 56px !important;
}

div[data-testid="stChatInput"]:focus-within {
    border-color: #a482ff !important;
    box-shadow: 0 0 0 4px rgba(164, 130, 255, 0.25), 0 16px 36px -12px rgba(120, 80, 190, 0.38) !important;
}

div[data-testid="stChatInput"] textarea {
    font-size: 1.05rem !important;
    padding: 12px 18px !important;
    line-height: 1.5 !important;
    color: #241d18 !important;
}

/* Labels above widgets */
div[data-testid="stWidgetLabel"] label,
div[data-testid="stWidgetLabel"] p {
    font-size: 0.96rem !important;
    font-weight: 750 !important;
    color: #3f332a !important;
    margin-bottom: 6px !important;
}

/* Tabs as pills. Current Streamlit renders div[data-testid="stTab"] and paints
   the selected one with aria-selected, so style that node directly. */
.stTabs [role="tablist"] {
    gap: 6px;
    background: rgba(255, 255, 255, 0.5);
    padding: 6px;
    border-radius: 999px;
    border-bottom: none !important;
}

.stTabs div[data-testid="stTab"] {
    border-radius: 999px !important;
    padding: 8px 18px !important;
    min-height: 40px;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background 0.18s ease, color 0.18s ease;
}

.stTabs div[data-testid="stTab"] p {
    font-weight: 800 !important;
    font-size: 0.9rem !important;
    color: #6b5f52 !important;
}

.stTabs div[data-testid="stTab"][aria-selected="true"] {
    background: linear-gradient(135deg, #c9b8ff 0%, #a98bea 58%, #ef9ec8 100%) !important;
    box-shadow: 0 12px 22px -14px rgba(150, 110, 210, 0.8) !important;
}

.stTabs div[data-testid="stTab"][aria-selected="true"],
.stTabs div[data-testid="stTab"][aria-selected="true"] * {
    color: #fffaf3 !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

div[data-testid="stExpander"] {
    border-radius: 22px !important;
    border: 1px solid rgba(255, 255, 255, 0.85) !important;
    background: rgba(255, 255, 255, 0.55) !important;
    -webkit-backdrop-filter: blur(14px);
    backdrop-filter: blur(14px);
    overflow: hidden;
}

/* ---------------------------------------------------------------- */
/* 6. Auth screen                                                    */
/* ---------------------------------------------------------------- */
.auth-hero {
    text-align: center;
    padding: 8px 4px 20px;
}

.auth-orb {
    width: 84px; height: 84px;
    margin: 0 auto 16px;
    display: flex; align-items: center; justify-content: center;
    background: transparent;
}

.auth-orb img {
    border-radius: 26px !important;
}

.sidebar-header-card img {
    border-radius: 16px !important;
}

.auth-title {
    font-size: 1.7rem;
    font-weight: 850;
    letter-spacing: -0.03em;
    color: #241d18;
}

.auth-sub {
    margin-top: 6px;
    font-size: 0.88rem;
    color: #6b5f52;
}

.auth-note {
    background: rgba(255, 255, 255, 0.72);
    border: 1px dashed rgba(164, 135, 234, 0.55);
    border-radius: 18px;
    padding: 10px 14px;
    margin-bottom: 12px;
    font-size: 0.82rem;
    color: #5b4a86;
    text-align: center;
}

/* The account screen belongs to the pastel palette: no amber accent here. */
.st-key-auth_gate .stButton > button,
.st-key-auth_gate .stFormSubmitButton > button {
    background: rgba(255, 255, 255, 0.78) !important;
    border: 1px solid rgba(164, 135, 234, 0.35) !important;
    color: #3b2f55 !important;
    box-shadow: 0 10px 22px -16px rgba(140, 105, 200, 0.7) !important;
}

.st-key-auth_gate .stButton > button p,
.st-key-auth_gate .stFormSubmitButton > button p {
    color: inherit !important;
}

.st-key-auth_gate .stButton > button:hover,
.st-key-auth_gate .stFormSubmitButton > button:hover {
    background: #f6f1ff !important;
    border-color: rgba(140, 105, 200, 0.6) !important;
    color: #4b3a7a !important;
}

.st-key-auth_gate .stFormSubmitButton > button[kind="primary"],
.st-key-auth_gate .stFormSubmitButton > button[kind="primaryFormSubmit"],
.st-key-auth_gate .stButton > button[kind="primary"],
.st-key-auth_gate button[data-testid="stBaseButton-primaryFormSubmit"],
.st-key-auth_gate button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #c9b8ff 0%, #a98bea 48%, #ef9ec8 100%) !important;
    border: 1px solid rgba(150, 110, 200, 0.45) !important;
    color: #3b2a63 !important;
    box-shadow: 0 18px 34px -18px rgba(150, 110, 210, 0.8) !important;
}

.st-key-auth_gate .stFormSubmitButton > button[kind="primary"] p,
.st-key-auth_gate .stFormSubmitButton > button[kind="primaryFormSubmit"] p,
.st-key-auth_gate .stButton > button[kind="primary"] p {
    color: #3b2a63 !important;
}

.st-key-auth_gate .stFormSubmitButton > button[kind="primary"]:hover,
.st-key-auth_gate .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
    background: linear-gradient(135deg, #d6c8ff 0%, #b79bf2 48%, #f4aed2 100%) !important;
    color: #3b2a63 !important;
    transform: translateY(-2px) !important;
}

/* Tabs on the account screen: violet pill instead of the amber selection */
.st-key-auth_gate [role="tablist"] {
    background: rgba(255, 255, 255, 0.55) !important;
}

.st-key-auth_gate div[data-testid="stTab"][aria-selected="true"],
.st-key-auth_gate div[data-testid="stTab"][aria-selected="true"] * {
    background: linear-gradient(135deg, #bfa9ff 0%, #a487ea 55%, #ef9dc6 100%) !important;
    color: #3b2a63 !important;
}

.st-key-auth_gate div[data-testid="stTab"]:not([aria-selected="true"]) p {
    color: #6b5f52 !important;
}

.st-key-auth_gate .stTextInput > div > div > input {
    border: 1px solid rgba(164, 135, 234, 0.28) !important;
    background: rgba(255, 255, 255, 0.88) !important;
}

.st-key-auth_gate .stTextInput > div > div > input:focus {
    border-color: rgba(140, 105, 200, 0.65) !important;
    box-shadow: 0 0 0 3px rgba(164, 135, 234, 0.22) !important;
}

/* ---------------------------------------------------------------- */
/* 7. Responsive: phones and small tablets                           */
/* ---------------------------------------------------------------- */
@media (max-width: 1100px) {
    .block-container { padding-left: 1.2rem !important; padding-right: 1.2rem !important; }
    .metric-tile { padding: 18px !important; }
    .metric-value { font-size: 1.85rem !important; }
}

@media (max-width: 820px) {
    .block-container { padding-top: 1rem !important; padding-left: 0.85rem !important; padding-right: 0.85rem !important; }
    .hero-glass-card { padding: 20px 22px !important; border-radius: 26px !important; }
    .cmd-card, .metric-tile, .module-card { border-radius: 22px !important; }
    .stButton > button, .stFormSubmitButton > button {
        min-height: 48px !important;
        font-size: 0.9rem !important;
        padding: 11px 18px !important;
    }
    /* Phones: the sidebar is the navigation, so skip the chip row */
    .st-key-top_nav_row { display: none !important; }
    /* Only the OPEN drawer gets the wide overlay width. Forcing a min-width on
       the collapsed sidebar left a sliver of it sitting over the page. */
    section[data-testid="stSidebar"] { min-width: 0 !important; max-width: 92vw !important; }
    /* Streamlit marks the open drawer with data-collapsed="false" (it does not
       set aria-expanded), so this is the only selector that can widen it. */
    section[data-testid="stSidebar"][data-collapsed="false"] {
        min-width: min(88vw, 420px) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-left: 0.7rem !important;
        padding-right: 0.7rem !important;
    }
    /* The drawer is the narrowest surface in the app: trim the padding that
       otherwise leaves password fields ~130px wide on a phone. */
    section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
        padding: 10px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stFormSubmitButton"],
    section[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] > button {
        width: 100% !important;
    }
    section[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button {
        font-size: 0.84rem !important;
        padding: 10px 12px !important;
        white-space: nowrap !important;
    }
    section[data-testid="stSidebar"] .stTextInput input,
    section[data-testid="stSidebar"] .stNumberInput input {
        font-size: 1rem !important;
        padding: 10px 14px !important;
        min-height: 44px !important;
    }
    section[data-testid="stSidebar"] .stButton > button {
        font-size: 0.86rem !important;
        padding: 10px 12px !important;
    }
    .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
        min-height: 44px !important;
    }
    .metric-tile, .cmd-card, .module-card { min-width: 0 !important; }
    /* One metric per row on a phone: a fixed 172px tile wastes half the screen. */
    .metric-tile {
        min-height: 0 !important;
        padding: 14px 18px !important;
    }
    .metric-label { margin-bottom: 2px !important; }
    .metric-value,
    .metric-value.tight {
        font-size: 1.7rem !important;
        line-height: 1.15 !important;
        margin: 2px 0 !important;
        overflow-wrap: anywhere;
    }
    .metric-sub { margin-top: 0 !important; }
    .plotly-graph-div, .js-plotly-plot { max-width: 100% !important; }
    .auth-title { font-size: 1.4rem; }
    .auth-orb { width: 62px; height: 62px; border-radius: 22px; font-size: 1.7rem; }
}

@media (max-width: 520px) {
    .block-container { padding-left: 0.5rem !important; padding-right: 0.5rem !important; }
    .metric-value { font-size: 1.6rem !important; }
    .auth-hero { padding-bottom: 12px; }
}

/* ---------------------------------------------------------------- */
/* 8. 3D Visuals & Dynamic Motion (Orbnest Cosmic Nest & Cartoon)   */
/* ---------------------------------------------------------------- */
.stApp {
    perspective: 1400px;
}

.cmd-card, .metric-tile, .module-card, .sidebar-header-card {
    transition: transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1), box-shadow 0.35s cubic-bezier(0.2, 0.8, 0.2, 1) !important;
    transform-style: preserve-3d !important;
}

.cmd-card:hover, .module-card:hover {
    transform: translateY(-6px) rotateX(2deg) rotateY(-1.2deg) translateZ(8px) !important;
    box-shadow: 0 28px 56px -22px rgba(120, 85, 180, 0.35), 0 8px 20px -6px rgba(254, 240, 138, 0.25) !important;
}

.metric-tile:hover {
    transform: translateY(-6px) rotateX(2.5deg) rotateY(-1.5deg) translateZ(10px) !important;
    box-shadow: 0 32px 60px -24px rgba(120, 85, 180, 0.42), 0 10px 24px -6px rgba(254, 240, 138, 0.3) !important;
}

/* 3D Moving Orbnest Hero */
.orbnest-3d-hero {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.78) 0%, rgba(248, 242, 255, 0.65) 50%, rgba(255, 245, 250, 0.7) 100%) !important;
    -webkit-backdrop-filter: blur(20px) saturate(150%);
    backdrop-filter: blur(20px) saturate(150%);
    border: 1.5px solid rgba(255, 255, 255, 0.9) !important;
    border-radius: 30px !important;
    padding: 22px 30px !important;
    margin-bottom: 22px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    flex-wrap: wrap !important;
    gap: 18px !important;
    box-shadow: 0 24px 48px -24px rgba(120, 80, 190, 0.35), 0 4px 14px rgba(255, 255, 255, 0.8) !important;
    position: relative !important;
    overflow: hidden !important;
    transform-style: preserve-3d !important;
}

.orbnest-3d-scene {
    width: 90px;
    height: 90px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    animation: float3D 4.5s ease-in-out infinite;
    transform-style: preserve-3d;
}

.orbnest-orb-core {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #ffffff 0%, #fff3b0 30%, #fde047 70%, #f59e0b 100%);
    box-shadow: 0 0 28px rgba(253, 224, 71, 0.85), inset -2px -2px 6px rgba(217, 119, 6, 0.35);
    position: absolute;
    top: 26px;
    left: 26px;
    z-index: 2;
    animation: pulseOrbGlow 3s ease-in-out infinite alternate;
}

.orbnest-orbit-ring {
    width: 88px;
    height: 40px;
    border: 3.5px solid rgba(255, 255, 255, 0.95);
    border-radius: 50%;
    position: absolute;
    top: 25px;
    left: 1px;
    z-index: 3;
    transform: rotateX(62deg) rotateZ(-16deg);
    animation: spinOrbit 7s linear infinite;
    box-shadow: 0 0 16px rgba(255, 255, 255, 0.95);
}

.orbnest-orbit-dot {
    width: 9px;
    height: 9px;
    background: #ffffff;
    border-radius: 50%;
    position: absolute;
    top: -5px;
    right: 14px;
    box-shadow: 0 0 10px #ffffff;
}

.orbnest-nest-crescent {
    width: 66px;
    height: 33px;
    border-bottom: 7.5px solid #f472b6;
    border-radius: 0 0 66px 66px;
    position: absolute;
    bottom: 10px;
    left: 12px;
    z-index: 1;
    filter: drop-shadow(0 4px 10px rgba(244, 114, 182, 0.65));
}

.orbnest-hero-text {
    flex: 1;
    min-width: 240px;
}

.orbnest-hero-badge {
    font-size: 0.78rem;
    font-weight: 850;
    color: #8063b5;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(196, 181, 253, 0.25);
    padding: 4px 12px;
    border-radius: 99px;
    border: 1px solid rgba(196, 181, 253, 0.4);
}

.orbnest-hero-title {
    font-size: 2.15rem;
    font-weight: 900;
    color: #241d18;
    letter-spacing: -0.03em;
    margin: 4px 0 2px 0;
    text-shadow: 0 2px 10px rgba(180, 150, 230, 0.25);
}

.orbnest-hero-tagline {
    font-size: 0.98rem;
    color: #726052;
    font-weight: 600;
    font-style: italic;
}

.orbnest-hero-time-card {
    text-align: right;
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(196, 181, 253, 0.35);
    border-radius: 20px;
    padding: 12px 20px;
    box-shadow: 0 10px 24px -16px rgba(120, 80, 190, 0.4);
}

.orbnest-time-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #8a7a67;
    font-weight: 750;
}

.orbnest-time-value {
    font-size: 0.96rem;
    font-weight: 750;
    color: #241d18;
    font-family: 'JetBrains Mono', monospace;
    margin-top: 3px;
}

.orbnest-status-pill {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 800;
    color: #2e7d5b;
    background: #e8f7ee;
    padding: 2px 8px;
    border-radius: 99px;
    margin-top: 4px;
}

/* AI Cartoon Mascot Banner */
.ai-cartoon-banner {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.8) 0%, rgba(247, 241, 255, 0.75) 100%) !important;
    border: 1.5px solid rgba(196, 181, 253, 0.45) !important;
    border-radius: 24px !important;
    padding: 14px 22px !important;
    display: flex !important;
    align-items: center !important;
    gap: 18px !important;
    margin-bottom: 14px !important;
    box-shadow: 0 14px 30px -16px rgba(120, 80, 190, 0.32) !important;
    animation: floatCartoon 4.2s ease-in-out infinite !important;
}

.nova-cartoon-svg {
    filter: drop-shadow(0 8px 16px rgba(160, 120, 220, 0.35));
    animation: waveCartoon 3s ease-in-out infinite alternate;
}

.ai-cartoon-bubble {
    flex: 1;
}

@keyframes spinOrbit {
    0% { transform: rotateX(62deg) rotateZ(0deg); }
    100% { transform: rotateX(62deg) rotateZ(360deg); }
}

@keyframes float3D {
    0%, 100% { transform: translateY(0px) rotateY(0deg) rotateX(0deg); }
    50% { transform: translateY(-10px) rotateY(8deg) rotateX(4deg); }
}

@keyframes pulseOrbGlow {
    0% { transform: scale(0.96); box-shadow: 0 0 20px rgba(253, 224, 71, 0.7); }
    100% { transform: scale(1.04); box-shadow: 0 0 32px rgba(253, 224, 71, 0.95); }
}

@keyframes floatCartoon {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
}

@keyframes waveCartoon {
    0%, 100% { transform: rotate(-2deg); }
    50% { transform: rotate(2deg); }
}

/* ---------------------------------------------------------------- */
/* 9. Global search results (sidebar)                                */
/* ---------------------------------------------------------------- */
.search-hit {
    background: rgba(255, 255, 255, 0.88) !important;
    border: 1px solid rgba(164, 135, 234, 0.24) !important;
    border-radius: 14px !important;
    padding: 8px 12px !important;
    margin: 6px 0 2px 0 !important;
}

.search-module {
    font-size: 0.64rem;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #8063b5;
    font-weight: 800;
}

.search-title {
    font-size: 0.86rem;
    font-weight: 780;
    color: #1c1712;
    line-height: 1.3;
    margin-top: 1px;
}

.search-snippet {
    font-size: 0.74rem;
    color: #5f5347;
    line-height: 1.35;
    margin-top: 2px;
}

/* ---------------------------------------------------------------- */
/* 10. Accessibility & motion preferences                            */
/* ---------------------------------------------------------------- */
/* Muted text was too light against the cream cards for comfortable
   reading; this keeps the cozy look while meeting contrast guidance. */
.metric-sub,
.metric-label,
.cmd-caption,
[data-testid="stCaptionContainer"] {
    color: #5f5347 !important;
}

/* Keyboard focus must be obvious: Streamlit's default ring disappears on
   the custom gradient buttons. */
:where(button, a, summary, input, textarea, select, [role="radio"], [tabindex]):focus-visible {
    outline: 3px solid rgba(109, 84, 168, 0.85) !important;
    outline-offset: 3px !important;
    border-radius: 10px !important;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible,
.stFormSubmitButton > button:focus-visible,
summary:focus-visible {
    outline: 3px solid #6d54a8 !important;
    outline-offset: 3px !important;
    box-shadow: 0 0 0 5px rgba(164, 130, 255, 0.28) !important;
}

/* Respect reduced-motion: the floating orbs and card lifts are decorative. */
@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation-duration: 0.001ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.001ms !important;
        scroll-behavior: auto !important;
    }

    .cmd-card:hover,
    .metric-tile:hover,
    .module-card:hover,
    .hero-glass-card:hover,
    .ai-cartoon-banner {
        transform: none !important;
    }
}
</style>
"""
