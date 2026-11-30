"""L2 Functional — GET /user/login (loginUser) and GET /user/logout (logoutUser).

Decision table for login: user exists × password correct → 200 (session + headers) / 400.
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.functional


@case(
    id="TC-USR-LOG-001",
    title="login with valid credentials: 200, X-Rate-Limit, string body (contract: type string)",
    priority="P0",
    requirement="RQ-USR-LOG",
    risks=("R-03",),
)
def test_login_valid(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.login(user["username"], user["password"])
    assert response.status_code == 200
    assert response.headers.get("X-Rate-Limit", "").isdigit()
    assert "Logged in user session" in response.text


@case(
    id="TC-USR-LOG-002",
    title="login with a wrong password → 400, no session",
    priority="P0",
    requirement="RQ-SEC-AUTHN",
    risks=("R-03",),
)
@pytest.mark.negative
@pytest.mark.security
@known_bug("DEF-002")
def test_login_wrong_password(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.login(user["username"], "definitely-wrong")
    assert response.status_code == 400, response.text
    assert "X-Expires-After" not in response.headers


@case(
    id="TC-USR-LOG-003",
    title="login with an unknown user → 400",
    priority="P0",
    requirement="RQ-SEC-AUTHN",
    risks=("R-03",),
)
@pytest.mark.negative
@pytest.mark.security
@known_bug("DEF-002")
def test_login_unknown_user(client: PetstoreClient) -> None:
    response = client.login("no_such_user_zzz", "whatever")
    assert response.status_code == 400, response.text


@case(
    id="TC-USR-LOG-004",
    title="login without username/password → 400",
    priority="P0",
    requirement="RQ-SEC-AUTHN",
    risks=("R-03",),
)
@pytest.mark.negative
@pytest.mark.security
@pytest.mark.parametrize(
    "credentials",
    [pytest.param((), id="none"), pytest.param(("somebody",), id="username-only")],
)
@known_bug("DEF-002")
def test_login_missing_credentials(client: PetstoreClient, credentials: tuple[str, ...]) -> None:
    response = client.login(*credentials)
    assert response.status_code == 400, response.text


@case(
    id="TC-USR-LGO-001",
    title="logout after login → 2xx",
    priority="P1",
    requirement="RQ-USR-LGO",
    risks=("R-03",),
)
def test_logout_after_login(client: PetstoreClient, user: dict[str, Any]) -> None:
    assert client.login(user["username"], user["password"]).status_code == 200
    assert 200 <= client.logout().status_code < 300


@case(
    id="TC-USR-LGO-002",
    title="logout without a prior login is still a success (contract: default success)",
    priority="P3",
    requirement="RQ-USR-LGO",
    risks=("R-03",),
)
def test_logout_without_login(client: PetstoreClient) -> None:
    assert 200 <= client.logout().status_code < 300
