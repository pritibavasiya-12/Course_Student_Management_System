from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

from web import api
from web.styles import format_file_size, render_page_header

ALL_UPLOAD_TYPES = [
    "pdf",
    "docx",
    "doc",
    "pptx",
    "ppt",
    "xlsx",
    "xls",
    "png",
    "jpg",
    "jpeg",
    "webp",
    "gif",
    "mp4",
    "mov",
    "avi",
]

VIDEO_EXTS = {".mp4", ".mov", ".avi"}

EXT_TO_TYPE = {
    ".pdf": "pdf",
    ".docx": "document",
    ".doc": "document",
    ".pptx": "document",
    ".ppt": "document",
    ".xlsx": "document",
    ".xls": "document",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
    ".gif": "image",
    ".mp4": "video",
    ".mov": "video",
    ".avi": "video",
}


def _is_valid_url(value: str) -> bool:
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _source_label(file_url: str) -> str:
    if file_url.startswith("/uploads/"):
        return "Uploaded"
    if _is_valid_url(file_url):
        return "External URL"
    return "Local Path"


def _local_file_exists(file_url: str) -> Path | None:
    if file_url.startswith("/uploads/") or _is_valid_url(file_url):
        return None
    p = Path(file_url)
    return p if p.is_file() else None


def render():
    user = st.session_state["auth_user"]
    role = user["role"]

    render_page_header(
        "Course Material Management",
        "Add PDFs, documents, images, or videos using a File URL / Video Link, local path, or direct file upload."
        if role in ("admin", "instructor")
        else "Access and download learning materials for your enrolled courses.",
        icon=" ",
    )

    if role == "student":
        student_id = user.get("student_id")
        if not student_id:
            st.warning("No student profile linked to this account.")
            return
        ok_e, enrollments = api.get_data(f"/students/{student_id}/courses")
        if not ok_e:
            st.error(enrollments)
            return
        courses = [e["course"] for e in enrollments if e["status"] != "dropped"]
        if not courses:
            st.info("You are not enrolled in any active courses yet. Enroll in Courses first.")
            return
    else:
        course_params = {"mine": "true"} if role == "instructor" else None
        ok_c, courses = api.get_data("/courses", params=course_params)
        if not ok_c:
            st.error(courses)
            return
        if not courses:
            st.warning("Create a course first in the Courses page before adding materials.")
            return

    with st.container(border=True):
        course_map = {f"{c['id']} - {c['title']}": c["id"] for c in courses}
        selected_course = st.selectbox("Select Course", list(course_map.keys()))
        course_id = course_map[selected_course]

    st.write("")

    # Only Admin and Instructor can add/upload materials
    if role in ("admin", "instructor"):
        with st.container(border=True):
            st.subheader("➕ Add Learning Material")
            c1, c2 = st.columns([2, 1])
            with c1:
                title = st.text_input(
                    "Title",
                    placeholder="e.g., Lesson 1 Slides or Intro Video",
                    key=f"mat_title_{course_id}",
                )
            with c2:
                material_type = st.selectbox(
                    "Material Type",
                    ["pdf", "document", "image", "video", "video_link"],
                    key=f"mat_type_{course_id}",
                )

            description = st.text_area(
                "Description (optional)",
                height=70,
                key=f"mat_desc_{course_id}",
            )

            file_url_or_path = st.text_input(
                "File URL or Video Link (or Local File Path)",
                placeholder="https://example.com/resource.pdf  or  C:\\path\\to\\file.mp4",
                key=f"mat_url_{course_id}",
            )

            st.markdown("**Or upload a file / video directly from your computer:**")
            uploaded_file = st.file_uploader(
                "Upload PDF, DOCX, PPTX, XLSX, Image, or Video (MP4, MOV, AVI)",
                type=ALL_UPLOAD_TYPES,
                key=f"mat_uploader_{course_id}",
            )

            if uploaded_file is not None:
                ext = Path(uploaded_file.name).suffix.lower()
                st.info(
                    f"**File:** `{uploaded_file.name}`  |  **Format:** `{ext.lstrip('.').upper()}`  |  "
                    f"**Size:** `{format_file_size(uploaded_file.size)}`"
                )
                if ext in VIDEO_EXTS:
                    uploaded_file.seek(0)
                    st.video(uploaded_file)

            if st.button("📤 Save / Upload Material", type="primary"):
                final_title = title.strip()
                if not final_title and uploaded_file is not None:
                    final_title = Path(uploaded_file.name).stem

                if not final_title:
                    st.error("Title is required.")
                elif uploaded_file is not None:
                    ext = Path(uploaded_file.name).suffix.lower()
                    detected_type = EXT_TO_TYPE.get(ext, material_type)
                    with st.spinner("Uploading file to server..."):
                        uploaded_file.seek(0)
                        ok, res = api.upload_material_file(
                            course_id=course_id,
                            title=final_title,
                            description=description.strip() or None,
                            material_type=detected_type,
                            file_name=uploaded_file.name,
                            file_obj=uploaded_file,
                            content_type=uploaded_file.type,
                        )
                    if ok:
                        st.success(f"Uploaded '{res['file_name']}' successfully! (ID: {res['id']})")
                        st.rerun()
                    else:
                        st.error(res)
                elif file_url_or_path.strip():
                    cleaned = file_url_or_path.strip().strip('"')
                    if _is_valid_url(cleaned):
                        file_name = Path(urlparse(cleaned).path).name or None
                        ok, res = api.post_data(
                            f"/courses/{course_id}/materials",
                            {
                                "title": final_title,
                                "description": description.strip() or None,
                                "material_type": material_type,
                                "file_name": file_name,
                                "file_url": cleaned,
                            },
                        )
                        if ok:
                            st.success(f"Added '{res['title']}' (ID: {res['id']})")
                            st.rerun()
                        else:
                            st.error(res)
                    else:
                        target = Path(cleaned)
                        if not target.is_file():
                            st.error("Enter a valid http(s) URL, an existing local file path, or upload a file.")
                        else:
                            detected_type = EXT_TO_TYPE.get(target.suffix.lower(), material_type)
                            ok, res = api.post_data(
                                f"/courses/{course_id}/materials",
                                {
                                    "title": final_title,
                                    "description": description.strip() or None,
                                    "material_type": detected_type,
                                    "file_name": target.name,
                                    "file_url": str(target),
                                },
                            )
                            if ok:
                                st.success(
                                    f"Saved local file '{target.name}' ({format_file_size(target.stat().st_size)})."
                                )
                                st.rerun()
                            else:
                                st.error(res)
                else:
                    st.error("Please provide a File URL / Video Link, a local file path, or upload a file.")

        st.write("")

    # --- Materials List & Preview/Download ---
    ok, materials = api.get_data(f"/courses/{course_id}/materials")
    if not ok:
        st.error(materials)
        return

    with st.container(border=True):
        st.subheader("📚 Course Material Library")
        if not materials:
            st.info("No materials added to this course yet.")
            return

        rows = [
            {
                "id": m["id"],
                "title": m["title"],
                "type": m["material_type"],
                "file_name": m.get("file_name") or "-",
                "source": _source_label(m["file_url"]),
                "status": "Uploaded" if m["file_url"].startswith("/uploads/") else "Linked",
                "created_at": m["created_at"],
            }
            for m in materials
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.subheader(
            "Preview, Download, Update or Delete"
            if role in ("admin", "instructor")
            else "Preview or Download Material"
        )
        mat_map = {
            f"{m['id']} - {m['title']} ({m['material_type']})": m for m in materials
        }
        selected = mat_map[st.selectbox("Select Material", list(mat_map.keys()))]
        source = _source_label(selected["file_url"])

        p_col1, p_col2 = st.columns([3, 1])
        with p_col1:
            st.markdown(
                f"**File:** `{selected.get('file_name') or selected['title']}` &nbsp;|&nbsp; "
                f"**Type:** `{selected['material_type']}` &nbsp;|&nbsp; "
                f"**Source:** `{source}`"
            )
            if selected.get("description"):
                st.caption(selected["description"])

            if selected["material_type"] == "video":
                if source == "Uploaded":
                    st.video(api.get_download_url(selected["id"]))
                else:
                    local_vid = _local_file_exists(selected["file_url"])
                    if local_vid is not None:
                        st.video(str(local_vid))
            elif selected["material_type"] == "video_link" and _is_valid_url(selected["file_url"]):
                st.video(selected["file_url"])
            elif selected["material_type"] == "image":
                if source == "Uploaded":
                    st.image(api.get_download_url(selected["id"]), use_container_width=True)
                elif _is_valid_url(selected["file_url"]):
                    st.image(selected["file_url"], use_container_width=True)
                else:
                    local_img = _local_file_exists(selected["file_url"])
                    if local_img is not None:
                        st.image(str(local_img), use_container_width=True)

        with p_col2:
            if source == "External URL":
                st.link_button("🌐 Open Link", selected["file_url"], use_container_width=True)
            elif source == "Uploaded":
                st.link_button(
                    "⬇️ Download File",
                    api.get_download_url(selected["id"]),
                    use_container_width=True,
                )
            else:
                local_file = _local_file_exists(selected["file_url"])
                if local_file is not None:
                    if local_file.stat().st_size <= 50 * 1024 * 1024:
                        with local_file.open("rb") as fh:
                            st.download_button(
                                "⬇️ Download File",
                                data=fh.read(),
                                file_name=local_file.name,
                                use_container_width=True,
                            )
                    else:
                        st.caption(
                            f"Large local file ({format_file_size(local_file.stat().st_size)}) at `{local_file}`"
                        )
                else:
                    st.warning("Local file no longer exists on disk.")

            if role in ("admin", "instructor"):
                if st.button("🗑️ Delete Material", type="secondary", use_container_width=True):
                    ok_d, res_d = api.delete_data(f"/materials/{selected['id']}")
                    if ok_d:
                        st.success("Material deleted successfully.")
                        st.rerun()
                    else:
                        st.error(res_d)

        if role in ("admin", "instructor"):
            st.divider()
            with st.form("update_material_form"):
                st.caption("Edit material metadata:")
                uc1, uc2 = st.columns(2)
                with uc1:
                    new_title = st.text_input("Title", value=selected["title"])
                    new_file_name = st.text_input(
                        "File Name", value=selected.get("file_name") or ""
                    )
                with uc2:
                    all_types = ["pdf", "document", "image", "video", "video_link"]
                    idx = (
                        all_types.index(selected["material_type"])
                        if selected["material_type"] in all_types
                        else 0
                    )
                    new_type = st.selectbox("Type", all_types, index=idx)
                    new_file_url = st.text_input(
                        "File URL / Video Link / Local Path",
                        value=selected["file_url"],
                        disabled=source == "Uploaded",
                    )
                new_desc = st.text_area(
                    "Description", value=selected.get("description") or "", height=70
                )
                if st.form_submit_button("Save Changes", type="primary"):
                    ok_u, res_u = api.put_data(
                        f"/materials/{selected['id']}",
                        {
                            "title": new_title.strip(),
                            "description": new_desc.strip() or None,
                            "material_type": new_type,
                            "file_name": new_file_name.strip() or None,
                            "file_url": selected["file_url"]
                            if source == "Uploaded"
                            else new_file_url.strip(),
                        },
                    )
                    if ok_u:
                        st.success("Material updated successfully.")
                        st.rerun()
                    else:
                        st.error(res_u)
