"""The contract oracle: what is wrong with a response compared to its operation (ADR-001).

Checks: status declared; ``Content-Type`` declared for that status; body valid against the declared
schema (JSON via jsonschema, XML well-formed + root element); declared headers present and valid.
A status that declares no content is not body-checked.
"""

from __future__ import annotations

from typing import Any

import httpx
from rfc3339_validator import validate_rfc3339 as _validate_rfc3339

from petstore_qa import media
from petstore_qa.contract.schemas import schema_errors, schema_pointer, xml_violations
from petstore_qa.contract.spec import Operation, operation

_BODY_PREVIEW = 500


def is_rfc3339(value: str) -> bool:
    """Whether ``value`` is an RFC 3339 date-time."""
    return bool(_validate_rfc3339(value))


def header_violations(headers: httpx.Headers, declared: dict[str, Any]) -> list[str]:
    """Declared response headers must be present and match their schema."""
    problems: list[str] = []
    for name, hspec in declared.items():
        value = headers.get(name)
        if value is None:
            problems.append(f"declared header {name!r} is missing")
            continue
        schema = hspec.get("schema", {})
        fmt = schema.get("format")
        if schema.get("type") == "integer":
            if not value.lstrip("-").isdigit():
                problems.append(f"header {name!r}={value!r} is not an integer")
            elif fmt == "int32" and not -(2**31) <= int(value) < 2**31:
                problems.append(f"header {name!r}={value!r} is outside int32")
        if fmt == "date-time" and not is_rfc3339(value):
            problems.append(
                f"header {name!r}={value!r} is not an RFC 3339 date-time "
                "as declared by the contract"
            )
    return problems


def _body_violations(op: Operation, response: httpx.Response, mime: str) -> list[str]:
    label = f"{op.key} → {response.status_code}"
    schema = op.response_schema(response.status_code, mime)
    if mime == media.JSON:
        try:
            instance = response.json()
        except ValueError:
            return [f"{label}: body is not valid JSON: {response.text[:200]!r}"]
        if schema is None:
            return []
        pointer = schema_pointer(op, response.status_code, mime)
        return [f"{label}: {e}" for e in schema_errors(instance, pointer)]
    if mime == media.XML and schema is not None:
        return [f"{label}: {e}" for e in xml_violations(response.text, schema)]
    return []


def violations(response: httpx.Response, method: str, path: str) -> list[str]:
    """Everything in ``response`` that does not conform to the contract for ``method path``."""
    op = operation(method, path)
    status = response.status_code
    label = f"{op.key} → {status}"

    declared_numeric = {int(s) for s in op.declared_statuses if s.isdigit()}
    if status not in declared_numeric and "default" not in op.declared_statuses:
        return [
            f"{label}: status {status} is not declared "
            f"(declared: {', '.join(op.declared_statuses)})"
        ]

    problems: list[str] = []
    content = (op.response(status) or {}).get("content", {})
    if content:
        mime = media.media_type(response.headers.get("content-type"))
        if mime not in content:
            problems.append(
                f"{label}: Content-Type {mime!r} is not declared "
                f"(declared for {status}: {', '.join(content)})"
            )
        else:
            problems.extend(_body_violations(op, response, mime))
    problems.extend(
        f"{label}: {e}" for e in header_violations(response.headers, op.response_headers(status))
    )
    return problems


def assert_conforms(response: httpx.Response, method: str, path: str) -> None:
    """Fail with a readable list when ``response`` violates the contract."""
    found = violations(response, method, path)
    assert not found, (
        f"{method.upper()} {path} returned {response.status_code} "
        "which does not conform to the contract:\n"
        + "\n".join(f"  - {p}" for p in found)
        + f"\n\nResponse body: {response.text[:_BODY_PREVIEW]}"
    )
