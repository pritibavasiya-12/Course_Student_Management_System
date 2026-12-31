import streamlit as st


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        /* Light main canvas */
        .stApp {
            background-color: #F1F5F9;
            color: #0F172A;
        }

        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1280px;
        }

        /* Hide default Streamlit footer, menu, and "Press Enter to submit form" hints */
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        div[data-testid="InputInstructions"] {
            display: none !important;
        }
        header[data-testid="stHeader"] {
            background: rgba(241, 245, 249, 0.85);
            backdrop-filter: blur(8px);
        }

        /* Dark slate sidebar (Dark + Light combined theme) */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
            border-right: 1px solid #334155;
        }

        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }

        section[data-testid="stSidebar"] .stButton > button {
            width: 100%;
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 10px;
            padding: 0.72rem 1rem;
            font-weight: 600;
            font-size: 1.04rem;
            border: 1px solid transparent;
            transition: all 0.18s ease;
            margin-bottom: 0.25rem;
        }

        /* Inactive nav button */
        section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background-color: rgba(255, 255, 255, 0.04);
            color: #CBD5E1;
            border-color: rgba(148, 163, 184, 0.08);
        }

        section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background-color: rgba(255, 255, 255, 0.12);
            color: #FFFFFF;
            border-color: rgba(148, 163, 184, 0.22);
        }

        /* Active nav button */
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #2563EB 0%, #3B82F6 100%);
            color: #FFFFFF !important;
            border: none;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
        }

        section[data-testid="stSidebar"] .stButton > button[kind="primary"] * {
            color: #FFFFFF !important;
        }

        section[data-testid="stSidebar"] .stButton > button p {
            width: 100%;
            text-align: left !important;
            margin: 0;
        }

        /* Sidebar brand block */
        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.25rem 0.25rem 1rem 0.25rem;
            border-bottom: 1px solid rgba(148, 163, 184, 0.2);
            margin-bottom: 1rem;
        }
        .sidebar-logo {
            width: 40px;
            height: 40px;
            border-radius: 11px;
            background: linear-gradient(135deg, #3B82F6 0%, #6366F1 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            color: #FFFFFF !important;
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.35);
        }
        .sidebar-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.2;
        }
        .sidebar-sub {
            font-size: 0.75rem;
            color: #94A3B8 !important;
        }
        .sidebar-section-label {
            font-size: 0.69rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            color: #64748B !important;
            margin: 0.75rem 0 0.45rem 0.35rem;
        }
        .api-status-card {
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 12px;
            padding: 0.8rem 0.9rem;
            margin-top: 1.35rem;
            font-size: 0.8rem;
            color: #E2E8F0;
        }
        .status-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 6px;
        }
        .dot-online { background-color: #22C55E; box-shadow: 0 0 8px #22C55E; }
        .dot-offline { background-color: #EF4444; box-shadow: 0 0 8px #EF4444; }

        .swagger-link {
            display: block;
            margin-top: 0.65rem;
            text-align: center;
            padding: 0.5rem 0.75rem;
            border-radius: 8px;
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(148, 163, 184, 0.28);
            color: #F8FAFC !important;
            text-decoration: none;
            font-size: 0.82rem;
            font-weight: 500;
            transition: all 0.15s ease;
        }
        .swagger-link:hover {
            background: #2563EB;
            border-color: #3B82F6;
            color: #FFFFFF !important;
        }

        /* Dark-accent Page Header Banner on Light Canvas */
        .page-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 65%, #1E3A8A 100%);
            border: 1px solid #334155;
            border-radius: 14px;
            padding: 1.3rem 1.55rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12);
        }
        .page-header h1 {
            margin: 0;
            font-size: 1.5rem;
            font-weight: 700;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }
        .page-header p {
            margin: 0.35rem 0 0 0;
            font-size: 0.9rem;
            color: #CBD5E1;
        }

        /* Light KPI Cards with Crisp Contrast */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 3px solid #2563EB;
            border-radius: 14px;
            padding: 1.05rem 1.2rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
            height: 100%;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08);
        }
        .kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.5rem;
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .kpi-icon {
            width: 34px;
            height: 34px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.05rem;
        }
        .kpi-value {
            font-size: 1.75rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.15;
            word-break: break-word;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
            margin-top: 0.3rem;
        }

        /* Elevated Light Cards / Forms */
        div[data-testid="stForm"],
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0 !important;
            border-radius: 14px !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }

        div[data-testid="stExpander"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            overflow: hidden;
        }

        /* Primary & Secondary Main Buttons */
        .stApp .main .stButton > button,
        .stApp .main .stFormSubmitButton > button {
            border-radius: 10px;
            font-weight: 600;
            padding: 0.5rem 1.05rem;
            transition: all 0.15s ease;
        }

        /* Clean Segmented Tabs */
        div[data-baseweb="tab-list"] {
            gap: 0.35rem;
            background: #E2E8F0;
            padding: 0.3rem;
            border-radius: 12px;
            width: fit-content;
        }
        button[data-baseweb="tab"] {
            border-radius: 9px !important;
            padding: 0.45rem 1rem !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            color: #334155 !important;
            border: none !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: #0F172A !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.18);
        }

        /* Subheading crispness */
        .stApp .main h2, .stApp .main h3 {
            color: #0F172A;
            letter-spacing: -0.01em;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str = "", icon: str = "") -> None:
    prefix = f"{icon}  " if icon else ""
    subtitle_html = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div class="page-header">
            <h1>{prefix}{title}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str | int,
    sub: str,
    icon: str,
    bg_color: str = "#EFF6FF",
) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-top">
                <span class="kpi-label">{label}</span>
                <span class="kpi-icon" style="background: {bg_color};">{icon}</span>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_file_size(num_bytes: int | float) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.2f} GB"
