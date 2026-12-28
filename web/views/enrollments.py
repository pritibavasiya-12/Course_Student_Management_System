import streamlit as st

from web import api
from web.styles import render_kpi_card, render_page_header


def render():
    user = st.session_state["auth_user"]
    role = user["role"]

    render_page_header(
        "Course Enrollment",
        "Enroll students in available courses, prevent duplicates, and manage enrollment statuses.",
        icon="",
    )

    ok_s, students = api.get_data("/students")
    course_params = {"mine": "true"} if role == "instructor" else None
    ok_c, courses = api.get_data("/courses", params=course_params)
    if not ok_s:
        st.error(students)
        return
    if not ok_c:
        st.error(courses)
        return

    student_map = {f"{s['id']} - {s['name']}": s["id"] for s in students}
    course_map = {f"{c['id']} - {c['title']}": c["id"] for c in courses}

    m1, m2 = st.columns(2)
    with m1:
        render_kpi_card("Registered Students", len(students), "Available to enroll", "🎓", "#EFF6FF")
    with m2:
        render_kpi_card(
            "Manageable Courses",
            len(courses),
            "Your courses" if role == "instructor" else "All courses",
            "📚",
            "#ECFDF5",
        )

    st.write("")

    with st.container(border=True):
        st.subheader("➕ Enroll a Student")
        if not student_map or not course_map:
            st.warning("Create at least one student and one manageable course first.")
        else:
            with st.form("enroll_form"):
                c1, c2 = st.columns(2)
                with c1:
                    s_label = st.selectbox("Student", list(student_map.keys()))
                with c2:
                    c_label = st.selectbox("Course", list(course_map.keys()))
                if st.form_submit_button("Enroll Student", type="primary"):
                    ok, res = api.post_data(
                        "/enrollments",
                        {
                            "student_id": student_map[s_label],
                            "course_id": course_map[c_label],
                        },
                    )
                    if ok:
                        st.success(f"Enrolled successfully (Enrollment ID: {res['id']})")
                        st.rerun()
                    else:
                        st.error(res)

    st.write("")
    tab1, tab2 = st.tabs(["🎓 View Student's Courses", "📚 View Course's Students"])

    with tab1:
        with st.container(border=True):
            if not student_map:
                st.info("No students available.")
            else:
                sel_s = st.selectbox(
                    "Select Student", list(student_map.keys()), key="view_s_courses"
                )
                ok, enrollments = api.get_data(f"/students/{student_map[sel_s]}/courses")
                if not ok:
                    st.error(enrollments)
                elif not enrollments:
                    st.info("This student is not enrolled in any courses yet.")
                else:
                    rows = [
                        {
                            "enrollment_id": e["id"],
                            "course_id": e["course_id"],
                            "course_title": e["course"]["title"],
                            "status": e["status"].upper(),
                            "enrolled_at": e["enrolled_at"],
                        }
                        for e in enrollments
                    ]
                    st.dataframe(rows, use_container_width=True, hide_index=True)

                    e_map = {
                        f"Enrollment #{e['id']} - {e['course']['title']} ({e['status']})": e
                        for e in enrollments
                    }
                    c_a, c_b, c_c = st.columns([2, 1, 1])
                    with c_a:
                        chosen = e_map[
                            st.selectbox("Update Enrollment Status", list(e_map.keys()))
                        ]
                    with c_b:
                        new_status = st.selectbox(
                            "New Status",
                            ["active", "completed", "dropped"],
                            index=["active", "completed", "dropped"].index(
                                chosen["status"]
                            ),
                        )
                    with c_c:
                        st.write("")
                        st.write("")
                        if st.button("Save Status", type="primary", use_container_width=True):
                            ok_u, res = api.patch_data(
                                f"/enrollments/{chosen['id']}/status",
                                {"status": new_status},
                            )
                            if ok_u:
                                st.success("Enrollment status updated.")
                                st.rerun()
                            else:
                                st.error(res)

    with tab2:
        with st.container(border=True):
            if not course_map:
                st.info("No courses available.")
            else:
                sel_c = st.selectbox(
                    "Select Course", list(course_map.keys()), key="view_c_students"
                )
                ok, enrollments = api.get_data(f"/courses/{course_map[sel_c]}/students")
                if not ok:
                    st.error(enrollments)
                elif not enrollments:
                    st.info("No students enrolled in this course yet.")
                else:
                    rows = [
                        {
                            "enrollment_id": e["id"],
                            "student_id": e["student_id"],
                            "student_name": e["student"]["name"],
                            "student_email": e["student"]["email"],
                            "status": e["status"].upper(),
                            "enrolled_at": e["enrolled_at"],
                        }
                        for e in enrollments
                    ]
                    st.dataframe(rows, use_container_width=True, hide_index=True)
