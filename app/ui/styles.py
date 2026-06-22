"""Enterprise CSS — Azure / GCP / OpenAI Platform inspired theme."""


def inject_styles(dark_mode: bool = False) -> str:
    if dark_mode:
        bg = "#0F172A"
        card = "#1E293B"
        text = "#F1F5F9"
        text_sec = "#94A3B8"
        border = "#334155"
    else:
        bg = "#F5F7FA"
        card = "#FFFFFF"
        text = "#111827"
        text_sec = "#6B7280"
        border = "#E5E7EB"

    return f"""
<style>
    :root {{
        --bg-page: {bg};
        --bg-card: {card};
        --accent-blue: #2563EB;
        --text-primary: {text};
        --text-secondary: {text_sec};
        --border-light: {border};
    }}

    .stApp {{ background-color: {bg} !important; }}
    .main .block-container {{
        padding-top: 0.75rem;
        max-width: 1320px;
        padding-bottom: 2rem;
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: {card} !important;
        border-right: 1px solid {border} !important;
    }}
    section[data-testid="stSidebar"] .stMarkdown {{
        color: {text} !important;
    }}

    /* Top bar */
    .top-bar-brand {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}
    .brand-logo {{
        width: 40px; height: 40px;
        background: #2563EB; color: #FFF;
        border-radius: 10px;
        display: flex; align-items: center; justify-content: center;
        font-weight: 800; font-size: 0.8rem;
        box-shadow: 0 4px 10px rgba(37,99,235,0.25);
    }}
    .top-bar-title {{
        color: {text};
        font-size: 1.35rem;
        font-weight: 700;
        line-height: 1.2;
    }}
    .top-bar-subtitle {{
        color: {text_sec};
        font-size: 0.82rem;
        margin-top: 2px;
    }}

    /* Cards */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: {card} !important;
        border-color: {border} !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 4px 12px rgba(0,0,0,0.04) !important;
        padding: 1rem 1.15rem !important;
    }}
    .card-header {{
        color: {text};
        font-size: 1.05rem;
        font-weight: 700;
    }}
    .card-divider {{
        border-bottom: 1px solid {border};
        margin: 0.6rem 0 0.85rem 0;
    }}
    .card-subtitle {{ color: {text_sec}; font-size: 0.82rem; margin-bottom: 0.75rem; }}
    .format-tags {{
        color: {text_sec};
        font-size: 0.78rem;
        margin-bottom: 0.65rem;
        letter-spacing: 0.03em;
    }}

    /* WEB | API segmented toggle */
    .mode-toggle-marker, .top-bar-marker, .workspace-marker,
    .response-area-marker, .api-mode-marker {{ display: none; }}

    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] > label {{
        display: none !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] > div {{
        display: flex !important;
        flex-direction: row !important;
        gap: 0 !important;
        background: #F3F4F6;
        border: 1px solid {border};
        border-radius: 10px;
        padding: 3px;
        width: 100%;
    }}
    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] label {{
        flex: 1; text-align: center; margin: 0 !important;
        padding: 0.4rem 0.6rem !important;
        border-radius: 8px !important;
        cursor: pointer;
    }}
    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] label span {{
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        color: {text_sec} !important;
        letter-spacing: 0.04em;
    }}
    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] label:has(input:checked) {{
        background: #2563EB !important;
        box-shadow: 0 2px 6px rgba(37,99,235,0.3) !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.mode-toggle-marker) div[data-testid="stRadio"] label:has(input:checked) span {{
        color: #FFFFFF !important;
    }}

    /* File uploader */
    div[data-testid="stFileUploader"] section {{
        border: 1.5px dashed {border} !important;
        border-radius: 10px !important;
        background: {bg} !important;
        min-height: 120px !important;
    }}
    div[data-testid="stFileUploader"] section:hover {{
        border-color: #2563EB !important;
        background: #EFF6FF !important;
    }}

    /* Text area */
    div[data-testid="stTextArea"] textarea {{
        border: 1px solid {border} !important;
        border-radius: 10px !important;
        background: {card} !important;
        color: {text} !important;
    }}
    div[data-testid="stTextArea"] textarea:focus {{
        border-color: #2563EB !important;
        box-shadow: 0 0 0 3px rgba(37,99,235,0.12) !important;
    }}

    /* Buttons */
    .stButton > button[kind="primary"] {{
        background: #2563EB !important;
        color: #FFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    .stButton > button[kind="primary"]:hover {{ background: #1D4ED8 !important; }}
    .stButton > button[kind="primary"]:disabled {{ background: #93C5FD !important; }}

    .stLinkButton > a {{
        color: #2563EB !important;
        border: 1px solid #2563EB !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}

    /* Badges & status */
    .doc-badge {{
        background: #EFF6FF; color: #2563EB;
        padding: 0.3rem 0.65rem; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600;
        display: inline-block; margin-bottom: 0.5rem;
    }}
    .status-ok {{
        background: #ECFDF5; color: #059669;
        padding: 0.25rem 0.6rem; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600; display: inline-block;
    }}
    .status-warn {{
        background: #FFFBEB; color: #D97706;
        padding: 0.25rem 0.6rem; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600; display: inline-block;
    }}
    .status-error {{
        background: #FEF2F2; color: #DC2626;
        padding: 0.25rem 0.6rem; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600; display: inline-block;
    }}
    .conf-high {{ background:#ECFDF5;color:#059669;padding:0.25rem 0.65rem;border-radius:999px;font-weight:700;font-size:0.85rem; }}
    .conf-medium {{ background:#FFFBEB;color:#D97706;padding:0.25rem 0.65rem;border-radius:999px;font-weight:700;font-size:0.85rem; }}
    .conf-low {{ background:#FEF2F2;color:#DC2626;padding:0.25rem 0.65rem;border-radius:999px;font-weight:700;font-size:0.85rem; }}

    /* Sidebar weather */
    .weather-card {{
        background: {bg};
        border: 1px solid {border};
        border-radius: 12px;
        padding: 0.85rem 0.95rem;
        margin-top: 0.35rem;
    }}
    .weather-header {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 0.5rem;
    }}
    .weather-icon {{ font-size: 1.75rem; line-height: 1; }}
    .weather-location {{
        color: {text};
        font-size: 0.82rem;
        font-weight: 700;
        line-height: 1.25;
    }}
    .weather-condition {{
        color: {text_sec};
        font-size: 0.76rem;
        margin-top: 2px;
    }}
    .weather-temp {{
        color: {text};
        font-size: 1.65rem;
        font-weight: 800;
        line-height: 1.1;
        margin-bottom: 0.55rem;
    }}
    .weather-meta {{
        display: flex;
        flex-direction: column;
        gap: 4px;
        color: {text_sec};
        font-size: 0.74rem;
    }}
    .weather-updated {{
        margin-top: 4px;
        font-size: 0.68rem;
        opacity: 0.85;
    }}

    /* API endpoints */
    .api-endpoint {{
        background: {bg};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 0.65rem 0.9rem;
        margin-bottom: 0.5rem;
        font-family: "SF Mono", Monaco, monospace;
        font-size: 0.82rem;
        color: {text};
    }}
    .api-method-get {{ color: #059669; font-weight: 700; }}
    .api-method-post {{ color: #2563EB; font-weight: 700; }}

    div[data-testid="stExpander"] {{ border-color: {border} !important; border-radius: 10px; }}
    .stCaption {{ color: {text_sec} !important; }}
    hr {{ border-color: {border} !important; }}
    #MainMenu, footer {{ visibility: hidden; }}
</style>
"""
