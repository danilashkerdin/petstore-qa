"""RFC 9110 rules that apply regardless of what the contract declares."""

from __future__ import annotations

import json

import httpx

from petstore_qa import media
from petstore_qa.contract.schemas import parse_xml

_BODY_PREVIEW = 80


def body_violations(response: httpx.Response) -> list[str]:
    """Body must match ``Content-Type`` (§8.3): JSON parses, XML is well-formed."""
    label = f"{response.request.method} {response.request.url.path} → {response.status_code}"
    problems: list[str] = []
    body = response.text
    mime = media.media_type(response.headers.get("content-type"))
    if body and response.request.method != "HEAD":
        if mime == media.JSON:
            try:
                json.loads(body)
            except ValueError:
                problems.append(
                    f"{label}: Content-Type is application/json "
                    f"but the body is not JSON: {body[:_BODY_PREVIEW]!r}"
                )
        elif mime == media.XML:
            root = parse_xml(body)
            if isinstance(root, str):
                problems.append(f"{label}: {root}")
    return problems


def method_violations(response: httpx.Response) -> list[str]:
    """``405`` must carry ``Allow`` (§15.4.6); ``HEAD`` must not carry a body (§9.3.2)."""
    label = f"{response.request.method} {response.request.url.path} → {response.status_code}"
    problems: list[str] = []
    if response.status_code == 405 and "allow" not in response.headers:
        problems.append(f"{label}: 405 without an Allow header (RFC 9110 §15.4.6)")
    if response.request.method == "HEAD" and response.text:
        problems.append(f"{label}: HEAD response carries a body (RFC 9110 §9.3.2)")
    return problems


def http_semantics_violations(response: httpx.Response) -> list[str]:
    """:func:`body_violations` + :func:`method_violations`."""
    return [*body_violations(response), *method_violations(response)]


def error_schema_errors(body: str) -> list[str]:
    """The service's de-facto error envelope ``{"code": int, "message": str}`` (not in contract)."""
    try:
        data = json.loads(body)
    except ValueError:
        return ["error body is not JSON"]
    if not isinstance(data, dict):
        return [f"error body is {type(data).__name__}, expected object"]
    out = []
    if not isinstance(data.get("code"), int):
        out.append("'code' must be int")
    if not isinstance(data.get("message"), str):
        out.append("'message' must be str")
    return out
