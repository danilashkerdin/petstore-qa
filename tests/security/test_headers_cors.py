"""Security — transport hardening: security headers and CORS."""

from __future__ import annotations

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = [pytest.mark.contract, pytest.mark.security]

EVIL = "https://evil.example"


@case(
    id="TC-SEC-HDR-001",
    title="API responses carry X-Content-Type-Options: nosniff",
    priority="P2",
    requirement="RQ-SEC-HDR",
    risks=("R-13",),
)
@known_bug("DEF-020")
def test_nosniff_header(client: PetstoreClient) -> None:
    response = client.get_pet(1)
    assert response.headers.get("X-Content-Type-Options", "").lower() == "nosniff"


@case(
    id="TC-SEC-HDR-002",
    title="Swagger UI is served with anti-framing protection (X-Frame-Options or CSP)",
    priority="P2",
    requirement="RQ-SEC-HDR",
    risks=("R-13",),
)
@known_bug("DEF-020")
def test_swagger_ui_frame_protection(client: PetstoreClient) -> None:
    response = client.request("GET", "/")
    assert response.status_code == 200
    assert "X-Frame-Options" in response.headers or "Content-Security-Policy" in response.headers


@case(
    id="TC-SEC-HDR-003",
    title="CORS does not allow arbitrary origins together with credential headers",
    priority="P2",
    requirement="RQ-SEC-HDR",
    risks=("R-13",),
)
@pytest.mark.parametrize("origin", [EVIL, "null"], ids=["evil", "null"])
@known_bug("DEF-021")
def test_cors_not_wildcard_with_credentials(origin: str, client: PetstoreClient) -> None:
    preflight = client.api(
        "OPTIONS",
        "/pet/1",
        accept=None,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "DELETE",
            "Access-Control-Request-Headers": "api_key",
        },
    )
    allowed = preflight.headers.get("Access-Control-Allow-Origin", "")
    assert allowed not in ("*", origin), "any origin may issue credentialed cross-origin requests"


@case(
    id="TC-SEC-HDR-004",
    title="TRACE is disabled (no XST)",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-13",),
)
def test_trace_disabled(client: PetstoreClient) -> None:
    assert client.request("TRACE", "/api/v3/pet/1").status_code == 403
