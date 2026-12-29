"""Dark smart-city styling shared by the Streamlit pages."""

from __future__ import annotations

import streamlit as st


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root { color-scheme: dark; }
        html, body, .stApp, [data-testid="stAppViewContainer"] {
            background: #071522;
            color: #E8F0F7;
            font-family: Inter, "Segoe UI", sans-serif;
        }
        [data-testid="stHeader"] { background: rgba(7, 21, 34, .94); }
        [data-testid="stAppViewContainer"] .main .block-container {
            max-width: 1500px;
            padding: 2rem clamp(1rem, 3vw, 2.8rem) 3.5rem;
        }
        h1, h2, h3, h4 {
            color: #F3F8FC;
            font-family: Inter, "Segoe UI", sans-serif;
            letter-spacing: -.025em;
            font-weight: 720;
        }
        h1 { font-size: clamp(1.9rem, 3vw, 2.65rem) !important; line-height: 1.18; }
        h2 { font-size: 1.5rem !important; line-height: 1.25; }
        h3 { font-size: 1.18rem !important; line-height: 1.3; }
        h4 { font-size: 1.02rem !important; line-height: 1.35; }
        p, li { color: #B8C9D8; line-height: 1.65; }
        [data-testid="stHorizontalBlock"] { align-items: stretch; gap: 1.2rem; }
        [data-testid="stColumn"] { min-width: 0; }
        [data-testid="stPlotlyChart"],
        [data-testid="stDataFrame"],
        [data-testid="stDataEditor"] { width: 100%; min-width: 0; }
        [data-testid="stSidebar"] {
            background: #091B2A;
            border-right: 1px solid #19354A;
        }
        [data-testid="stSidebar"] > div:first-child { background: #091B2A; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #AFC1D0 !important;
        }
        .sidebar-brand {
            display: flex; align-items: center; gap: 12px;
            padding: 12px 4px 26px;
        }
        .sidebar-mark {
            width: 42px; height: 42px; display: grid; place-items: center;
            border-radius: 13px; color: #071522; font-size: 17px; font-weight: 900;
            background: linear-gradient(140deg, #5DE4D1, #2DB9C5);
        }
        .sidebar-brand strong {
            display: block; color: #F3F8FC; font-size: 12px; letter-spacing: .09em;
        }
        .sidebar-brand small {
            display: block; color: #83A1B5; font-size: 9px;
            letter-spacing: .12em; margin-top: 5px;
        }
        .sidebar-kicker {
            margin: 3px 0 9px 9px; color: #6F8DA2;
            font-size: 9px; font-weight: 800; letter-spacing: .16em;
        }
        [data-testid="stSidebar"] [role="radiogroup"] { gap: 5px; }
        [data-testid="stSidebar"] [role="radiogroup"] label {
            border-radius: 10px; padding: 8px 10px;
            color: #C5D3DE !important; transition: background .16s ease, color .16s ease;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: #122B3E; color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: #123849; color: #FFFFFF !important;
            box-shadow: inset 3px 0 #39D0C2;
        }
        .sidebar-status {
            margin-top: 26px; padding: 16px 5px; border-top: 1px solid #1B3548;
            color: #87A0B2; font-size: 9px; font-weight: 800; letter-spacing: .12em;
        }
        .sidebar-status span { float: right; color: #C1D0DB; }
        .page-kicker, .section-kicker {
            color: #4CD7D0; font-size: 9px; font-weight: 850;
            letter-spacing: .17em; text-transform: uppercase;
        }
        .page-kicker { margin: 3px 0 9px; }
        .page-description {
            max-width: 900px; margin: 0 0 21px;
            color: #A9BBCB; font-size: 14px; line-height: 1.65;
        }
        .hero {
            position: relative; overflow: hidden; border: 1px solid #1E4259;
            border-radius: 22px; padding: 34px 38px;
            background:
                radial-gradient(ellipse at 85% 22%, rgba(43, 199, 193, .18), transparent 30%),
                linear-gradient(120deg, #10283D 0%, #0E3044 58%, #0D3B4B 100%);
            box-shadow: 0 16px 40px rgba(0, 0, 0, .24);
        }
        .hero-grid {
            position: relative; z-index: 1; display: grid;
            grid-template-columns: minmax(0, 1fr) 230px; gap: 26px; align-items: center;
        }
        .hero-label {
            color: #64E1D2; font-size: 9px; font-weight: 850;
            letter-spacing: .17em; margin-bottom: 20px;
        }
        .hero h1 { margin: 0 0 12px; max-width: 700px; }
        .hero p { margin: 0; max-width: 680px; color: #C0CFDA; font-size: 14px; }
        .hero-stat {
            padding: 20px; border: 1px solid rgba(195, 225, 230, .2);
            border-radius: 16px; background: rgba(255, 255, 255, .055);
        }
        .hero-stat small {
            color: #8FB0C2; font-size: 9px; font-weight: 800; letter-spacing: .14em;
        }
        .hero-stat strong { display: block; margin: 7px 0 2px; color: #F5FAFD; font-size: 46px; }
        .hero-stat span { color: #BED0DD; font-size: 11px; }
        .hero-equation {
            display: block; margin-top: 16px; padding-top: 12px;
            border-top: 1px solid rgba(150, 200, 210, .2);
            color: #63E0D2 !important; font-size: 15px !important; font-weight: 700;
        }
        .hero-note { margin: 8px 3px 17px; color: #8198A9; font-size: 10px; text-align: right; }
        [data-testid="stMetric"] {
            box-sizing: border-box; min-height: 116px; height: 116px;
            padding: 15px 17px; border: 1px solid #1C394E; border-radius: 14px;
            background: #0E2234; box-shadow: 0 5px 16px rgba(0, 0, 0, .14);
        }
        [data-testid="stMetricLabel"] { color: #A4B8C7 !important; font-size: 10px !important; }
        [data-testid="stMetricValue"] { color: #F3F8FC !important; font-size: 24px !important; }
        [data-testid="stMetricDelta"] { font-size: 10px; }
        [data-testid="stWidgetLabel"] p { color: #DCE7EF !important; font-weight: 600; }
        [data-testid="stDataFrame"], [data-testid="stDataEditor"] {
            overflow: hidden; border: 1px solid #1C394E; border-radius: 10px;
        }
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] > [data-testid="stFullScreenFrame"] > [data-testid="stPlotlyChart"]),
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] > [data-testid="stFullScreenFrame"] > [data-testid="stDataFrame"]),
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] > [data-testid="stFullScreenFrame"] > [data-testid="stDataEditor"]) {
            border: 1px solid #1C394E; border-radius: 15px;
            background: #0D2031; box-shadow: 0 6px 20px rgba(0, 0, 0, .15);
        }
        .section-row {
            display: flex; align-items: center; min-height: 44px;
            margin: 24px 0 12px;
        }
        .section-row h2, .section-row h3 { margin: 3px 0 0; }
        .concept-card {
            min-height: 158px; height: 100%; box-sizing: border-box;
            padding: 16px; border: 1px solid #1D3D52; border-radius: 14px;
            background: linear-gradient(145deg, #10283B, #0E2030);
        }
        .concept-icon { margin-bottom: 9px; color: #4CD7D0; font-size: 19px; }
        .concept-card h3 { margin: 0 0 6px; color: #F2F7FA; }
        .concept-card p { margin: 0; color: #AFC1D0; font-size: 11px; line-height: 1.55; }
        .math-callout {
            margin: 12px 0; padding: 13px 15px; border-left: 3px solid #38D2C7;
            border-radius: 0 10px 10px 0; background: #102A3A; color: #DCE9F1;
        }
        .math-callout strong { display: block; margin-bottom: 3px; color: #63E0D2; }
        .formula-box {
            padding: 14px 16px; border: 1px solid #21465B; border-radius: 12px;
            background: #0B1C2A;
        }
        .status-chip {
            display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px;
            border: 1px solid #244357; border-radius: 999px;
            color: #E2EBF1; font-size: 10px; font-weight: 700;
        }
        .status-dot {
            width: 8px; height: 8px; border-radius: 50%;
            background: var(--status-color); box-shadow: 0 0 10px var(--status-color);
        }
        div.stButton > button {
            min-height: 42px; border: 1px solid #2B5064; border-radius: 10px;
            background: #10283B; color: #EAF3F8; font-weight: 650;
            transition: background .16s ease, border-color .16s ease, box-shadow .16s ease;
        }
        div.stButton > button:hover {
            border-color: #3AD1C5; background: #15364A; color: #FFFFFF;
            box-shadow: 0 4px 14px rgba(49, 201, 193, .12);
        }
        div.stButton > button[kind="primary"] {
            border-color: #2CBDB8; background: #21AFAF; color: #061822;
            box-shadow: 0 5px 16px rgba(33, 175, 175, .18);
        }
        div.stButton > button[kind="primary"]:hover {
            border-color: #67E2D5; background: #47D0C7; color: #061822;
        }
        [data-testid="stAlert"] { border-radius: 12px; }
        [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #1D3B50; }
        [data-baseweb="tab"] { padding: 9px 13px; color: #AFC1D0; }
        [aria-selected="true"][data-baseweb="tab"] {
            color: #65E1D4 !important; border-bottom-color: #3BD0C6 !important;
        }
        @media (max-width: 900px) {
            .hero { padding: 26px 22px; }
            .hero-grid { grid-template-columns: 1fr; gap: 16px; }
            .hero-stat { max-width: 280px; }
            [data-testid="stAppViewContainer"] .main .block-container {
                padding: 1.25rem 1rem 2rem;
            }
        }
        @media (max-width: 620px) {
            .hero-stat { max-width: none; }
            .hero h1 { font-size: 1.9rem !important; }
            .section-row { margin-top: 18px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
