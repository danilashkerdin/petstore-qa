"""L2 Functional — GET/PUT/DELETE /user/{username} (getUserByName, updateUser, deleteUser)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_user
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.functional

MISSING_USER = "no_such_user_zzz"


# ----------------------------------------------------------------------------- GET
@case(
    id="TC-USR-GET-001",
    title="Get an existing user: 200, body conforms",
    priority="P0",
    requirement="RQ-USR-GET",
    risks=("R-01",),
)
def test_get_user_existing(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.get_user(user["username"])
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/user/{username}")
    assert response.json()["username"] == user["username"]


@case(
    id="TC-USR-GET-002",
    title="Get an unknown user → 404",
    priority="P0",
    requirement="RQ-USR-GET",
    risks=("R-08",),
)
@pytest.mark.negative
def test_get_user_not_found(client: PetstoreClient) -> None:
    assert client.get_user(MISSING_USER).status_code == 404


@case(
    id="TC-USR-GET-003",
    title="A deleted user is gone (404)",
    priority="P1",
    requirement="RQ-USR-GET",
    risks=("R-09",),
)
def test_get_user_after_delete(client: PetstoreClient, user: dict[str, Any]) -> None:
    assert client.delete_user(user["username"]).status_code == 200
    assert client.get_user(user["username"]).status_code == 404


@case(
    id="TC-USR-GET-004",
    title="Password is not part of the user representation",
    priority="P1",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@pytest.mark.security
@known_bug("DEF-015")
def test_get_user_password_not_returned(client: PetstoreClient, user: dict[str, Any]) -> None:
    body = client.get_user(user["username"]).json()
    assert "password" not in body, body


@case(
    id="TC-USR-GET-005",
    title="Usernames with special characters are addressable (unicode, space, slash)",
    priority="P2",
    requirement="RQ-USR-GET",
    risks=("R-06",),
)
@pytest.mark.parametrize("username", ["кот", "sp ace", "a/b"], ids=["unicode", "space", "slash"])
def test_get_user_special_username(
    username: str, client: PetstoreClient, user_factory: Any
) -> None:
    user = user_factory(username=f"qa_{username}")
    got = client.get_user(user["username"])
    assert got.status_code == 200 and got.json()["username"] == user["username"]


# ----------------------------------------------------------------------------- PUT
@case(
    id="TC-USR-UPD-001",
    title="Update an existing user: 200, changes persisted",
    priority="P0",
    requirement="RQ-USR-UPD",
    risks=("R-05",),
)
def test_update_user_persists(client: PetstoreClient, user: dict[str, Any]) -> None:
    updated = {**user, "firstName": "Updated", "userStatus": 9}
    response = client.update_user(user["username"], updated)
    assert response.status_code == 200
    contract.assert_conforms(response, "put", "/user/{username}")
    got = client.get_user(user["username"]).json()
    assert (got["firstName"], got["userStatus"]) == ("Updated", 9)


@case(
    id="TC-USR-UPD-002",
    title="Update an unknown user → 404",
    priority="P0",
    requirement="RQ-USR-UPD",
    risks=("R-08",),
)
@pytest.mark.negative
def test_update_user_not_found(client: PetstoreClient, ids: RunIds) -> None:
    response = client.update_user(MISSING_USER, make_user(MISSING_USER, user_id=ids.next()))
    assert response.status_code == 404


@case(
    id="TC-USR-UPD-003",
    title="Update with an XML body is persisted",
    priority="P1",
    requirement="RQ-USR-UPD",
    risks=("R-16",),
)
def test_update_user_xml(client: PetstoreClient, user: dict[str, Any]) -> None:
    updated = {**user, "lastName": "XmlPut"}
    response = client.update_user(
        user["username"], xml_body("User", updated), content_type=contract.XML
    )
    assert response.status_code == 200
    assert client.get_user(user["username"]).json()["lastName"] == "XmlPut"


@case(
    id="TC-USR-UPD-004",
    title="Update with a form body (declared media type) is persisted",
    priority="P1",
    requirement="RQ-USR-UPD",
    risks=("R-16", "R-07"),
)
@known_bug("DEF-012")
def test_update_user_form(client: PetstoreClient, user: dict[str, Any]) -> None:
    form = {"id": user["id"], "username": user["username"], "firstName": "FormPut"}
    response = client.update_user(user["username"], form, content_type=contract.FORM)
    assert response.status_code < 500, response.text
    assert client.get_user(user["username"]).json()["firstName"] == "FormPut"


@case(
    id="TC-USR-UPD-005",
    title="Renaming via a different username in the body moves the record (I-2)",
    priority="P3",
    requirement="RQ-USR-UPD",
    risks=("R-20",),
)
def test_update_user_rename(
    client: PetstoreClient, user: dict[str, Any], ids: RunIds, cleanup: Any
) -> None:
    new_name = ids.username("renamed")
    cleanup(lambda: client.delete_user(new_name))
    assert client.update_user(user["username"], {**user, "username": new_name}).status_code == 200
    assert client.get_user(user["username"]).status_code == 404
    assert client.get_user(new_name).json()["firstName"] == user["firstName"]


@case(
    id="TC-USR-UPD-006",
    title="Missing body never yields 5xx",
    priority="P1",
    requirement="RQ-USR-UPD",
    risks=("R-07",),
)
@pytest.mark.negative
@known_bug("DEF-012")
def test_update_user_without_body(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.update_user(user["username"], None)
    assert response.status_code < 500, response.text


@case(
    id="TC-USR-UPD-007",
    title="Password is not echoed in the update response",
    priority="P1",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@pytest.mark.security
@known_bug("DEF-015")
def test_update_user_password_not_echoed(client: PetstoreClient, user: dict[str, Any]) -> None:
    body = client.update_user(user["username"], {**user, "password": "N3w!"}).json()
    assert "password" not in body, body


# ----------------------------------------------------------------------------- DELETE
@case(
    id="TC-USR-DEL-001",
    title="Delete an existing user: 2xx, then 404",
    priority="P0",
    requirement="RQ-USR-DEL",
    risks=("R-09",),
)
def test_delete_user_existing(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.delete_user(user["username"])
    assert 200 <= response.status_code < 300
    assert client.get_user(user["username"]).status_code == 404


@case(
    id="TC-USR-DEL-002",
    title="Delete an unknown user → 404 (declared by the contract)",
    priority="P1",
    requirement="RQ-USR-DEL",
    risks=("R-09",),
)
@pytest.mark.negative
@known_bug("DEF-011")
def test_delete_user_not_found(client: PetstoreClient) -> None:
    assert client.delete_user(MISSING_USER).status_code == 404


@case(
    id="TC-USR-DEL-003",
    title="Empty username does not match the route (405/404, never 200)",
    priority="P3",
    requirement="RQ-USR-DEL",
    risks=("R-08",),
)
@pytest.mark.negative
def test_delete_user_empty_username(client: PetstoreClient) -> None:
    response = client.api("DELETE", "/user/")
    assert response.status_code in (404, 405)
