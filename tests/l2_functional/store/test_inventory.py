"""L2 Functional — GET /store/inventory (getInventory).

Interpretation I-1 (docs/03-risk-assessment.md): inventory = Σ quantity of orders per status,
seeded by orders 1–3 (placed 100, approved 50, delivered 50). Tests assert deltas, never totals.
"""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.testing import OrderFactory

pytestmark = pytest.mark.functional


def _inventory(client: PetstoreClient) -> dict[str, int]:
    response = client.get_inventory()
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/store/inventory")
    return response.json()


def _delta(before: dict[str, int], after: dict[str, int], status: str) -> int:
    return after.get(status, 0) - before.get(status, 0)


@case(
    id="TC-INV-001",
    title="Inventory is a map of status → integer containing the enum keys",
    priority="P0",
    requirement="RQ-INV-GET",
    risks=("R-02",),
)
def test_inventory_shape(client: PetstoreClient) -> None:
    inventory = _inventory(client)
    assert {"placed", "approved", "delivered"} <= set(inventory)
    assert all(isinstance(v, int) for v in inventory.values())


@case(
    id="TC-INV-002",
    title="Placing an order increases its status by the order quantity (I-1)",
    priority="P0",
    requirement="RQ-INV-GET",
    risks=("R-02", "R-15"),
)
def test_inventory_delta_on_place(
    client: PetstoreClient, order_factory: OrderFactory, pet: dict[str, Any]
) -> None:
    before = _inventory(client)
    order_factory(pet_id=pet["id"], quantity=3, status="approved")
    assert _delta(before, _inventory(client), "approved") == 3


@case(
    id="TC-INV-003",
    title="Deleting the order decreases its status back (I-1; contract wording is DEF-031)",
    priority="P1",
    requirement="RQ-INV-GET",
    risks=("R-02",),
    defects=("DEF-031",),
)
def test_inventory_delta_on_delete(
    client: PetstoreClient, order_factory: OrderFactory, pet: dict[str, Any]
) -> None:
    order = order_factory(pet_id=pet["id"], quantity=2, status="delivered")
    before = _inventory(client)
    assert client.delete_order(order["id"]).status_code == 200
    assert _delta(before, _inventory(client), "delivered") == -2


@case(
    id="TC-INV-004",
    title="Inventory stays consistent across a sequence of mixed orders",
    priority="P1",
    requirement="RQ-INV-GET",
    risks=("R-02", "R-15"),
)
def test_inventory_sequence(
    client: PetstoreClient, order_factory: OrderFactory, pet: dict[str, Any]
) -> None:
    before = _inventory(client)
    placed = [order_factory(pet_id=pet["id"], quantity=q, status="placed") for q in (1, 2)]
    approved = order_factory(pet_id=pet["id"], quantity=5, status="approved")
    mid = _inventory(client)
    assert (_delta(before, mid, "placed"), _delta(before, mid, "approved")) == (3, 5)
    assert client.delete_order(placed[0]["id"]).status_code == 200
    assert client.delete_order(approved["id"]).status_code == 200
    after = _inventory(client)
    assert (_delta(before, after, "placed"), _delta(before, after, "approved")) == (2, 0)
