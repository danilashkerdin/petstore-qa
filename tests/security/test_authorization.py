"""Security — authorization: the security schemes declared by the contract must be enforced.

Pet operations require ``petstore_auth``, ``getInventory`` requires ``api_key``, user management
is "only for the logged in user". Without valid credentials such calls must be rejected with
401/403 and must not change state.
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_pet
from petstore_qa.testing import Cleanup

pytestmark = [pytest.mark.functional, pytest.mark.security]

GARBAGE_BEARER = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.garbage.signature"}
GARBAGE_KEY = {"api_key": "not-a-real-key"}


@case(
    id="TC-SEC-AUTHZ-001",
    title="getPetById without credentials → 401/403",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_get_pet_requires_auth(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.get_pet(pet["id"]).status_code in (401, 403)


@case(
    id="TC-SEC-AUTHZ-002",
    title="addPet without OAuth token → 401/403 and nothing is created",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_add_pet_requires_auth(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    response = client.add_pet(make_pet(pet_id, name="unauthorized"))
    assert response.status_code in (401, 403), response.text
    assert client.get_pet(pet_id).status_code == 404


@case(
    id="TC-SEC-AUTHZ-003",
    title="getInventory without api_key → 401/403",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_inventory_requires_api_key(client: PetstoreClient) -> None:
    assert client.get_inventory().status_code in (401, 403)


@case(
    id="TC-SEC-AUTHZ-004",
    title="getInventory with an invalid api_key → 401/403",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_inventory_rejects_invalid_api_key(client: PetstoreClient) -> None:
    assert client.get_inventory(headers=GARBAGE_KEY).status_code in (401, 403)


@case(
    id="TC-SEC-AUTHZ-005",
    title="createUser without a logged-in session → 401/403",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_create_user_requires_session(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    username = ids.username()
    cleanup(lambda: client.delete_user(username))
    response = client.create_user({"username": username})
    assert response.status_code in (401, 403), response.text
    assert client.get_user(username).status_code == 404


@case(
    id="TC-SEC-AUTHZ-006",
    title="DELETE /user/{name} without a session → 401/403 and the user survives",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_delete_user_requires_session(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.delete_user(user["username"])
    assert response.status_code in (401, 403), response.text
    assert client.get_user(user["username"]).status_code == 200


@case(
    id="TC-SEC-AUTHZ-007",
    title="A garbage Bearer token is rejected like no token",
    priority="P0",
    requirement="RQ-SEC-AUTHZ",
    risks=("R-04",),
)
@known_bug("DEF-003")
def test_garbage_bearer_rejected(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    response = client.add_pet(make_pet(pet_id, name="garbage-token"), headers=GARBAGE_BEARER)
    assert response.status_code in (401, 403), response.text
