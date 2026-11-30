"""Isolated — destructive to the pre-seeded records (pets 1–10, orders 1–3): identifier coercion
(DEF-009) and seed-dependent checks. Every test restores the seed record it touches so the
cases stay independent of each other and of their execution order."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.testing import Cleanup

pytestmark = [pytest.mark.functional, pytest.mark.destructive_to_seed]

SEED_PET = 1
SEED_ORDER = 1


@pytest.fixture
def seed_pet(client: PetstoreClient, cleanup: Cleanup) -> dict[str, Any]:
    """Seed pet 1 as stored right now; restored on teardown."""
    pet = client.get_pet(SEED_PET).json()
    assert pet["name"] == "Cat 1", "seed pet 1 was already modified — needs a fresh container"
    cleanup(lambda: client.update_pet(pet))
    return pet


@pytest.fixture
def seed_order(client: PetstoreClient, cleanup: Cleanup) -> dict[str, Any]:
    """Seed order 1 as stored right now; re-created on teardown."""
    order = client.get_order(SEED_ORDER).json()
    assert order["quantity"] == 100, "seed order 1 was already deleted — needs a fresh container"
    cleanup(lambda: client.place_order(order))
    return order


@case(
    id="TC-SED-001",
    title="id 1.5 must not be truncated to 1 and overwrite seed pet 1",
    priority="P1",
    requirement="RQ-STATE-INT",
    risks=("R-08",),
)
@pytest.mark.negative
@known_bug("DEF-009")
def test_float_id_does_not_overwrite(client: PetstoreClient, seed_pet: dict[str, Any]) -> None:
    response = client.add_pet({"id": 1.5, "name": "FLOAT", "photoUrls": []})
    assert response.status_code == 400, response.text
    assert client.get_pet(SEED_PET).json()["name"] == seed_pet["name"]


@case(
    id="TC-SED-002",
    title='id "1" (string) must not be coerced to 1 and overwrite seed pet 1',
    priority="P1",
    requirement="RQ-STATE-INT",
    risks=("R-08",),
)
@pytest.mark.negative
@known_bug("DEF-009")
def test_string_id_does_not_overwrite(client: PetstoreClient, seed_pet: dict[str, Any]) -> None:
    response = client.add_pet({"id": "1", "name": "STRID", "photoUrls": []})
    assert response.status_code == 400, response.text
    assert client.get_pet(SEED_PET).json()["name"] == seed_pet["name"]


@case(
    id="TC-SED-003",
    title="Deleting seed order 1 removes its quantity from inventory (I-1)",
    priority="P2",
    requirement="RQ-INV-GET",
    risks=("R-02",),
)
def test_delete_seed_order_updates_inventory(
    client: PetstoreClient, seed_order: dict[str, Any]
) -> None:
    before = client.get_inventory().json()
    assert client.delete_order(SEED_ORDER).status_code == 200
    after = client.get_inventory().json()
    assert after.get("placed", 0) == before.get("placed", 0) - seed_order["quantity"]


@case(
    id="TC-SED-004",
    title="PUT on a seed pet is persisted",
    priority="P2",
    requirement="RQ-PET-UPD",
    risks=("R-08",),
)
def test_update_seed_pet(client: PetstoreClient, seed_pet: dict[str, Any], ids: RunIds) -> None:
    new_name = ids.name("seed-updated")
    assert client.update_pet({**seed_pet, "name": new_name}).status_code == 200
    assert client.get_pet(SEED_PET).json()["name"] == new_name


@case(
    id="TC-SED-005",
    title="findByTags on the seed data: tag1 → pets {1, 4, 7}",
    priority="P3",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
def test_find_by_tags_on_seed(client: PetstoreClient, seed_pet: dict[str, Any]) -> None:
    assert sorted(p["id"] for p in client.find_pets_by_tags("tag1").json()) == [1, 4, 7]
