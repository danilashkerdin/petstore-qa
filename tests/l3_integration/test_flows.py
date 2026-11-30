"""L3 Integration — end-to-end business flows across resources.

Inventory semantics follow interpretation I-1: Σ quantity of orders per status (asserted as deltas).
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_user
from petstore_qa.testing import OrderFactory, PetFactory, UserFactory

pytestmark = pytest.mark.integration


def _inventory_delta(client: PetstoreClient, before: dict[str, int], status: str) -> int:
    return client.get_inventory().json().get(status, 0) - before.get(status, 0)


# ----------------------------------------------------------------------------- catalog → store
@case(
    id="TC-INT-001",
    title="Catalog → order → inventory: order placement/deletion moves inventory by quantity (I-1)",
    priority="P0",
    requirement="RQ-INV-GET",
    risks=("R-02", "R-15"),
    defects=("DEF-031",),
)
def test_pet_order_inventory_flow(
    client: PetstoreClient, pet_factory: PetFactory, order_factory: OrderFactory
) -> None:
    pet = pet_factory(status="available")
    before = client.get_inventory().json()

    order = order_factory(pet_id=pet["id"], quantity=3, status="placed")
    assert client.get_order(order["id"]).json()["petId"] == pet["id"]
    assert _inventory_delta(client, before, "placed") == 3

    assert client.delete_order(order["id"]).status_code == 200
    assert client.get_order(order["id"]).status_code == 404
    assert _inventory_delta(client, before, "placed") == 0


@case(
    id="TC-INT-002",
    title="Pet lifecycle across media types: JSON → XML → form → upload → findByStatus → delete",
    priority="P1",
    requirement="RQ-PET-UPD",
    risks=("R-05", "R-16"),
)
def test_pet_lifecycle_across_media_types(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.update_pet({**pet, "status": "pending"}, accept=contract.XML).status_code == 200
    assert client.get_pet(pet["id"], accept=contract.XML).status_code == 200
    assert (
        client.update_pet_with_form(pet["id"], name="flow-name", status="sold").status_code == 200
    )
    assert client.upload_image(pet["id"]).status_code == 200

    got = client.get_pet(pet["id"]).json()
    assert (got["name"], got["status"]) == ("flow-name", "sold")
    assert pet["id"] in [p["id"] for p in client.find_pets_by_status("sold").json()]
    assert pet["id"] not in [p["id"] for p in client.find_pets_by_status("available").json()]

    assert client.delete_pet(pet["id"]).status_code == 200
    assert client.get_pet(pet["id"]).status_code == 404


@case(
    id="TC-INT-003",
    title="User lifecycle: create → get → login → logout → update → delete → 404",
    priority="P0",
    requirement="RQ-USR-UPD",
    risks=("R-01", "R-09"),
)
def test_user_lifecycle_flow(client: PetstoreClient, user: dict[str, Any]) -> None:
    assert client.get_user(user["username"]).json()["username"] == user["username"]
    assert client.login(user["username"], user["password"]).status_code == 200
    assert client.logout().status_code == 200
    assert client.update_user(user["username"], {**user, "firstName": "Flow"}).status_code == 200
    assert client.get_user(user["username"]).json()["firstName"] == "Flow"
    assert client.delete_user(user["username"]).status_code == 200
    assert client.get_user(user["username"]).status_code == 404


@case(
    id="TC-INT-004",
    title="Batch users: createWithList(3) → update one, delete one → the third is intact",
    priority="P1",
    requirement="RQ-USR-LST",
    risks=("R-05",),
)
def test_batch_users_flow(client: PetstoreClient, ids: RunIds) -> None:
    users = [make_user(ids.username(), user_id=ids.next()) for _ in range(3)]
    try:
        assert client.create_users_with_list(users).status_code == 200
        updated, deleted, intact = users
        assert (
            client.update_user(updated["username"], {**updated, "lastName": "Changed"}).status_code
            == 200
        )
        assert client.delete_user(deleted["username"]).status_code == 200
        assert client.get_user(updated["username"]).json()["lastName"] == "Changed"
        assert client.get_user(deleted["username"]).status_code == 404
        assert client.get_user(intact["username"]).json() == intact
    finally:
        for user in users:
            client.delete_user(user["username"])


@case(
    id="TC-INT-005",
    title="Two orders for the same pet are independent: deleting one leaves the other",
    priority="P2",
    requirement="RQ-ORD-DEL",
    risks=("R-09",),
)
def test_orders_are_independent(
    client: PetstoreClient, pet: dict[str, Any], order_factory: OrderFactory
) -> None:
    first = order_factory(pet_id=pet["id"], quantity=1)
    second = order_factory(pet_id=pet["id"], quantity=2)
    assert client.delete_order(first["id"]).status_code == 200
    assert client.get_order(first["id"]).status_code == 404
    assert client.get_order(second["id"]).json()["quantity"] == 2


@case(
    id="TC-INT-006",
    title="Search stays consistent with updates: new status finds the pet, old status does not",
    priority="P1",
    requirement="RQ-PET-FBS",
    risks=("R-14",),
)
def test_search_consistency_after_update(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert pet["id"] in [p["id"] for p in client.find_pets_by_status("available").json()]
    assert client.update_pet({**pet, "status": "pending"}).status_code == 200
    assert pet["id"] in [p["id"] for p in client.find_pets_by_status("pending").json()]
    assert pet["id"] not in [p["id"] for p in client.find_pets_by_status("available").json()]


@case(
    id="TC-INT-007",
    title="Inventory after five mixed orders equals the sum of the deltas",
    priority="P1",
    requirement="RQ-INV-GET",
    risks=("R-02", "R-15"),
)
def test_inventory_mixed_sequence(
    client: PetstoreClient, pet: dict[str, Any], order_factory: OrderFactory
) -> None:
    before = client.get_inventory().json()
    plan = [("placed", 1), ("placed", 2), ("approved", 3), ("delivered", 4), ("approved", 5)]
    orders = [order_factory(pet_id=pet["id"], quantity=q, status=s) for s, q in plan]
    after = client.get_inventory().json()
    for status in {s for s, _ in plan}:
        expected = sum(q for s, q in plan if s == status)
        assert after.get(status, 0) - before.get(status, 0) == expected, status
    for order in orders[::2]:  # delete some, re-check
        client.delete_order(order["id"])
    after2 = client.get_inventory().json()
    deleted = sum(o["quantity"] for o in orders[::2])
    assert (
        sum(after2.get(s, 0) for s in after2) - sum(before.get(s, 0) for s in before)
        == sum(q for _, q in plan) - deleted
    )


@case(
    id="TC-INT-008",
    title="Renaming a user keeps the data attached to the new name (I-2)",
    priority="P3",
    requirement="RQ-USR-UPD",
    risks=("R-20",),
)
def test_user_rename_flow(
    client: PetstoreClient, user: dict[str, Any], ids: RunIds, user_factory: UserFactory
) -> None:
    new_name = ids.username("renamed")
    try:
        assert (
            client.update_user(
                user["username"], {**user, "username": new_name, "phone": "+1-555-9999"}
            ).status_code
            == 200
        )
        assert client.get_user(user["username"]).status_code == 404
        renamed = client.get_user(new_name).json()
        assert (renamed["email"], renamed["phone"]) == (user["email"], "+1-555-9999")
    finally:
        client.delete_user(new_name)
