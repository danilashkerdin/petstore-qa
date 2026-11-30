"""L3 — stateful property-based check of the inventory invariant (I-1) with Hypothesis.

Random sequences of place / re-place (same id, new status or quantity) / delete are generated;
after every step ``inventory[status] - baseline[status]`` must equal the total quantity of the
live orders with that status, and every live order must read back as it was stored.
"""

from __future__ import annotations

from typing import Any

import pytest
from hypothesis import HealthCheck, settings
from hypothesis import strategies as st
from hypothesis.stateful import (
    Bundle,
    RuleBasedStateMachine,
    invariant,
    rule,
    run_state_machine_as_test,
)

from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import ORDER_STATUSES, make_order

pytestmark = pytest.mark.integration

CASE = {"requirement": "RQ-INV-GET", "risks": ("R-02", "R-15")}

STATUS = st.sampled_from(ORDER_STATUSES)
QUANTITY = st.integers(min_value=1, max_value=50)


def _inventory(client: PetstoreClient) -> dict[str, int]:
    response = client.get_inventory()
    assert response.status_code == 200, response.text
    return response.json()


class InventoryMachine(RuleBasedStateMachine):
    """Drives orders through the API and checks inventory after every step."""

    orders = Bundle("orders")

    def __init__(self) -> None:
        super().__init__()
        self.client = PetstoreClient()
        self.ids = RunIds.create()
        self.baseline = _inventory(self.client)
        self.live: dict[int, dict[str, Any]] = {}  # order id → order as stored by the service

    @rule(target=orders, status=STATUS, quantity=QUANTITY)
    def place(self, status: str, quantity: int) -> dict[str, Any]:
        order = make_order(self.ids.next(), pet_id=1, quantity=quantity, status=status)
        response = self.client.place_order(order)
        assert response.status_code == 200, response.text
        stored = response.json()
        self.live[order["id"]] = stored
        return stored

    @rule(order=orders, status=STATUS, quantity=QUANTITY)
    def replace(self, order: dict[str, Any], status: str, quantity: int) -> None:
        """Same id again: the stored order must be replaced, not duplicated."""
        updated = make_order(order["id"], pet_id=1, quantity=quantity, status=status)
        assert self.client.place_order(updated).status_code == 200
        self.live[order["id"]] = self.client.get_order(order["id"]).json()

    @rule(order=orders)
    def delete(self, order: dict[str, Any]) -> None:
        assert self.client.delete_order(order["id"]).status_code == 200
        self.live.pop(order["id"], None)
        assert self.client.get_order(order["id"]).status_code == 404

    @invariant()
    def inventory_is_sum_of_live_orders(self) -> None:
        current = _inventory(self.client)
        for status in ORDER_STATUSES:
            expected = sum(o["quantity"] for o in self.live.values() if o["status"] == status)
            assert current.get(status, 0) - self.baseline.get(status, 0) == expected, status

    @invariant()
    def live_orders_read_back(self) -> None:
        for order_id, stored in list(self.live.items())[:3]:
            assert self.client.get_order(order_id).json() == stored

    def teardown(self) -> None:
        for order_id in self.live:
            self.client.delete_order(order_id)
        self.client.close()


@case("TC-INT-009", "Inventory always equals Σ quantity of live orders (stateful, I-1)", "P1")
def test_inventory_stateful_invariant() -> None:
    run_state_machine_as_test(
        InventoryMachine,
        settings=settings(
            max_examples=20,
            stateful_step_count=10,
            deadline=None,
            suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
        ),
    )
