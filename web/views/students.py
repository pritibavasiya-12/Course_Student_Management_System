from datetime import date

import streamlit as st

from web import api
from web.styles import render_kpi_card, render_page_header

DOB_MIN = date(1950, 1, 1)
DOB_DEFAULT = date(2000, 1, 1)


def render():
    render_page_header(
        "Student Management",
        "Register students, view profiles, update contact details, and manage active status.",
        icon="🎓",
    )

    with st.expander("➕ Register New Student", expanded=False):
        with st.form("create_student_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full Name")
                email = st.text_input("Email")
            with c2:
                phone = st.text_input("Phone Number")
                dob = st.date_input(
                    "Date of Birth (1950 – Today)",
                    value=DOB_DEFAULT,
                    min_value=DOB_MIN,
                    max_value=date.today(),
                    format="YYYY-MM-DD",
                )
            address = st.text_area("Address (optional)", height=70)
            if st.form_submit_button("Register Student", type="primary"):
                payload = {
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "address": address or None,
                    "date_of_birth": dob.isoformat() if isinstance(dob, date) else None,
                }
                ok_c, res = api.post_data("/students", payload)
                if ok_c:
                    st.success(f"Registered student '{res['name']}' (ID: {res['id']})")
                    st.rerun()
                else:
                    st.error(res)

    st.write("")
    with st.container(border=True):
        f1, f2, f3 = st.columns([2, 1, 1])
        with f1:
            status_filter = st.selectbox("Filter by Status", ["All", "Active", "Inactive"])
        with f2:
            page_size = st.selectbox("Page Size", [10, 25, 50, 100], index=1)
        with f3:
            page = st.number_input("Page", min_value=1, value=1, step=1)

        params = {"limit": int(page_size), "offset": (int(page) - 1) * int(page_size)}
        if status_filter == "Active":
            params["is_active"] = "true"
        elif status_filter == "Inactive":
            params["is_active"] = "false"

        ok, students = api.get_data("/students", params=params)
        if not ok:
            st.error(students)
            return

        active_count = sum(1 for s in students if s["is_active"])
        m1, m2 = st.columns(2)
        with m1:
            render_kpi_card("Students on Page", len(students), f"Page {int(page)}", "🎓", "#EFF6FF")
        with m2:
            render_kpi_card("Active on Page", active_count, "Eligible to enroll", "✅", "#ECFDF5")

        st.write("")
        st.subheader("Student Directory")
        if not students:
            st.info("No students found on this page.")
            return

        st.dataframe(students, use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.subheader("Update Student Profile")
        student_map = {f"{s['id']} - {s['name']} ({s['email']})": s for s in students}
        selected = student_map[st.selectbox("Select Student", list(student_map.keys()))]

        col1, col2 = st.columns([3, 1])
        with col1:
            with st.form("update_student_form"):
                c1, c2 = st.columns(2)
                with c1:
                    new_name = st.text_input("Full Name", value=selected["name"])
                    new_email = st.text_input("Email", value=selected["email"])
                with c2:
                    new_phone = st.text_input("Phone Number", value=selected["phone"])
                    existing_dob = (
                        date.fromisoformat(selected["date_of_birth"])
                        if selected.get("date_of_birth")
                        else DOB_DEFAULT
                    )
                    new_dob = st.date_input(
                        "Date of Birth (1950 – Today)",
                        value=existing_dob,
                        min_value=DOB_MIN,
                        max_value=date.today(),
                        format="YYYY-MM-DD",
                    )
                new_address = st.text_area(
                    "Address", value=selected.get("address") or "", height=70
                )
                if st.form_submit_button("Save Profile", type="primary"):
                    ok_u, res = api.put_data(
                        f"/students/{selected['id']}",
                        {
                            "name": new_name,
                            "email": new_email,
                            "phone": new_phone,
                            "address": new_address or None,
                            "date_of_birth": new_dob.isoformat()
                            if isinstance(new_dob, date)
                            else None,
                        },
                    )
                    if ok_u:
                        st.success("Student profile updated.")
                        st.rerun()
                    else:
                        st.error(res)
        with col2:
            st.write("")
            st.write("")
            if selected["is_active"]:
                st.success("Currently Active")
                if st.button("⏸️ Deactivate", use_container_width=True):
                    ok_t, res = api.patch_data(f"/students/{selected['id']}/deactivate")
                    if ok_t:
                        st.success("Student deactivated.")
                        st.rerun()
                    else:
                        st.error(res)
            else:
                st.warning("Currently Inactive")
                if st.button("▶️ Activate", use_container_width=True, type="primary"):
                    ok_t, res = api.patch_data(f"/students/{selected['id']}/activate")
                    if ok_t:
                        st.success("Student activated.")
                        st.rerun()
                    else:
                        st.error(res)

            st.write("")
            if st.button("🗑️ Delete Student", use_container_width=True):
                ok_d, res_d = api.delete_data(f"/students/{selected['id']}")
                if ok_d:
                    st.success("Student deleted.")
                    st.rerun()
                else:
                    st.error(res_d)
