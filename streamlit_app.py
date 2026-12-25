import streamlit as st

from web import api
from web.config import API_BASE_URL
from web.styles import inject_custom_css
from web.views import (
    categories,
    courses,
    enrollments,
    materials,
    progress,
    students,
)

st.set_page_config(
    page_title="Course & Student Management",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()

NAV_ITEMS = [
    ("Categories", "🗂️", categories.render),
    ("Courses", "📚", courses.render),
    ("Students", "🎓", students.render),
    ("Enrollments", "📝", enrollments.render),
    ("Materials", "📁", materials.render),
    ("Progress", "📈", progress.render),
]

if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Categories"

valid_names = [name for name, _, _ in NAV_ITEMS]
if st.session_state["active_page"] not in valid_names:
    st.session_state["active_page"] = "Categories"

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-logo">🎓</div>
            <div>
                <div class="sidebar-title">CourseHub</div>
                <div class="sidebar-sub">Management Suite</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for page_name, _icon, _ in NAV_ITEMS:
        is_active = st.session_state["active_page"] == page_name
        if st.button(
            page_name,
            key=f"nav_{page_name}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state["active_page"] = page_name
            st.rerun()

    api_online = api.check_health()
    dot_class = "dot-online" if api_online else "dot-offline"
    status_text = "API Online" if api_online else "API Offline"
    st.markdown(
        f"""
        <div class="api-status-card">
            <span class="status-dot {dot_class}"></span><strong>{status_text}</strong>
            <div style="color:#94A3B8; margin-top:4px; font-size:0.74rem; word-break:break-all;">{API_BASE_URL}</div>
            <a class="swagger-link" href="{API_BASE_URL}/docs" target="_blank">🔗 Open Swagger Docs</a>
        </div>
        """,
        unsafe_allow_html=True,
    )

for page_name, _, render_fn in NAV_ITEMS:
    if page_name == st.session_state["active_page"]:
        render_fn()
        break
