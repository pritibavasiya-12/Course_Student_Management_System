import streamlit as st

from web import api
from web.styles import render_kpi_card, render_page_header


def render():
    render_page_header(
        "Course Category Management",
        "Create, organize, and manage course categories.",
        icon="🗂️",
    )

    ok, categories = api.get_data("/categories")
    if not ok:
        st.error(categories)
        return

    c1, c2 = st.columns([1, 3])
    with c1:
        render_kpi_card(
            "Total Categories",
            len(categories),
            "Available for courses",
            "🗂️",
            "#EEF2FF",
        )
    with c2:
        with st.expander("➕ Add New Category", expanded=not categories):
            with st.form("create_category_form", clear_on_submit=True):
                name = st.text_input("Category Name", placeholder="e.g., Python, Web Development, AI/ML")
                description = st.text_area("Description (optional)", height=80)
                if st.form_submit_button("Create Category", type="primary"):
                    ok_c, res = api.post_data(
                        "/categories",
                        {"name": name, "description": description or None},
                    )
                    if ok_c:
                        st.success(f"Created category '{res['name']}' (ID: {res['id']})")
                        st.rerun()
                    else:
                        st.error(res)

    st.write("")
    with st.container(border=True):
        st.subheader("All Categories")
        if not categories:
            st.info("No categories yet. Create your first category above.")
            return
        st.dataframe(categories, use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.subheader("Update or Delete Category")
        cat_map = {f"{c['id']} - {c['name']}": c for c in categories}
        selected = cat_map[st.selectbox("Select Category", list(cat_map.keys()))]

        col1, col2 = st.columns([3, 1])
        with col1:
            with st.form("update_category_form"):
                new_name = st.text_input("Name", value=selected["name"])
                new_desc = st.text_area(
                    "Description", value=selected.get("description") or "", height=80
                )
                if st.form_submit_button("Update Category", type="primary"):
                    ok_u, res = api.put_data(
                        f"/categories/{selected['id']}",
                        {"name": new_name, "description": new_desc or None},
                    )
                    if ok_u:
                        st.success("Category updated successfully.")
                        st.rerun()
                    else:
                        st.error(res)
        with col2:
            st.write("")
            st.write("")
            st.caption("Categories linked to courses cannot be deleted.")
            if st.button("🗑️ Delete Category", type="secondary", use_container_width=True):
                ok_d, res = api.delete_data(f"/categories/{selected['id']}")
                if ok_d:
                    st.success("Category deleted.")
                    st.rerun()
                else:
                    st.error(res)
