"""L0 Smoke — the critical path through all three resources. Must stay green on every push (< 60 s).

Every test owns its data (unique ids), cleans up after itself and never touches seed records.
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import Order, Pet, User, make_order, make_user
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.smoke


@case(
    "TC-SMOKE-001",
    "Service is up and answers GET /pet/{id}",
    "P0",
    requirement="RQ-PET-GET",
    risks=("R-10",),
)
def test_service_is_up(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.get_pet(pet["id"])
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/pet/{petId}")
    assert Pet.model_validate(response.json()).id == pet["id"]


@case(
    "TC-SMOKE-002",
    "Deployed contract equals the frozen snapshot (no drift)",
    "P0",
    requirement="RQ-SPEC-DRIFT",
    risks=("R-10",),
)
def test_contract_is_not_drifted(client: PetstoreClient) -> None:
    response = client.api("GET", "/openapi.json")
    assert response.status_code == 200
    assert contract.sha256_hex(response.content) == contract.spec_sha256()


@case(
    "TC-SMOKE-003",
    "Pet lifecycle: add \u2192 get \u2192 update \u2192 find \u2192 delete",
    "P0",
    requirement="RQ-PET-ADD",
    risks=("R-05", "R-09"),
)
def test_pet_lifecycle(client: PetstoreClient, pet: dict[str, Any]) -> None:
    updated = {**pet, "name": pet["name"] + "-updated", "status": "sold"}
    assert client.update_pet(updated).status_code == 200

    got = client.get_pet(pet["id"])
    assert got.status_code == 200
    assert got.json()["name"] == updated["name"]

    found = client.find_pets_by_status("sold")
    assert found.status_code == 200
    assert pet["id"] in [p["id"] for p in found.json()]

    assert client.delete_pet(pet["id"]).status_code == 200
    assert client.get_pet(pet["id"]).status_code == 404


@case(
    "TC-SMOKE-004",
    "Pet in XML: XML body in, Accept: application/xml out",
    "P1",
    requirement="RQ-PET-ADD",
    risks=("R-16",),
)
def test_pet_xml_round_trip(client: PetstoreClient, ids: RunIds) -> None:
    pet_id = ids.next()
    body = xml_body(
        "Pet",
        {
            "id": pet_id,
            "name": ids.name("xml-pet"),
            "photoUrls": ["https://x/1.jpg"],
            "status": "pending",
        },
    )
    added = client.add_pet(body, content_type=contract.XML)
    try:
        assert added.status_code == 200
        got = client.get_pet(pet_id, accept=contract.XML)
        assert got.status_code == 200
        contract.assert_conforms(got, "get", "/pet/{petId}")
    finally:
        client.delete_pet(pet_id)


@case(
    "TC-SMOKE-005",
    "Order lifecycle: place \u2192 get \u2192 delete \u2192 404",
    "P0",
    requirement="RQ-ORD-PLC",
    risks=("R-09",),
)
def test_order_lifecycle(client: PetstoreClient, pet: dict[str, Any]) -> None:
    placed = client.place_order(make_order(None, pet_id=pet["id"], quantity=2, status="placed"))
    assert placed.status_code == 200
    order_id = Order.model_validate(placed.json()).id
    assert order_id is not None

    got = client.get_order(order_id)
    assert got.status_code == 200
    contract.assert_conforms(got, "get", "/store/order/{orderId}")

    assert client.delete_order(order_id).status_code == 200
    assert client.get_order(order_id).status_code == 404


@case(
    "TC-SMOKE-006",
    "Inventory returns a map status \u2192 integer",
    "P0",
    requirement="RQ-INV-GET",
    risks=("R-02",),
)
def test_inventory_shape(client: PetstoreClient) -> None:
    response = client.get_inventory()
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/store/inventory")
    assert all(isinstance(k, str) and isinstance(v, int) for k, v in response.json().items())


@case(
    "TC-SMOKE-007",
    "User lifecycle: create \u2192 get \u2192 update \u2192 delete \u2192 404",
    "P0",
    requirement="RQ-USR-CRT",
    risks=("R-01", "R-09"),
)
def test_user_lifecycle(client: PetstoreClient, user: dict[str, Any]) -> None:
    got = client.get_user(user["username"])
    assert got.status_code == 200
    assert User.model_validate(got.json()).username == user["username"]

    assert client.update_user(user["username"], {**user, "firstName": "Updated"}).status_code == 200
    assert client.get_user(user["username"]).json()["firstName"] == "Updated"

    assert client.delete_user(user["username"]).status_code == 200
    assert client.get_user(user["username"]).status_code == 404


@case("TC-SMOKE-008", "login \u2192 logout", "P0", requirement="RQ-USR-LOG", risks=("R-03",))
def test_login_logout(client: PetstoreClient, user: dict[str, Any]) -> None:
    login = client.login(user["username"], user["password"])
    assert login.status_code == 200
    assert "X-Rate-Limit" in login.headers
    assert client.logout().status_code == 200


@case(
    "TC-SMOKE-009",
    "createWithList(2) \u2192 both users readable",
    "P1",
    requirement="RQ-USR-LST",
    risks=("R-01",),
)
def test_create_with_list(client: PetstoreClient, ids: RunIds) -> None:
    users = [make_user(ids.username()) for _ in range(2)]
    try:
        created = client.create_users_with_list(users)
        assert created.status_code == 200
        for user in users:
            assert client.get_user(user["username"]).status_code == 200
    finally:
        for user in users:
            client.delete_user(user["username"])


@case(
    "TC-SMOKE-010",
    "uploadImage \u2192 200 with a JSON body",
    "P1",
    requirement="RQ-PET-UPL",
    risks=("R-22",),
)
def test_upload_image(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.upload_image(pet["id"])
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(contract.JSON)
    assert isinstance(response.json(), dict)
