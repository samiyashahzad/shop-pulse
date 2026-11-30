"""Shared ShopPulse design system, navigation, and chart styling helpers."""

import streamlit as st


CHART_PALETTE = ["#4F46E5", "#7C3AED", "#0EA5E9", "#10B981", "#F59E0B", "#EC0A8F", "#CBD5E1"]


GLOBAL_CSS = """
<style>
:root {
    --sp-primary: #4F46E5;
    --sp-secondary: #7C3AED;
    --sp-success: #10B981;
    --sp-warning: #F59E0B;
    --sp-bg: #F8FAFC;
    --sp-surface: #FFFFFF;
    --sp-text: #0F172A;
    --sp-muted: #475569;
    --sp-border: #E2E8F0;
    --sp-shadow: 0 4px 14px rgba(15, 23, 42, .05);
}

/* Application shell */
.stApp { background: radial-gradient(circle at 8% 4%, rgba(224,231,255,.8), transparent 31%), radial-gradient(circle at 92% 12%, rgba(243,232,255,.78), transparent 30%), linear-gradient(135deg, #EEF2FF 0%, #F8FAFC 48%, #F3E8FF 100%); color: var(--sp-text); }
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; }
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp select { font-family: Inter, "Segoe UI", sans-serif; }

/* Page headers */
.sp-kicker { color: var(--sp-primary); font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
.sp-page-title { color: var(--sp-text); font-size: clamp(2rem, 4vw, 3.15rem); line-height: 1.08; font-weight: 700; letter-spacing: -.045em; margin: .55rem 0 .8rem; }
.sp-page-description { color: var(--sp-muted); font-size: 1rem; line-height: 1.7; margin-bottom: 2rem; max-width: 48rem; }
.sp-dashboard-head { align-items: end; display: flex; justify-content: space-between; margin: .15rem 0 1rem; }
.sp-dashboard-head .sp-page-title { font-size: clamp(1.8rem, 3vw, 2.45rem); margin: .25rem 0 .35rem; }
.sp-dashboard-head .sp-page-description { font-size: .88rem; line-height: 1.45; margin: 0; max-width: 38rem; }
.sp-section-heading { align-items: end; display: flex; justify-content: space-between; margin: 1.35rem 0 .7rem; }
.sp-section-heading h3 { color: var(--sp-text); font-size: 1.1rem; letter-spacing: -.02em; margin: 0; }
.sp-section-heading span { color: var(--sp-muted); font-size: .78rem; }
.sp-filter-shell { background: rgba(255,255,255,.72); border: 1px solid var(--sp-border); border-radius: .85rem; box-shadow: var(--sp-shadow); padding: .7rem .85rem .2rem; }
.sp-chart-shell { background: var(--sp-surface); border: 1px solid var(--sp-border); border-radius: .85rem; box-shadow: var(--sp-shadow); padding: .85rem .95rem .35rem; }
.sp-chart-title { color: var(--sp-text); font-size: .96rem; font-weight: 700; margin: 0 0 .25rem; }
.sp-chart-subtitle { color: var(--sp-muted); font-size: .75rem; margin-bottom: .25rem; }
.sp-kpi-card { background: var(--sp-surface); border: 1px solid var(--sp-border); border-radius: .85rem; box-shadow: var(--sp-shadow); min-height: 7.5rem; padding: 1rem 1.05rem; }
.sp-kpi-card .sp-card-value { font-size: clamp(1.25rem, 1.8vw, 1.75rem); margin-top: .65rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Light sidebar and navigation */
[data-testid="stSidebar"] { background: linear-gradient(180deg, rgba(255,255,255,.78), rgba(238,242,255,.64)); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border-right: 1px solid rgba(148,163,184,.25); box-shadow: 8px 0 32px rgba(15,23,42,.04); }
[data-testid="stSidebar"] > div:first-child { padding: .85rem .75rem .65rem; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: var(--sp-muted); }
.sp-brand { display: flex; align-items: center; gap: .55rem; margin: .05rem .25rem .8rem; }
.sp-mark { width: 2.1rem; height: 2.1rem; border-radius: .7rem; display: grid; place-items: center; color: white; font-weight: 700; background: linear-gradient(135deg, var(--sp-primary), var(--sp-secondary)); box-shadow: 0 6px 14px rgba(115, 103, 240, .25); }
.sp-brand-name { color: var(--sp-text); font-size: 1.12rem; font-weight: 700; letter-spacing: -.02em; }
.sp-nav-section { color: var(--sp-muted); font-size: .62rem; font-weight: 700; letter-spacing: .12em; margin: .8rem .4rem .3rem; text-transform: uppercase; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] { border-radius: .55rem; color: var(--sp-text); margin: .12rem 0; min-height: 2.25rem; overflow: hidden; padding: .48rem .6rem; text-overflow: ellipsis; transition: background .15s ease, color .15s ease; white-space: nowrap; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover { background: #F1EFFF; color: var(--sp-primary); }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] { background: #F0EEFF; color: var(--sp-primary); font-weight: 700; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] svg { height: 1rem; width: 1rem; }
.sp-nav-disabled { align-items: center; border-radius: .55rem; color: #C7C5CE; display: flex; font-size: .9rem; gap: .65rem; margin: .18rem 0; min-height: 2.55rem; padding: .62rem .7rem; }
.sp-nav-disabled small { color: var(--sp-muted); font-size: .65rem; margin-left: auto; }

/* Cards and empty states */
.sp-card, .sp-kpi-card { background: rgba(255,255,255,.72); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid rgba(255,255,255,.8); border-radius: 14px; box-shadow: 0 8px 32px rgba(15,23,42,.06), inset 0 1px 0 rgba(255,255,255,.85); min-height: 8.5rem; padding: 1.2rem 1.25rem; transition: transform .2s ease, box-shadow .2s ease; }
.sp-card:hover, .sp-kpi-card:hover { box-shadow: 0 12px 36px rgba(79,70,229,.12), inset 0 1px 0 rgba(255,255,255,.9); transform: translateY(-2px); }
.sp-card-top { align-items: center; display: flex; gap: .65rem; }
.sp-card-icon { align-items: center; background: #F0EEFF; border-radius: .55rem; color: var(--sp-primary); display: flex; font-size: .95rem; height: 2rem; justify-content: center; width: 2rem; }
.sp-card-icon--success { background: #EAFBF1; color: var(--sp-success); }
.sp-card-icon--warning { background: #FFF3E7; color: var(--sp-warning); }
.sp-card-label { color: var(--sp-muted); display: block; font-size: .7rem; font-weight: 600; letter-spacing: .06em; overflow: hidden; text-overflow: ellipsis; text-transform: uppercase; white-space: nowrap; }
.sp-card-value { color: #0F172A; font-size: 1.35rem; font-weight: 700; line-height: 1.25; margin-top: .75rem; }
.sp-empty { background: var(--sp-surface); border: 1px dashed #DCD8F6; border-radius: .85rem; box-shadow: var(--sp-shadow); padding: 4rem 1rem; text-align: center; }
.sp-empty-icon { color: var(--sp-primary); font-size: 2rem; }
.sp-empty h3 { color: var(--sp-text); margin: .8rem 0 .45rem; }
.sp-empty p { color: var(--sp-muted); line-height: 1.6; margin: 0 auto; max-width: 34rem; }

/* Streamlit controls, alerts, metrics, and tables */
.stApp [data-testid="stMetric"] { background: rgba(255,255,255,.65); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid rgba(255,255,255,.8); border-radius: 14px; box-shadow: 0 8px 32px rgba(15,23,42,.06); padding: 1rem; }
.stApp [data-testid="stMetricLabel"] { color: var(--sp-muted); }
.stApp [data-testid="stMetricValue"] { color: var(--sp-text); }
.stApp [data-testid="stFileUploader"] section, .stApp [data-testid="stTextInput"] input, .stApp [data-testid="stDateInput"] input, .stApp [data-testid="stSelectbox"] div[data-baseweb="select"] > div { background: rgba(255,255,255,.65); border-color: rgba(148,163,184,.25); color: #0F172A; }
.stApp [data-testid="stButton"] button { background: var(--sp-primary); border: 1px solid var(--sp-primary); border-radius: .5rem; color: white; font-weight: 600; }
.stApp [data-testid="stButton"] button:hover { background: #6256DD; border-color: #6256DD; }
.stApp [data-testid="stAlert"] { background: var(--sp-surface); border: 1px solid var(--sp-border); border-radius: .65rem; box-shadow: none; }
.stApp [data-testid="stDataFrame"] { border: 1px solid var(--sp-border); border-radius: .65rem; }
.stApp hr { border-color: var(--sp-border); }

/* Compact BI viewport and bordered bento tiles */
[data-testid="stAppViewContainer"] .block-container { max-width: 100%; padding-top: .65rem; padding-bottom: .65rem; }
header[data-testid="stHeader"] { background: transparent !important; display: block !important; height: 2.25rem; }
[data-testid="stDeployButton"], .stDeployButton { display: none !important; }
[data-testid="stSidebarNav"] > ul > li:first-child { display: none; }
[data-testid="stSidebarNav"] { display: none !important; }
[data-testid="stSidebar"] { display: block !important; visibility: visible !important; }
[data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"] { display: flex !important; visibility: visible !important; opacity: 1 !important; pointer-events: auto !important; }
[data-testid="stVerticalBlockBorderWrapper"] { background: rgba(255,255,255,.72); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid rgba(148,163,184,.25); border-radius: 14px; box-shadow: 0 8px 32px rgba(15,23,42,.06); padding: 8px 10px; }
.sp-bi-title { color: #0F172A; font-size: 14px; font-weight: 600; text-align: center; margin: 0 0 .35rem; }
.sp-bi-subtitle { color: #475569; font-size: 11px; text-align: center; margin: 0 0 .35rem; }
.sp-kpi-strip { padding: 4px 2px; }
.sp-kpi-strip .sp-kpi-card { box-shadow: none; min-height: 0; padding: 12px 14px; text-align: center; }
.sp-kpi-strip .sp-card-top { display: block; }
.sp-kpi-strip .sp-card-icon { margin: 0 auto .4rem; }
.sp-kpi-strip .sp-card-label { font-size: .7rem; letter-spacing: .06em; }
.sp-kpi-strip .sp-card-value { font-size: clamp(1.25rem, 1.8vw, 1.75rem); font-weight: 700; line-height: 1.05; margin-top: .45rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sp-kpi-strip .sp-kpi-note { color: #64748B; font-size: 10px; margin-top: .3rem; }
.sp-kpi-card { min-width: 0; padding: 12px 14px; text-align: center; border-color: #E2E8F0; }
.sp-kpi-card .sp-card-icon { margin: 0 auto .35rem; }
.sp-kpi-card .sp-card-top { display: block; }
.sp-kpi-card .sp-card-label { font-size: clamp(.58rem, .65vw, .7rem); letter-spacing: .04em; overflow: visible; text-overflow: clip; }
.sp-kpi-card .sp-card-value { overflow: visible; text-overflow: clip; white-space: nowrap; }
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stWidgetLabel"] label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stApp input, .stApp [data-baseweb="select"] { white-space: nowrap; }
.stApp [data-testid="stDateInput"] input { font-size: .76rem; }
.stApp [data-testid="stMetricLabel"] { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>
"""


