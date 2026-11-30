"""L2 Functional — POST /user (createUser)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_user
from petstore_qa.testing import Cleanup
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.functional

SPECIAL_USERNAMES = ["кот", "sp ace", "a/b", "user+tag@example.com", "quote'and\"double"]


def _create(client: PetstoreClient, cleanup: Cleanup, user: dict[str, Any]) -> httpx.Response:
    cleanup(lambda: client.delete_user(user["username"]))
    response = client.create_user(user)
    assert response.status_code == 200, response.text
    return response


@case(
    id="TC-USR-CRT-001",
    title="Create a valid user: 200, body conforms, retrievable with all fields",
    priority="P0",
    requirement="RQ-USR-CRT",
    risks=("R-01",),
)
def test_create_user_valid(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    user = make_user(
        ids.username(), user_id=ids.next(), first_name="Ada", last_name="Lovelace", user_status=7
    )
    response = _create(client, cleanup, user)
    contract.assert_conforms(response, "post", "/user")
    got = client.get_user(user["username"])
    assert got.status_code == 200
    assert got.json() == user


@case(
    id="TC-USR-CRT-002",
    title="Create a user with an XML body",
    priority="P1",
    requirement="RQ-USR-CRT",
    risks=("R-16",),
)
def test_create_user_xml(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    user = make_user(ids.username(), user_id=ids.next())
    cleanup(lambda: client.delete_user(user["username"]))
    response = client.create_user(xml_body("User", user), content_type=contract.XML)
    assert response.status_code == 200
    assert client.get_user(user["username"]).json()["lastName"] == user["lastName"]


@case(
    id="TC-USR-CRT-003",
    title="Create a user with a form body (declared media type)",
    priority="P1",
    requirement="RQ-USR-CRT",
    risks=("R-16", "R-07"),
)
@known_bug("DEF-012")
def test_create_user_form(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    user = make_user(ids.username(), user_id=ids.next())
    cleanup(lambda: client.delete_user(user["username"]))
    form = {"id": user["id"], "username": user["username"], "firstName": "Form"}
    response = client.create_user(form, content_type=contract.FORM)
    assert response.status_code < 500, response.text
    assert client.get_user(user["username"]).status_code == 200


@case(
    id="TC-USR-CRT-004",
    title="Usernames with unicode, spaces, slashes and quotes are stored and addressable",
    priority="P2",
    requirement="RQ-USR-CRT",
    risks=("R-06",),
)
@pytest.mark.parametrize(
    "username", SPECIAL_USERNAMES, ids=["unicode", "space", "slash", "plus-at", "quotes"]
)
def test_create_user_special_username(
    username: str, client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    user = make_user(f"qa_{ids.username()}_{username}", user_id=ids.next())
    _create(client, cleanup, user)
    got = client.get_user(user["username"])
    assert got.status_code == 200 and got.json()["username"] == user["username"]


@case(
    id="TC-USR-CRT-005",
    title="300-character username is accepted and retrievable",
    priority="P3",
    requirement="RQ-USR-CRT",
    risks=("R-18",),
)
def test_create_user_long_username(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    user = make_user(f"{ids.username()}_" + "x" * 300, user_id=ids.next())
    _create(client, cleanup, user)
    assert client.get_user(user["username"]).status_code == 200


@case(
    id="TC-USR-CRT-006",
    title="Missing body (optional by contract) never yields 5xx",
    priority="P1",
    requirement="RQ-USR-CRT",
    risks=("R-07",),
)
@pytest.mark.negative
@known_bug("DEF-012")
def test_create_user_without_body(client: PetstoreClient) -> None:
    response = client.create_user(None)
    assert response.status_code < 500, response.text


@case(
    id="TC-USR-CRT-007",
    title="User without id gets a server-assigned id and is retrievable",
    priority="P3",
    requirement="RQ-USR-CRT",
    risks=("R-20",),
)
def test_create_user_without_id(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    user = make_user(ids.username())
    response = _create(client, cleanup, user)
    assert isinstance(response.json().get("id"), int)
    assert client.get_user(user["username"]).status_code == 200


@case(
    id="TC-USR-CRT-008",
    title="Password is write-only: not echoed in the response",
    priority="P1",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@pytest.mark.security
@known_bug("DEF-015")
def test_create_user_password_not_echoed(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    response = _create(client, cleanup, make_user(ids.username(), password="S3cret!"))
    assert "password" not in response.json(), response.json()
