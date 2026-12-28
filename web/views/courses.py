import streamlit as st

from web import api
from web.styles import render_kpi_card, render_page_header


def render():
    render_page_header(
        "Course Management",
        "Create courses, assign categories, update details, and control availability.",
        icon="📚",
    )

    ok_cat, categories = api.get_data("/categories")
    if not ok_cat:
        st.error(categories)
        return

    cat_options = {f"{c['id']} - {c['name']}": c["id"] for c in categories}

    with st.expander("➕ Add New Course", expanded=False):
        if not cat_options:
            st.warning("Create a category first in the Categories page.")
        else:
            with st.form("create_course_form", clear_on_submit=True):
                col_a, col_b = st.columns([2, 1])
                with col_a:
                    title = st.text_input("Course Title", placeholder="e.g., FastAPI Fundamentals")
                with col_b:
                    duration_weeks = st.number_input(
                        "Duration (weeks)", min_value=1, max_value=520, value=6
                    )
                category_label = st.selectbox("Category", list(cat_options.keys()))
                description = st.text_area("Description", height=90)
                if st.form_submit_button("Create Course", type="primary"):
                    ok_c, res = api.post_data(
                        "/courses",
                        {
                            "title": title,
                            "description": description,
                            "duration_weeks": int(duration_weeks),
                            "category_id": cat_options[category_label],
                        },
                    )
                    if ok_c:
                        st.success(f"Created course '{res['title']}' (ID: {res['id']})")
                        st.rerun()
                    else:
                        st.error(res)

    st.write("")
    with st.container(border=True):
        f1, f2 = st.columns(2)
        with f1:
            status_filter = st.selectbox("Filter by Status", ["All", "Active", "Inactive"])
        with f2:
            cat_filter_choices = {"All": None, **cat_options}
            cat_filter_label = st.selectbox(
                "Filter by Category", list(cat_filter_choices.keys())
            )

        params = {}
        if status_filter == "Active":
            params["is_active"] = "true"
        elif status_filter == "Inactive":
            params["is_active"] = "false"
        if cat_filter_choices[cat_filter_label] is not None:
            params["category_id"] = cat_filter_choices[cat_filter_label]

        ok, courses = api.get_data("/courses", params=params)
        if not ok:
            st.error(courses)
            return

        active_count = sum(1 for c in courses if c["is_active"])
        m1, m2 = st.columns(2)
        with m1:
            render_kpi_card("Matching Courses", len(courses), "Current filter view", "📚", "#EFF6FF")
        with m2:
            render_kpi_card("Active Courses", active_count, "Open for enrollment", "✅", "#ECFDF5")

        st.write("")
        st.subheader("Course Catalog")
        if not courses:
            st.info("No courses found. Add one using the form above.")
            return

        rows = [
            {
                "id": c["id"],
                "title": c["title"],
                "category": c["category"]["name"] if c.get("category") else c["category_id"],
                "duration_weeks": c["duration_weeks"],
                "status": "Active" if c["is_active"] else "Inactive",
                "description": c["description"],
            }
            for c in courses
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.subheader("Update Course, Toggle Status or Delete")
        course_map = {f"{c['id']} - {c['title']}": c for c in courses}
        selected = course_map[st.selectbox("Select Course", list(course_map.keys()))]

        col1, col2 = st.columns([3, 1])
        with col1:
            with st.form("update_course_form"):
                new_title = st.text_input("Title", value=selected["title"])
                new_desc = st.text_area("Description", value=selected["description"], height=80)
                c_left, c_right = st.columns(2)
                with c_left:
                    new_duration = st.number_input(
                        "Duration (weeks)",
                        min_value=1,
                        max_value=520,
                        value=int(selected["duration_weeks"]),
                    )
                with c_right:
                    cat_keys = list(cat_options.keys())
                    default_idx = next(
                        (
                            i
                            for i, k in enumerate(cat_keys)
                            if cat_options[k] == selected["category_id"]
                        ),
                        0,
                    )
                    new_cat_label = st.selectbox("Category", cat_keys, index=default_idx)
                if st.form_submit_button("Save Changes", type="primary"):
                    ok_u, res = api.put_data(
                        f"/courses/{selected['id']}",
                        {
                            "title": new_title,
                            "description": new_desc,
                            "duration_weeks": int(new_duration),
                            "category_id": cat_options[new_cat_label],
                        },
                    )
                    if ok_u:
                        st.success("Course updated successfully.")
                        st.rerun()
                    else:
                        st.error(res)
        with col2:
            st.write("")
            st.write("")
            if selected["is_active"]:
                st.success("Currently Active")
                if st.button("⏸️ Deactivate", use_container_width=True):
                    ok_t, res = api.patch_data(f"/courses/{selected['id']}/deactivate")
                    if ok_t:
                        st.success("Course deactivated.")
                        st.rerun()
                    else:
                        st.error(res)
            else:
                st.warning("Currently Inactive")
                if st.button("▶️ Activate", use_container_width=True, type="primary"):
                    ok_t, res = api.patch_data(f"/courses/{selected['id']}/activate")
                    if ok_t:
                        st.success("Course activated.")
                        st.rerun()
                    else:
                        st.error(res)

            st.write("")
            if st.button("🗑️ Delete Course", use_container_width=True):
                ok_d, res_d = api.delete_data(f"/courses/{selected['id']}")
                if ok_d:
                    st.success("Course deleted.")
                    st.rerun()
                else:
                    st.error(res_d)
