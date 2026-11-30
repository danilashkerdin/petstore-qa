"""Isolated — poison: orders with a missing or non-enum ``status`` break or pollute inventory
(DEF-004 critical, DEF-007 major). Each test cleans up the offending order so the container
stays usable for the remaining cases."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import ORDER_STATUSES

pytestmark = [pytest.mark.functional, pytest.mark.poison]


def _inventory(client: PetstoreClient) -> Any:
    return client.get_inventory()


@case(
    id="TC-PSN-006",
    title="Order without status is rejected or at least keeps inventory available",
    priority="P0",
    requirement="RQ-STATE-INT",
    risks=("R-02",),
)
@pytest.mark.negative
@known_bug("DEF-004")
def test_order_without_status_keeps_inventory(client: PetstoreClient, ids: RunIds) -> None:
    order_id = ids.next()
    try:
        response = client.place_order({"id": order_id, "petId": 1, "quantity": 1})
        assert response.status_code >= 400 or _inventory(client).status_code == 200, response.text
        assert _inventory(client).status_code == 200, "inventory is broken for everybody"
    finally:
        client.delete_order(order_id)
    assert _inventory(client).status_code == 200, (
        "inventory did not recover after deleting the order"
    )


@case(
    id="TC-PSN-007",
    title="Order with a status outside the enum does not create junk inventory keys",
    priority="P1",
    requirement="RQ-INV-GET",
    risks=("R-02",),
)
@pytest.mark.negative
@known_bug("DEF-007")
def test_order_bogus_status_inventory_keys(client: PetstoreClient, ids: RunIds) -> None:
    order_id = ids.next()
    try:
        client.place_order({"id": order_id, "petId": 1, "quantity": 1, "status": "zzz"})
        assert set(_inventory(client).json()) <= set(ORDER_STATUSES)
    finally:
        client.delete_order(order_id)


@case(
    id="TC-PSN-014",
    title="Order with a status outside the enum is rejected (405 Invalid input)",
    priority="P1",
    requirement="RQ-ORD-PLC",
    risks=("R-02", "R-06"),
)
@pytest.mark.negative
@known_bug("DEF-007")
def test_order_bogus_status_rejected(client: PetstoreClient, ids: RunIds) -> None:
    order_id = ids.next()
    try:
        response = client.place_order({"id": order_id, "petId": 1, "quantity": 1, "status": "zzz"})
        assert response.status_code in (400, 405), response.text
    finally:
        client.delete_order(order_id)


@case(
    id="TC-PSN-015",
    title="On a clean container the inventory keys are exactly the enum",
    priority="P2",
    requirement="RQ-INV-GET",
    risks=("R-02",),
)
def test_inventory_keys_are_enum(client: PetstoreClient) -> None:
    assert set(_inventory(client).json()) <= set(ORDER_STATUSES)
