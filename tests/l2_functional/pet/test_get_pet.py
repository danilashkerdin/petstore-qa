"""L2 Functional — GET /pet/{petId} (getPetById)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.functional

INT64_MAX = 9_223_372_036_854_775_807
MISSING_ID = 9_876_543_210
OWN = object()  # sentinel: replaced by the id of the pet owned by the test

PET_ID_CLASSES: list[tuple[Any, int, str]] = [
    (OWN, 200, "valid"),
    (MISSING_ID, 404, "missing"),
    ("abc", 400, "non-integer"),
    ("1.5", 400, "float"),
    ("9223372036854775808", 400, "int64-overflow"),
    (INT64_MAX, 404, "int64-max"),
    (-1, 404, "negative"),
    (0, 404, "zero"),
    ("0x1", 400, "hex"),
    ("1e3", 400, "exponent"),
]


@case(
    id="TC-PET-GET-001",
    title="Get an existing pet: 200 with the stored body",
    priority="P0",
    requirement="RQ-PET-GET",
    risks=("R-06",),
)
def test_get_pet_existing(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.get_pet(pet["id"])
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/pet/{petId}")
    assert response.json() == {**pet, "tags": []}


@case(
    id="TC-PET-GET-002",
    title="petId equivalence classes and int64 boundaries",
    priority="P0",
    requirement="RQ-PET-GET",
    risks=("R-15",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    ("pet_id", "expected"),
    [(v, s) for v, s, _ in PET_ID_CLASSES],
    ids=[i for _, _, i in PET_ID_CLASSES],
)
def test_get_pet_id_classes(
    client: PetstoreClient, pet: dict[str, Any], pet_id: Any, expected: int
) -> None:
    response = client.get_pet(pet["id"] if pet_id is OWN else pet_id)
    assert response.status_code == expected, response.text
    if expected != 404:  # 404 bodies are plain text labelled JSON (DEF-016), tracked in L1
        assert not contract.body_violations(response)


@case(
    id="TC-PET-GET-003",
    title="A deleted pet is gone (404)",
    priority="P1",
    requirement="RQ-PET-GET",
    risks=("R-09",),
)
def test_get_pet_after_delete(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.delete_pet(pet["id"]).status_code == 200
    assert client.get_pet(pet["id"]).status_code == 404


@case(
    id="TC-PET-GET-004",
    title="Leading zeros in petId resolve to the same pet (lenient parsing, observation)",
    priority="P3",
    requirement="RQ-PET-GET",
    risks=("R-08",),
)
def test_get_pet_leading_zeros(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.get_pet(f"0{pet['id']}").status_code == 200


@case(
    id="TC-PET-GET-005",
    title="api_key header declared by the contract is accepted",
    priority="P3",
    requirement="RQ-PET-GET",
    risks=("R-04",),
)
def test_get_pet_with_api_key(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.get_pet(pet["id"], headers={"api_key": "any"}).status_code == 200
