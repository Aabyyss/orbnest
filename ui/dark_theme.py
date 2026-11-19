"""
Dark Mode Theme Layer for Orbnest (Midnight Velvet & Neon Pastel)
Provides an ultra-high contrast, cozy dark aesthetic:
deep violet/obsidian canvas, frosted midnight glass panels, crisp luminescent typography,
and glowing lavender/rose accents.
"""

DARK_GLASS_CSS = """
<style>
/* ---------------------------------------------------------------- */
/* 1. Midnight Canvas: deep obsidian with subtle neon-pastel glow   */
/* ---------------------------------------------------------------- */
.stApp {
    background-color: #0d0b13 !important;
    background-image:
        radial-gradient(at 10% 4%, rgba(147, 51, 234, 0.22) 0px, transparent 45%),
        radial-gradient(at 95% 6%, rgba(236, 72, 153, 0.18) 0px, transparent 42%),
        radial-gradient(at 85% 92%, rgba(245, 158, 11, 0.14) 0px, transparent 46%),
        radial-gradient(at 5% 88%, rgba(56, 189, 248, 0.16) 0px, transparent 46%),
        linear-gradient(165deg, #0e0c16 0%, #13101e 50%, #0d0b14 100%) !important;
    background-attachment: fixed !important;
    color: #f8fafc !important;
}

/* All headings, labels, and text high contrast */
h1, h2, h3, h4, h5, h6, p, span, label, div {
    color: #f1f5f9;
}

/* ---------------------------------------------------------------- */
/* 2. Frosted Midnight Panels                                       */
/* ---------------------------------------------------------------- */
.cmd-card,
.metric-tile,
.module-card,
.sidebar-header-card,
.account-chip {
    background: rgba(24, 20, 36, 0.78) !important;
    -webkit-backdrop-filter: blur(20px) saturate(160%);
    backdrop-filter: blur(20px) saturate(160%);
    border: 1px solid rgba(164, 130, 255, 0.25) !important;
    border-radius: 28px !important;
    box-shadow: 0 20px 42px -24px rgba(0, 0, 0, 0.85) !important;
    color: #f8fafc !important;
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
    background: linear-gradient(180deg, #c084fc, #f472b6);
    border-radius: 28px 0 0 28px;
}

.metric-label {
    color: #c4b5fd !important;
    font-size: 0.80rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

.metric-value {
    color: #ffffff !important;
    font-size: 2.15rem !important;
    font-weight: 850 !important;
}

.metric-subtext {
    color: #94a3b8 !important;
}

.module-card-title {
    color: #ffffff !important;
    font-size: 1.15rem !important;
    font-weight: 850 !important;
}

.module-card-desc {
    color: #cbd5e1 !important;
    font-size: 0.90rem !important;
}

/* ---------------------------------------------------------------- */
/* 3. Midnight Sidebar                                              */
/* ---------------------------------------------------------------- */
section[data-testid="stSidebar"] {
    background: rgba(14, 11, 22, 0.88) !important;
    -webkit-backdrop-filter: blur(22px) saturate(160%);
    backdrop-filter: blur(22px) saturate(160%);
    border-right: 1px solid rgba(164, 130, 255, 0.22) !important;
    box-shadow: 18px 0 46px -34px rgba(0, 0, 0, 0.9) !important;
}

section[data-testid="stSidebar"] .stButton > button {
    border-radius: 18px !important;
    min-height: 50px !important;
    justify-content: flex-start !important;
    background: rgba(30, 25, 45, 0.65) !important;
    border: 1px solid rgba(164, 130, 255, 0.22) !important;
    color: #f1f5f9 !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #a855f7 0%, #7c3aed 55%, #ec4899 100%) !important;
    border: 1px solid rgba(192, 132, 252, 0.6) !important;
    color: #ffffff !important;
    box-shadow: 0 16px 28px -14px rgba(168, 85, 247, 0.65) !important;
}

.sidebar-section-title {
    color: #a78bfa !important;
    font-weight: 850 !important;
    letter-spacing: 0.08em !important;
}

/* ---------------------------------------------------------------- */
/* 4. Inputs & Forms in Dark Mode                                    */
/* ---------------------------------------------------------------- */
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
.stTextArea textarea,
div[data-testid="stTextArea"] textarea {
    background: rgba(22, 18, 33, 0.92) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.35) !important;
    color: #f8fafc !important;
    border-radius: 18px !important;
}

.stTextInput input,
.stNumberInput input,
.stDateInput input,
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input {
    color: #ffffff !important;
    background: transparent !important;
}

.stTextArea textarea,
div[data-testid="stTextArea"] textarea {
    color: #ffffff !important;
}

div[data-testid="stChatInput"] {
    background: rgba(24, 20, 36, 0.92) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.4) !important;
}

div[data-testid="stChatInput"] textarea {
    color: #ffffff !important;
}

/* ---------------------------------------------------------------- */
/* 5. Buttons in Dark Mode                                           */
/* ---------------------------------------------------------------- */
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {
    background: rgba(36, 30, 54, 0.85) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.35) !important;
    color: #f1f5f9 !important;
    border-radius: 999px !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
.stDownloadButton > button:hover {
    background: rgba(54, 44, 82, 0.95) !important;
    border-color: #c084fc !important;
    color: #ffffff !important;
}

.stButton > button[kind="primary"],
.stButton > button[kind="primaryFormSubmit"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: linear-gradient(135deg, #a855f7 0%, #7c3aed 55%, #ec4899 100%) !important;
    border: 1px solid rgba(192, 132, 252, 0.6) !important;
    color: #ffffff !important;
    box-shadow: 0 16px 30px -14px rgba(168, 85, 247, 0.7) !important;
}

/* ---------------------------------------------------------------- */
/* 6. Tabs, Badges & Chat Messages                                  */
/* ---------------------------------------------------------------- */
.stTabs [role="tablist"] {
    background: rgba(24, 20, 36, 0.65) !important;
}

.stTabs div[data-testid="stTab"] p {
    color: #cbd5e1 !important;
}

.stTabs div[data-testid="stTab"][aria-selected="true"] {
    background: linear-gradient(135deg, #a855f7 0%, #7c3aed 55%, #ec4899 100%) !important;
    color: #ffffff !important;
}

.stChatMessage {
    background: rgba(24, 20, 36, 0.85) !important;
    border: 1.5px solid rgba(164, 130, 255, 0.25) !important;
    color: #f8fafc !important;
}

div[data-testid="stExpander"] {
    background: rgba(24, 20, 36, 0.65) !important;
    border: 1px solid rgba(164, 130, 255, 0.25) !important;
}
</style>
"""
