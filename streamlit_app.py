import streamlit as st

from web import api
from web.config import API_BASE_URL
from web.styles import inject_custom_css
from web.views import (
    auth as auth_view,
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

ALL_PAGES = {
    "Categories": categories.render,
    "Courses": courses.render,
    "Students": students.render,
    "Enrollments": enrollments.render,
    "Materials": materials.render,
    "Progress": progress.render,
}

ROLE_PAGES = {
    "admin": ["Categories", "Courses", "Students", "Enrollments", "Materials", "Progress"],
    "user": ["Courses", "Materials", "Progress"],
}

if st.session_state.get("auth_token") and not st.session_state.get("auth_user"):
    ok_me, user_data = api.get_current_user()
    if ok_me:
        st.session_state["auth_user"] = user_data
    else:
        st.session_state.pop("auth_token", None)

current_user = st.session_state.get("auth_user")

if not current_user or not st.session_state.get("auth_token"):
    if "auth_portal" not in st.session_state:
        st.session_state["auth_portal"] = "Student Panel"
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-logo">🎓</div>
                <div>
                    <div class="sidebar-title">CourseHub</div>
                    <div class="sidebar-sub">Select Panel</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for portal_name in ("Student Panel", "Admin Panel"):
            is_selected = st.session_state["auth_portal"] == portal_name
            if st.button(
                portal_name,
                key=f"portal_{portal_name}",
                type="primary" if is_selected else "secondary",
                use_container_width=True,
            ):
                st.session_state["auth_portal"] = portal_name
                st.rerun()

        api_online = api.check_health()
        dot_class = "dot-online" if api_online else "dot-offline"
        status_text = "API Online" if api_online else "API Offline"
        st.markdown(
            f"""
            <div class="api-status-card">
                <span class="status-dot {dot_class}"></span><strong>{status_text}</strong>
                <div style="color:#94A3B8; margin-top:4px; font-size:0.74rem; word-break:break-all;">{API_BASE_URL}</div>
                <a class="swagger-link" href="{API_BASE_URL}/docs" target="_blank">Open Swagger Docs</a>
            </div>
            """,
            unsafe_allow_html=True,
        )
    auth_view.render()
    st.stop()

role = current_user["role"]
allowed_pages = ROLE_PAGES.get(role, ["Courses"])

if "active_page" not in st.session_state or st.session_state["active_page"] not in allowed_pages:
    st.session_state["active_page"] = allowed_pages[0]

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-brand">
            <div class="sidebar-logo">🎓</div>
            <div>
                <div class="sidebar-title">CourseHub</div>
                <div class="sidebar-sub">{current_user['name']} ({role.upper()})</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for page_name in allowed_pages:
        is_active = st.session_state["active_page"] == page_name
        if st.button(
            page_name,
            key=f"nav_{page_name}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state["active_page"] = page_name
            st.rerun()

    st.write("")
    if st.button("Sign Out", key="logout_btn", type="secondary", use_container_width=True):
        st.session_state.pop("auth_token", None)
        st.session_state.pop("auth_user", None)
        st.session_state.pop("active_page", None)
        st.rerun()

    api_online = api.check_health()
    dot_class = "dot-online" if api_online else "dot-offline"
    status_text = "API Online" if api_online else "API Offline"
    st.markdown(
        f"""
        <div class="api-status-card">
            <span class="status-dot {dot_class}"></span><strong>{status_text}</strong>
            <div style="color:#94A3B8; margin-top:4px; font-size:0.74rem; word-break:break-all;">{API_BASE_URL}</div>
            <a class="swagger-link" href="{API_BASE_URL}/docs" target="_blank">Open Swagger Docs</a>
        </div>
        """,
        unsafe_allow_html=True,
    )

ALL_PAGES[st.session_state["active_page"]]()
