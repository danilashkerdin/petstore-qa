"""L2 Functional — POST /store/order (placeOrder)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_order
from petstore_qa.testing import INT32_MAX, INT64_MAX, Cleanup
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-ORD-PLC", "risks": ("R-15",)}

SHIP_DATE = "2026-05-05T10:00:00.000Z"


def _place(client: PetstoreClient, pet_id: int, order_id: int | None = None, **fields: Any) -> Any:
    response = client.place_order(make_order(order_id, pet_id=pet_id, **fields))
    assert response.status_code == 200, response.text
    return response


@case(
    "TC-ORD-PLC-001", "Place a valid order: 200, body conforms, retrievable", "P0", risks=("R-02",)
)
def test_place_order_valid(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    response = _place(client, pet["id"], order_id, quantity=2, ship_date=SHIP_DATE)
    contract.assert_conforms(response, "post", "/store/order")
    assert response.json()["id"] == order_id
    assert client.get_order(order_id).json() == response.json()


@case("TC-ORD-PLC-002", "Place an order with an XML body", "P1", risks=("R-16",))
def test_place_order_xml(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    body = xml_body("Order", make_order(order_id, pet_id=pet["id"], quantity=1, complete=True))
    response = client.place_order(body, content_type=contract.XML)
    assert response.status_code == 200
    assert client.get_order(order_id).json()["complete"] is True


@case("TC-ORD-PLC-003", "Place an order with a form body", "P1", risks=("R-16",))
def test_place_order_form(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    form = {
        "id": order_id,
        "petId": pet["id"],
        "quantity": 4,
        "status": "placed",
        "complete": "true",
    }
    assert client.place_order(form, content_type=contract.FORM).status_code == 200
    assert client.get_order(order_id).json()["quantity"] == 4


@case("TC-ORD-PLC-004", "shipDate round-trips (RFC 3339, normalised to UTC)", "P2", risks=("R-06",))
def test_place_order_ship_date(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    assert (
        _place(client, pet["id"], order_id, ship_date=SHIP_DATE)
        .json()["shipDate"]
        .startswith("2026-05-05T10:00:00")
    )


@case("TC-ORD-PLC-005", "quantity int32 boundaries: max ok, max+1 \u2192 400", "P2")
@pytest.mark.negative
def test_place_order_quantity_boundaries(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    assert _place(client, pet["id"], order_id, quantity=INT32_MAX).json()["quantity"] == INT32_MAX
    too_big = client.place_order(make_order(ids.next(), pet_id=pet["id"], quantity=INT32_MAX + 1))
    assert too_big.status_code == 400


@case("TC-ORD-PLC-006", "petId int64 max is accepted (boundary)", "P3")
def test_place_order_pet_id_int64_max(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    assert _place(client, INT64_MAX, order_id).json()["petId"] == INT64_MAX


@case("TC-ORD-PLC-007", "Negative quantity is rejected (domain rule: quantity \u2265 1)", "P2")
@pytest.mark.negative
@known_bug("DEF-014")
def test_place_order_negative_quantity(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds
) -> None:
    response = client.place_order(make_order(ids.next(), pet_id=pet["id"], quantity=-5))
    assert 400 <= response.status_code < 500, response.text


@case("TC-ORD-PLC-008", "complete defaults to false when omitted", "P3", risks=("R-06",))
def test_place_order_complete_default(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    body = {"id": order_id, "petId": pet["id"], "quantity": 1, "status": "placed"}
    assert client.place_order(body).json()["complete"] is False


@case("TC-ORD-PLC-009", "Order without id is retrievable by the returned id", "P3", risks=("R-20",))
def test_place_order_without_id(
    client: PetstoreClient, pet: dict[str, Any], cleanup: Cleanup
) -> None:
    response = client.place_order({"petId": pet["id"], "quantity": 1, "status": "placed"})
    assert response.status_code == 200
    returned = response.json()["id"]
    cleanup(lambda: client.delete_order(returned))
    assert client.get_order(returned).json()["petId"] == pet["id"]


@case(
    "TC-ORD-PLC-010",
    "Form body without `complete` (optional field) never yields 5xx",
    "P1",
    risks=("R-07", "R-16"),
)
@pytest.mark.negative
@known_bug("DEF-012")
def test_place_order_form_without_complete(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    form = {"id": order_id, "petId": pet["id"], "quantity": 1, "status": "placed"}
    response = client.place_order(form, content_type=contract.FORM)
    assert response.status_code < 500, response.text


@case("TC-ORD-PLC-011", "Form body honours the supplied shipDate", "P3", risks=("R-23",))
@known_bug("DEF-028")
def test_place_order_form_ship_date(
    client: PetstoreClient, pet: dict[str, Any], ids: RunIds, cleanup: Cleanup
) -> None:
    order_id = ids.next()
    cleanup(lambda: client.delete_order(order_id))
    form = {
        "id": order_id,
        "petId": pet["id"],
        "quantity": 1,
        "status": "placed",
        "complete": "true",
        "shipDate": SHIP_DATE,
    }
    response = client.place_order(form, content_type=contract.FORM)
    assert response.status_code == 200
    assert response.json()["shipDate"].startswith("2026-05-05T10:00:00")


@case(
    "TC-ORD-PLC-012",
    "Two orders without id get distinct ids",
    "P3",
    risks=("R-20",),
)
@known_bug("DEF-027")
def test_place_order_without_id_unique(
    client: PetstoreClient, pet: dict[str, Any], cleanup: Cleanup
) -> None:
    first = client.place_order({"petId": pet["id"], "quantity": 1, "status": "placed"})
    second = client.place_order({"petId": pet["id"], "quantity": 7, "status": "placed"})
    for response in (first, second):
        cleanup(lambda response=response: client.delete_order(response.json()["id"]))
    assert first.json()["id"] != second.json()["id"], "orders without id collide"
    assert client.get_order(first.json()["id"]).json()["quantity"] == 1
