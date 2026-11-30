"""L2 Functional — GET /user/login (loginUser) and GET /user/logout (logoutUser).

Decision table for login: user exists × password correct → 200 (session + headers) / 400.
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-SEC-AUTHN", "risks": ("R-03",)}


@case(
    "TC-USR-LOG-001",
    "login with valid credentials: 200, X-Rate-Limit, string body",
    "P0",
    requirement="RQ-USR-LOG",
)
def test_login_valid(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.login(user["username"], user["password"])
    assert response.status_code == 200
    assert response.headers.get("X-Rate-Limit", "").isdigit()
    assert "Logged in user session" in response.text


@case("TC-USR-LOG-002", "login with a wrong password \u2192 400, no session", "P0")
@pytest.mark.negative
@pytest.mark.security
@known_bug("DEF-002")
def test_login_wrong_password(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.login(user["username"], "definitely-wrong")
    assert response.status_code == 400, response.text
    assert "X-Expires-After" not in response.headers


@case("TC-USR-LOG-003", "login with an unknown user \u2192 400", "P0")
@pytest.mark.negative
@pytest.mark.security
@known_bug("DEF-002")
def test_login_unknown_user(client: PetstoreClient) -> None:
    response = client.login("no_such_user_zzz", "whatever")
    assert response.status_code == 400, response.text


@case("TC-USR-LOG-004", "login without username/password \u2192 400", "P0")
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


@case("TC-USR-LGO-001", "logout after login \u2192 2xx", "P1", requirement="RQ-USR-LGO")
def test_logout_after_login(client: PetstoreClient, user: dict[str, Any]) -> None:
    assert client.login(user["username"], user["password"]).status_code == 200
    assert 200 <= client.logout().status_code < 300


@case(
    "TC-USR-LGO-002",
    "logout without login is a success (contract default)",
    "P3",
    requirement="RQ-USR-LGO",
)
def test_logout_without_login(client: PetstoreClient) -> None:
    assert 200 <= client.logout().status_code < 300
