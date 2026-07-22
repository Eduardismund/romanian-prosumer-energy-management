"""Static CSS blocks and the per-appliance theme builder."""
from __future__ import annotations

from config import APP_COLOURS

MATERIAL_SYMBOLS_LINK = (
    '<link rel="stylesheet" '
    'href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined">'
)

CHROME_CSS = """
    <style>
    .block-container {
        padding-top: 0 !important;
        padding-bottom: 2rem !important;
        margin-top: 0 !important;
    }
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background-color: #f1f4f8 !important;
    }
    .stApp {
        min-height: 100vh !important;
    }
    .block-container h1,
    .block-container [data-testid="stMarkdownContainer"] h1 {
        margin-top: 0 !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
    .main > div:first-child { padding-top: 0 !important; }
    [data-testid="stMain"],
    [data-testid="stMain"] > div,
    [data-testid="stMain"] section {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    html, body {
        overscroll-behavior: none !important;
        overflow-x: hidden !important;
    }
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
        background: transparent;
    }
    ::-webkit-scrollbar-track,
    ::-webkit-scrollbar-corner {
        background: transparent !important;
    }
    ::-webkit-scrollbar-thumb {
        background: transparent !important;
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover,
    ::-webkit-scrollbar-thumb:active {
        background: rgba(255, 255, 255, 0.95) !important;
        box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.05);
    }
    * {
        scrollbar-width: thin;
        scrollbar-color: transparent transparent;
    }
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stStatusWidget"],
    [data-testid="stDeployButton"],
    [data-testid="stAppDeployButton"],
    [data-testid="stMainMenu"],
    #MainMenu,
    header,
    footer {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }
    [data-testid="stSidebar"],
    [data-testid="stSidebar"][aria-expanded="false"] {
        visibility: visible !important;
        transform: none !important;
        margin-left: 0 !important;
        min-width: 440px !important;
        max-width: 440px !important;
        width: 440px !important;
    }
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"],
    [data-testid="stSidebar"] > div {
        visibility: visible !important;
        display: block !important;
    }
    [data-testid="stSidebar"] > div,
    [data-testid="stSidebar"] section,
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"] {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    [data-testid="stSidebarUserContent"] {
        transform: translateY(-32px) !important;
    }
    [data-testid="stSidebar"] [data-testid="stHeader"] {
        height: 0 !important;
        display: none !important;
    }
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarUserContent"] ~ [class*="collapseControl"] {
        display: none !important;
    }
    </style>
    """

METRIC_CSS = """
    <style>
    [data-testid="stMetric"] {
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        text-align: center !important;
    }
    [data-testid="stMetric"] > * {
        width: 100% !important;
        text-align: center !important;
    }
    [data-testid="stMetric"] [data-testid="stMarkdownContainer"],
    [data-testid="stMetric"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricValue"] > *,
    [data-testid="stMetricDelta"] > * {
        text-align: center !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }
    [data-testid="stMetricLabel"] {
        transform: translateX(60px) !important;
    }
    </style>
    """

WALLET_CSS = """
    <style>
    .st-key-wallet_floating {
        position: fixed !important;
        top: 10px !important;
        right: 16px !important;
        z-index: 9999 !important;
        background: white !important;
        padding: 8px 12px 6px 12px !important;
        border-radius: 10px !important;
        box-shadow: 0 3px 14px rgba(0, 0, 0, 0.12) !important;
        border: 1px solid #e6e6e6 !important;
        width: 168px !important;
        max-width: 168px !important;
    }
    .st-key-wallet_floating [data-testid="stVerticalBlock"],
    .st-key-wallet_floating [data-testid="stVerticalBlockBorderWrapper"] {
        gap: 2px !important;
    }
    .st-key-wallet_floating [data-testid="stButton"] button {
        padding: 2px 10px !important;
        font-size: 11px !important;
        min-height: 0 !important;
        line-height: 1.2 !important;
        border-radius: 6px !important;
    }
    </style>
    """

METRIC_BLOCK_OVERLAY_CSS = """
        <style>
        [class*="st-key-metric_block_"] {
            position: relative !important;
            cursor: pointer;
        }
        [class*="st-key-metric_block_"] [data-testid="stButton"] {
            position: absolute !important;
            inset: 0 !important;
            margin: 0 !important;
            z-index: 5 !important;
        }
        [class*="st-key-metric_block_"] [data-testid="stButton"] button {
            width: 100% !important;
            height: 100% !important;
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            opacity: 0 !important;
            cursor: pointer !important;
        }
        </style>
        """


def appliance_theme_css():
    body = "\n".join(
        f"""
    .st-key-app_card_{name} {{
        border-left: 4px solid {color} !important;
    }}
    .st-key-app_row_{name} {{
        transform: translateX(-24px);
    }}
    .st-key-app_slider_{name} label {{
        font-size: 1.55rem !important;
        font-weight: 600 !important;
        margin-bottom: -6px !important;
        padding-bottom: 0 !important;
        line-height: 1.2 !important;
    }}
    .st-key-app_slider_{name} [data-testid="stSlider"] > div {{
        padding-top: 0 !important;
    }}
    .st-key-app_slider_{name} [data-testid="stSlider"] {{
        transform: translateY(16px);
    }}
    .st-key-app_slider_{name} [data-testid="stSliderThumbValue"],
    .st-key-app_slider_{name} [data-baseweb="slider"] [role="slider"] > div {{
        color: #000 !important;
        font-size: 1rem !important;
        font-weight: 700 !important;
        transform: translateY(-6px) !important;
    }}
    .st-key-app_slider_{name} [data-baseweb="slider"] div[style*="background-color"]:not([role="slider"]) {{
        background-color: transparent !important;
    }}
    .st-key-app_slider_{name} [data-baseweb="slider"] {{
        position: relative;
    }}
    .st-key-app_slider_{name} [data-baseweb="slider"]::before {{
        content: "";
        position: absolute;
        left: 0; right: 0; top: 50%;
        transform: translateY(-50%);
        height: 4px;
        background: {color};
        border-radius: 2px;
        z-index: 0;
        pointer-events: none;
    }}
    .st-key-app_slider_{name} [data-baseweb="slider"] [role="slider"] {{
        background-color: {color} !important;
        border-color: {color} !important;
        width: 14px !important;
        height: 14px !important;
        z-index: 1;
    }}
    """
        for name, color in APP_COLOURS.items()
    )
    return f"<style>{body}</style>"
