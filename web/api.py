"""Reusable HTTP client helper attaching JWT Bearer tokens to FastAPI requests."""

from typing import Any
from urllib.parse import quote

import requests
import streamlit as st

from .config import API_BASE_URL


def _auth_headers() -> dict[str, str]:
    token = st.session_state.get("auth_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def _request(method: str, path: str, timeout: int = 15, **kwargs) -> tuple[bool, Any]:
    url = f"{API_BASE_URL}{path}"
    headers = dict(kwargs.pop("headers", {}) or {})
    for k, v in _auth_headers().items():
        headers.setdefault(k, v)

    try:
        resp = requests.request(method, url, headers=headers, timeout=timeout, **kwargs)
    except requests.RequestException as exc:
        return False, f"Cannot reach API at {API_BASE_URL}: {exc}"

    if resp.status_code == 204:
        return True, None

    try:
        data = resp.json()
    except ValueError:
        data = resp.text

    if 200 <= resp.status_code < 300:
        return True, data

    if resp.status_code == 401 and path not in ("/auth/login", "/auth/register"):
        st.session_state.pop("auth_token", None)
        st.session_state.pop("auth_user", None)

    if isinstance(data, dict) and "detail" in data:
        return False, data["detail"]
    return False, f"HTTP {resp.status_code}: {data}"


def check_health() -> bool:
    """Return True if the FastAPI backend is reachable."""
    ok, _ = _request("GET", "/", timeout=3)
    return ok


def login(email: str, password: str) -> tuple[bool, Any]:
    return _request("POST", "/auth/login", json={"email": email, "password": password})


def register(payload: dict) -> tuple[bool, Any]:
    return _request("POST", "/auth/register", json=payload)


def get_current_user() -> tuple[bool, Any]:
    return _request("GET", "/auth/me")


def get_data(path: str, params: dict | None = None):
    return _request("GET", path, params=params)


def post_data(path: str, payload: dict):
    return _request("POST", path, json=payload)


def put_data(path: str, payload: dict):
    return _request("PUT", path, json=payload)


def patch_data(path: str, payload: dict | None = None):
    if payload is None:
        return _request("PATCH", path)
    return _request("PATCH", path, json=payload)


def delete_data(path: str):
    return _request("DELETE", path)


def upload_material_file(
    course_id: int,
    title: str,
    description: str | None,
    material_type: str | None,
    file_name: str,
    file_obj: Any,
    content_type: str | None = None,
) -> tuple[bool, Any]:
    """Stream multipart file upload to FastAPI without copying into extra byte buffers."""
    data: dict[str, str] = {"title": title}
    if description:
        data["description"] = description
    if material_type:
        data["material_type"] = material_type
    files = {
        "file": (
            file_name,
            file_obj,
            content_type or "application/octet-stream",
        )
    }
    return _request(
        "POST",
        f"/courses/{course_id}/materials/upload",
        data=data,
        files=files,
        timeout=300,
    )


def get_download_url(material_id: int) -> str:
    token = st.session_state.get("auth_token")
    base = f"{API_BASE_URL}/materials/{material_id}/download"
    if token:
        return f"{base}?token={quote(token)}"
    return base
