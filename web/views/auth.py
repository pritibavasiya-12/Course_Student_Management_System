import streamlit as st

from web import api
from web.styles import render_page_header


def render():
    render_page_header("CourseHub Authentication")

    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        tab_login, tab_register = st.tabs(["Login", "Register"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", type="primary", use_container_width=True):
                    if not email.strip() or not password:
                        st.error("Please enter both email and password.")
                    else:
                        ok, res = api.login(email.strip(), password)
                        if ok:
                            st.session_state["auth_token"] = res["access_token"]
                            st.session_state["auth_user"] = res["user"]
                            st.session_state.pop("active_page", None)
                            st.rerun()
                        else:
                            st.error(res)

        with tab_register:
            with st.form("register_form"):
                name = st.text_input("Full Name", placeholder="Your Name")
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password (min 6 characters)", type="password")
                role = st.selectbox(
                    "Role",
                    ["user", "admin"],
                    format_func=lambda r: (
                        "Admin (Manage all modules)"
                        if r == "admin"
                        else "User (View courses, enroll, access materials & progress)"
                    ),
                )
                phone = st.text_input(
                    "Phone Number (optional, for student profile)",
                    placeholder="9876543210",
                )
                address = st.text_input("Address (optional)")
                if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                    if not name.strip() or not email.strip() or len(password) < 6:
                        st.error("Name, valid email, and password (at least 6 characters) are required.")
                    else:
                        payload = {
                            "name": name.strip(),
                            "email": email.strip(),
                            "password": password,
                            "role": role,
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
