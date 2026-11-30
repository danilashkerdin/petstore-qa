"""Isolated — poison: a user without ``username`` must be rejected and must not break the user store
(DEF-001, blocker). These requests, if accepted, make every ``/user/*`` operation answer 500 until
the container restarts — hence they run only on a throw-away container."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.models import make_user
from petstore_qa.testing import UserFactory

pytestmark = [pytest.mark.functional, pytest.mark.poison]


def _store_still_works(client: PetstoreClient, username: str) -> None:
    """The user subsystem must still serve other users after a poisoning attempt."""
    assert client.get_user(username).status_code == 200, (
        "user store is broken for everybody (cascade)"
    )


@case(
    id="TC-PSN-002",
    title="After a user-without-username request other users remain readable (no cascade)",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-01",),
)
@known_bug("DEF-001")
def test_user_store_survives_nameless_user(client: PetstoreClient, user: dict[str, Any]) -> None:
    client.create_user({"id": 2, "firstName": "NoUsername"})
    _store_still_works(client, user["username"])
    assert client.create_user(make_user("qa_after_poison")).status_code == 200
    assert client.get_user("qa_after_poison").status_code == 200


@case(
    id="TC-PSN-001",
    title="createUser without username is rejected (4xx)",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-01",),
)
@pytest.mark.negative
@known_bug("DEF-001")
def test_user_without_username_rejected(client: PetstoreClient) -> None:
    response = client.create_user({"id": 1, "firstName": "NoUsername"})
    assert 400 <= response.status_code < 500, response.text


@case(
    id="TC-PSN-003",
    title="createWithList with an element without username is rejected",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-01",),
)
@pytest.mark.negative
@known_bug("DEF-001")
def test_list_with_nameless_element_rejected(client: PetstoreClient) -> None:
    response = client.create_users_with_list([{"id": 3, "firstName": "X"}])
    assert 400 <= response.status_code < 500, response.text


@case(
    id="TC-PSN-004",
    title="updateUser with a body without username is rejected",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-01",),
)
@pytest.mark.negative
@known_bug("DEF-001")
def test_update_dropping_username_rejected(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.update_user(user["username"], {"id": user["id"], "firstName": "NoUsername"})
    assert 400 <= response.status_code < 500, response.text


@case(
    id="TC-PSN-005",
    title="username: null is rejected like a missing username",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-01",),
)
@pytest.mark.negative
@known_bug("DEF-001")
def test_null_username_rejected(client: PetstoreClient, user_factory: UserFactory) -> None:
    response = client.create_user({"id": 4, "username": None, "firstName": "Null"})
    assert 400 <= response.status_code < 500, response.text
