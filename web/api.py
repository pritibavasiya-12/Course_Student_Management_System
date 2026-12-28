"""Reusable HTTP client helper for communicating with the FastAPI backend."""

from typing import Any

import requests

from .config import API_BASE_URL


def _request(method: str, path: str, timeout: int = 15, **kwargs) -> tuple[bool, Any]:
    url = f"{API_BASE_URL}{path}"
    try:
        resp = requests.request(method, url, timeout=timeout, **kwargs)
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

    if isinstance(data, dict) and "detail" in data:
        return False, data["detail"]
    return False, f"HTTP {resp.status_code}: {data}"


def check_health() -> bool:
    """Return True if the FastAPI backend is reachable."""
    ok, _ = _request("GET", "/categories", params={"limit": 1}, timeout=3)
    return ok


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
    return f"{API_BASE_URL}/materials/{material_id}/download"
