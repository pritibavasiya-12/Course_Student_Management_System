import streamlit as st

from web import api
from web.styles import render_page_header


def render():
    portal = st.session_state.get("auth_portal", "Student Panel")

    if portal == "Admin Panel":
        render_page_header(
            "Admin Panel — Sign In",
            "Admin accounts are managed privately via CLI (python -m app.create_admin).",
        )
        _, center_col, _ = st.columns([1, 2, 1])
        with center_col:
            with st.form("admin_login_form"):
                email = st.text_input("Admin Email", placeholder="admin@example.com")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In as Admin", type="primary", use_container_width=True):
                    if not email.strip() or not password:
                        st.error("Please enter both email and password.")
                    else:
                        ok, res = api.login(email.strip(), password)
                        if not ok:
                            st.error(res)
                        elif res["user"]["role"] != "admin":
                            st.error(
                                "This account is not an Admin account. Please use the Student Panel."
                            )
                        else:
                            st.session_state["auth_token"] = res["access_token"]
                            st.session_state["auth_user"] = res["user"]
                            st.session_state.pop("active_page", None)
                            st.rerun()
        return

    # Student Panel (Login + public Registration without any role dropdown)
    render_page_header(
        "Student Panel",
        "Sign in or register a student account to browse courses, access materials, and track progress.",
    )

    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        tab_login, tab_register = st.tabs(["Login", "Register"])

        with tab_login:
            with st.form("student_login_form"):
                email = st.text_input("Email", placeholder="student@example.com")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", type="primary", use_container_width=True):
                    if not email.strip() or not password:
                        st.error("Please enter both email and password.")
                    else:
                        ok, res = api.login(email.strip(), password)
                        if not ok:
                            st.error(res)
                        elif res["user"]["role"] != "user":
                            st.error(
                                "This is an Admin account. Please switch to the Admin Panel in the sidebar."
                            )
                        else:
                            st.session_state["auth_token"] = res["access_token"]
                            st.session_state["auth_user"] = res["user"]
                            st.session_state.pop("active_page", None)
                            st.rerun()

        with tab_register:
            with st.form("student_register_form"):
                name = st.text_input("Full Name", placeholder="Your Name")
                email = st.text_input("Email", placeholder="student@example.com")
                password = st.text_input("Password (min 6 characters)", type="password")
                phone = st.text_input("Phone Number (optional)", placeholder="9876543210")
                address = st.text_input("Address (optional)")
                if st.form_submit_button("Create Student Account", type="primary", use_container_width=True):
                    if not name.strip() or not email.strip() or len(password) < 6:
                        st.error(
                            "Name, valid email, and password (at least 6 characters) are required."
                        )
                    else:
                        payload = {
                            "name": name.strip(),
                            "email": email.strip(),
                            "password": password,
                            "phone": phone.strip() or None,
                            "address": address.strip() or None,
                        }
                        ok, res = api.register(payload)
                        if ok:
                            st.session_state["auth_token"] = res["access_token"]
                            st.session_state["auth_user"] = res["user"]
                            st.session_state.pop("active_page", None)
                            st.success(f"Welcome, {res['user']['name']}!")
                            st.rerun()
                        else:
                            st.error(res)
