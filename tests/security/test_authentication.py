"""Security — authentication edge cases beyond the L2 decision table (TC-USR-LOG-002…004)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = [pytest.mark.functional, pytest.mark.security]

SQLI = "' OR '1'='1"


@case(
    id="TC-SEC-AUTHN-001",
    title="login with SQL-injection payloads → 400, no session",
    priority="P0",
    requirement="RQ-SEC-INJ",
    risks=("R-03", "R-19"),
)
@pytest.mark.parametrize(
    ("username", "password"),
    [(SQLI, SQLI), ("admin' --", "x"), ("john@email.com' OR 1=1--", "x")],
    ids=["or-1-equals-1", "comment", "numeric-or"],
)
@known_bug("DEF-002")
def test_login_injection_payloads(username: str, password: str, client: PetstoreClient) -> None:
    response = client.login(username, password)
    assert response.status_code == 400, response.text
    assert "X-Expires-After" not in response.headers


@case(
    id="TC-SEC-AUTHN-002",
    title="login for a deleted user → 400",
    priority="P1",
    requirement="RQ-SEC-AUTHN",
    risks=("R-03",),
)
@known_bug("DEF-002")
def test_login_deleted_user(client: PetstoreClient, user: dict[str, Any]) -> None:
    assert client.delete_user(user["username"]).status_code == 200
    assert client.login(user["username"], user["password"]).status_code == 400