def apply_styles() -> None:
    """Inject the shared ShopPulse light design system."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def style_plotly_figure(figure, height: int | None = None):
    """Apply the shared light chart treatment to a Plotly figure."""
    figure.update_layout(
        template="plotly_white",
        font={"family": 'Inter, "Segoe UI", sans-serif', "color": "#0F172A"},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=CHART_PALETTE,
        legend={"bgcolor": "rgba(255,255,255,0)", "font": {"color": "#475569"}},
        margin={"l": 15, "r": 15, "t": 35, "b": 25},
    )
    if height is not None:
        figure.update_layout(height=height)
    figure.update_xaxes(showgrid=False, zeroline=False, linecolor="#E2E8F0", title_font={"color": "#475569"})
    figure.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,.18)", zeroline=False, linecolor="#E2E8F0", title_font={"color": "#475569"})
    return figure


def render_sidebar() -> None:
    """Render the consistent ShopPulse sidebar and navigation groups."""
    with st.sidebar:
        st.markdown('<div class="sp-brand"><div class="sp-mark">◉</div><div class="sp-brand-name">ShopPulse</div></div>', unsafe_allow_html=True)
        st.caption("E-commerce intelligence workspace")

        st.markdown('<div class="sp-nav-section">Overview</div>', unsafe_allow_html=True)
        st.page_link("app.py", label="Dashboard", icon="🏠")

        st.markdown('<div class="sp-nav-section">Analytics</div>', unsafe_allow_html=True)
        st.page_link("pages/4_Sales_Analytics.py", label="Sales Analytics", icon="📈")
        st.page_link("pages/2_Product_Analytics.py", label="Product Analytics", icon="📦")
        st.page_link("pages/3_Customer_Analytics.py", label="Customer Analytics", icon="👥")
        st.page_link("pages/5_Business_Insights.py", label="Business Insights", icon="💡")

        st.markdown('<div class="sp-nav-section">Tools</div>', unsafe_allow_html=True)
        st.markdown('<div class="sp-nav-disabled">🏷️ <span>Discount Analysis</span><small>soon</small></div>', unsafe_allow_html=True)
        st.page_link("pages/6_Reports.py", label="Reports", icon="📄")
        st.page_link("pages/1_Upload_Data.py", label="Upload Data", icon="📤")

        st.divider()
        st.caption("LOCAL WORKSPACE")
        if st.session_state.get("shoppulse_dataset") is not None:
            filename = st.session_state.get("shoppulse_dataset_filename", "dataset")
            st.success(f"Loaded: {filename}", icon="✅")
        else:
            st.info("No dataset loaded", icon="💡")


def render_page_header(kicker: str, title: str, description: str) -> None:
    """Render a consistent page header."""
    st.markdown(f'<div class="sp-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sp-page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sp-page-description">{description}</div>', unsafe_allow_html=True)


def render_empty_state(title: str, message: str) -> None:
    """Render a consistent no-data state."""
    st.markdown(f'<div class="sp-empty"><div class="sp-empty-icon">◌</div><h3>{title}</h3><p>{message}</p></div>', unsafe_allow_html=True)
