"""L2 Functional — POST /user/createWithList (createUsersWithListInput)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_user
from petstore_qa.testing import Cleanup

pytestmark = pytest.mark.functional


def _create_list(client: PetstoreClient, cleanup: Cleanup, users: list[dict[str, Any]]) -> Any:
    for user in users:
        cleanup(lambda user=user: client.delete_user(user["username"]))
    response = client.create_users_with_list(users)
    assert response.status_code == 200, response.text
    return response


@case(
    id="TC-USR-LST-001",
    title="Create a list of users: each one is retrievable",
    priority="P0",
    requirement="RQ-USR-LST",
    risks=("R-01",),
)
def test_create_with_list(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    users = [make_user(ids.username(), user_id=ids.next()) for _ in range(3)]
    _create_list(client, cleanup, users)
    for user in users:
        assert client.get_user(user["username"]).json() == user


@case(
    id="TC-USR-LST-002",
    title="Empty list is rejected with 4xx",
    priority="P2",
    requirement="RQ-USR-LST",
    risks=("R-07",),
)
@pytest.mark.negative
def test_create_with_list_empty(client: PetstoreClient) -> None:
    response = client.create_users_with_list([])
    assert 400 <= response.status_code < 500, response.text


@case(
    id="TC-USR-LST-003",
    title="Object instead of array → 400",
    priority="P1",
    requirement="RQ-USR-LST",
    risks=("R-07",),
)
@pytest.mark.negative
def test_create_with_list_object(client: PetstoreClient, ids: RunIds) -> None:
    response = client.create_users_with_list(make_user(ids.username()))
    assert response.status_code == 400


@case(
    id="TC-USR-LST-004",
    title="Missing body never yields 5xx",
    priority="P1",
    requirement="RQ-USR-LST",
    risks=("R-07",),
)
@pytest.mark.negative
@known_bug("DEF-012")
def test_create_with_list_without_body(client: PetstoreClient) -> None:
    response = client.create_users_with_list(None)
    assert response.status_code < 500, response.text


@case(
    id="TC-USR-LST-005",
    title="Passwords are not echoed in the response",
    priority="P2",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@pytest.mark.security
@known_bug("DEF-015")
def test_create_with_list_password_not_echoed(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    response = _create_list(client, cleanup, [make_user(ids.username()) for _ in range(2)])
    assert all("password" not in user for user in response.json())
