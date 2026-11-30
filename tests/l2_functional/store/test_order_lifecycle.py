"""L2 Functional — GET and DELETE /store/order/{orderId}."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.testing import INT64_MAX, INT64_OVERFLOW, MISSING_ID, OWN, own

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-ORD-DEL", "risks": ("R-09",)}


ORDER_ID_CLASSES: list[tuple[Any, int, str]] = [
    (OWN, 200, "valid"),
    (MISSING_ID, 404, "missing"),
    ("abc", 400, "non-integer"),
    (INT64_OVERFLOW, 400, "int64-overflow"),
    (INT64_MAX, 404, "int64-max"),
    (-1, 404, "negative"),
    (0, 404, "zero"),
]


@case(
    "TC-ORD-GET-001",
    "Get an existing order: 200 with the stored body",
    "P0",
    requirement="RQ-ORD-GET",
    risks=("R-02",),
)
def test_get_order_existing(client: PetstoreClient, order: dict[str, Any]) -> None:
    response = client.get_order(order["id"])
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/store/order/{orderId}")
    assert response.json()["id"] == order["id"]


@case(
    "TC-ORD-GET-002",
    "orderId equivalence classes and int64 boundaries",
    "P0",
    requirement="RQ-ORD-GET",
    risks=("R-15", "R-11"),
    defects=("DEF-034",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    ("order_id", "expected"),
    [(v, s) for v, s, _ in ORDER_ID_CLASSES],
    ids=[i for _, _, i in ORDER_ID_CLASSES],
)
def test_get_order_id_classes(
    client: PetstoreClient, order: dict[str, Any], order_id: Any, expected: int
) -> None:
    response = client.get_order(own(order["id"], order_id))
    assert response.status_code == expected, response.text


@case("TC-ORD-GET-003", "A deleted order is gone (404)", "P1", requirement="RQ-ORD-GET")
def test_get_order_after_delete(client: PetstoreClient, order: dict[str, Any]) -> None:
    assert client.delete_order(order["id"]).status_code == 200
    assert client.get_order(order["id"]).status_code == 404


@case(
    "TC-ORD-DEL-001",
    "Delete existing order: 2xx no body, then 404 (any id)",
    "P0",
    defects=("DEF-034",),
)
def test_delete_order_existing(client: PetstoreClient, order: dict[str, Any]) -> None:
    response = client.delete_order(order["id"])
    assert 200 <= response.status_code < 300
    assert response.content == b""
    assert client.get_order(order["id"]).status_code == 404


@case("TC-ORD-DEL-002", "Delete a non-existent order \u2192 404 (declared by the contract)", "P1")
@pytest.mark.negative
@known_bug("DEF-011")
def test_delete_order_not_found(client: PetstoreClient) -> None:
    assert client.delete_order(MISSING_ID).status_code == 404


@case("TC-ORD-DEL-003", "Delete with a non-integer orderId \u2192 400", "P1", risks=("R-06",))
@pytest.mark.negative
def test_delete_order_non_integer(client: PetstoreClient) -> None:
    assert client.delete_order("abc").status_code == 400
