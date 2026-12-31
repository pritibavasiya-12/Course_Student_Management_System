import streamlit as st

from web import api
from web.styles import render_kpi_card, render_page_header


def render():
    user = st.session_state["auth_user"]
    role = user["role"]

    render_page_header(
        "Student Progress Tracking",
        "Monitor started and completed learning materials and track overall course completion.",
        icon="📈",
    )

    if role != "admin":
        student_id = user.get("student_id")
        if not student_id:
            st.warning("No student profile linked to this account.")
            return
        c2, c3 = st.columns(2)
        with c2:
            page_size = st.selectbox("Courses / Page", [5, 10, 20, 50], index=1)
        with c3:
            page = st.number_input("Page", min_value=1, value=1, step=1)
    else:
        ok_s, students = api.get_data("/students", params={"limit": 200})
        if not ok_s:
            st.error(students)
            return
        if not students:
            st.warning("Register a student first in the Students page.")
            return

        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            with c1:
                student_map = {f"{s['id']} - {s['name']}": s["id"] for s in students}
                sel_student = st.selectbox("Select Student", list(student_map.keys()))
                student_id = student_map[sel_student]
            with c2:
                page_size = st.selectbox("Courses / Page", [5, 10, 20, 50], index=1)
            with c3:
                page = st.number_input("Page", min_value=1, value=1, step=1)

    ok, summaries = api.get_data(
        f"/students/{student_id}/progress",
        params={"limit": int(page_size), "offset": (int(page) - 1) * int(page_size)},
    )
    if not ok:
        st.error(summaries)
        return
    if not summaries:
        st.info("No enrolled courses found on this page.")
        return

    st.write("")
    for summary in summaries:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                render_kpi_card("Course", summary["course_title"], f"ID #{summary['course_id']}", "📚", "#EFF6FF")
            with c2:
                render_kpi_card("Status", summary["enrollment_status"].upper(), "Enrollment status", "🏷️", "#ECFDF5")
            with c3:
                render_kpi_card(
                    "Completed",
                    f"{summary['completed_materials']} / {summary['total_materials']}",
                    f"{summary['started_materials']} started",
                    "✅",
                    "#FEF3C7",
                )
            with c4:
                render_kpi_card("Progress", f"{summary['progress_percent']}%", "Course completion", "📈", "#F3E8FF")

            st.write("")
            st.progress(min(max(summary["progress_percent"] / 100.0, 0.0), 1.0))

            if summary["enrollment_status"] == "dropped":
                st.warning("This enrollment is dropped — progress cannot be updated.")
                continue

            if not summary["materials"]:
                st.caption("No learning materials added to this course yet.")
                continue

            st.dataframe(summary["materials"], use_container_width=True, hide_index=True)

            mat_map = {
                f"{m['material_id']} - {m['title']} ({m['status']})": m["material_id"]
                for m in summary["materials"]
            }
            col_a, col_b, col_c = st.columns([2, 1, 1])
            with col_a:
                mat_label = st.selectbox(
                    "Material",
                    list(mat_map.keys()),
                    key=f"mat_{summary['course_id']}",
                )
            with col_b:
                new_status = st.selectbox(
                    "Mark as",
                    ["started", "completed"],
                    key=f"status_{summary['course_id']}",
                )
            with col_c:
                st.write("")
                st.write("")
                if st.button(
                    "Save Progress",
                    key=f"save_{summary['course_id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    ok_p, res_p = api.post_data(
                        f"/students/{student_id}/materials/{mat_map[mat_label]}/progress",
                        {"status": new_status},
                    )
                    if ok_p:
                        st.success("Progress saved.")
                        st.rerun()
                    else:
                        st.error(res_p)
