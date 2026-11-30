"""Security — robustness: malformed, mistyped, oversized and deeply structured input never
produces a 5xx (RFC 9110 §15.6.1) and never changes state unexpectedly."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import Tag, make_pet
from petstore_qa.testing import Cleanup

pytestmark = [pytest.mark.functional, pytest.mark.security]

Writer = Callable[[PetstoreClient, Any], Any]

WRITERS: dict[str, tuple[Writer, str | None]] = {
    # label → (how to send the body, defect when the service answers 5xx)
    "addPet": (lambda c, b: c.add_pet(b), None),
    "updatePet": (lambda c, b: c.update_pet(b), None),
    "placeOrder": (lambda c, b: c.place_order(b), None),
    "createUser": (lambda c, b: c.create_user(b), None),
    "updateUser": (lambda c, b: c.update_user("qa_robustness_user", b), None),
    "createWithList": (lambda c, b: c.create_users_with_list(b), None),
}


def _params(defects: dict[str, str] | None = None) -> list[Any]:
    defects = defects or {}
    return [
        pytest.param(label, id=label, marks=known_bug(defects[label]) if label in defects else ())
        for label in WRITERS
    ]


@case(
    id="TC-SEC-ROB-001",
    title="Malformed JSON on every writing operation → 4xx with the error envelope",
    priority="P1",
    requirement="RQ-ROB-5XX",
    risks=("R-07",),
)
@pytest.mark.negative
@pytest.mark.parametrize("label", _params())
def test_malformed_json(label: str, client: PetstoreClient) -> None:
    send, _ = WRITERS[label]
    response = send(client, b"{not json")
    assert 400 <= response.status_code < 500, response.text
    assert not contract.error_schema_errors(response.text)


@case(
    id="TC-SEC-ROB-002",
    title="JSON body declared with a wrong Content-Type → 400",
    priority="P2",
    requirement="RQ-ROB-5XX",
    risks=("R-07", "R-16"),
)
@pytest.mark.negative
def test_wrong_content_type_for_body(client: PetstoreClient) -> None:
    response = client.add_pet("<Pet><name>x</name></Pet>", content_type=contract.JSON)
    assert response.status_code == 400


@case(
    id="TC-SEC-ROB-003",
    title="JSON ``null`` body on every writing operation → 4xx",
    priority="P1",
    requirement="RQ-ROB-5XX",
    risks=("R-07",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "label",
    _params(
        {
            "placeOrder": "DEF-012",
            "createUser": "DEF-012",
            "updateUser": "DEF-012",
            "createWithList": "DEF-012",
        }
    ),
)
def test_null_body(label: str, client: PetstoreClient) -> None:
    send, _ = WRITERS[label]
    response = send(client, "null")
    assert 400 <= response.status_code < 500, f"{label}: {response.status_code} {response.text}"


@case(
    id="TC-SEC-ROB-004",
    title="Wrong JSON type (array/string/number where an object is expected) → 400",
    priority="P2",
    requirement="RQ-ROB-5XX",
    risks=("R-07",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "body", [b"[]", b'"str"', b"42", b"true"], ids=["array", "string", "number", "bool"]
)
def test_wrong_json_type(body: bytes, client: PetstoreClient) -> None:
    assert client.add_pet(body).status_code == 400


@case(
    id="TC-SEC-ROB-005",
    title="Deeply structured but valid body (1000 tags) is accepted without 5xx",
    priority="P3",
    requirement="RQ-ROB-5XX",
    risks=("R-18",),
)
def test_large_tag_array(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    pet = make_pet(pet_id, tags=[Tag(id=i, name=f"tag-{i}") for i in range(1000)])
    response = client.add_pet(pet)
    assert response.status_code == 200, response.text[:200]
    assert len(client.get_pet(pet_id).json()["tags"]) == 1000


@case(
    id="TC-SEC-ROB-006",
    title="Very long path and query values → 4xx (container limits), never 5xx",
    priority="P3",
    requirement="RQ-ROB-5XX",
    risks=("R-18",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "path",
    ["/api/v3/pet/" + "9" * 5000, "/api/v3/pet/findByStatus?status=" + "a" * 9000],
    ids=["long-path", "long-query"],
)
def test_oversized_request_target(path: str, client: PetstoreClient) -> None:
    response = client.request("GET", path)
    assert 400 <= response.status_code < 500, response.status_code
