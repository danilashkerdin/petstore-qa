"""L2 Functional — GET /pet/{petId} (getPetById)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.testing import INT64_MAX, INT64_OVERFLOW, MISSING_ID, OWN, own

pytestmark = pytest.mark.functional


PET_ID_CLASSES: list[tuple[Any, int, str]] = [
    (OWN, 200, "valid"),
    (MISSING_ID, 404, "missing"),
    ("abc", 400, "non-integer"),
    ("1.5", 400, "float"),
    (INT64_OVERFLOW, 400, "int64-overflow"),
    (INT64_MAX, 404, "int64-max"),
    (-1, 404, "negative"),
    (0, 404, "zero"),
    ("0x1", 400, "hex"),
    ("1e3", 400, "exponent"),
]


@case(
    "TC-PET-GET-001",
    "Get an existing pet: 200 with the stored body",
    "P0",
    requirement="RQ-PET-GET",
    risks=("R-06",),
)
def test_get_pet_existing(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.get_pet(pet["id"])
    assert response.status_code == 200
    contract.assert_conforms(response, "get", "/pet/{petId}")
    assert response.json() == {**pet, "tags": []}


@case(
    "TC-PET-GET-002",
    "petId equivalence classes and int64 boundaries",
    "P0",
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
    response = client.get_pet(own(pet["id"], pet_id))
    assert response.status_code == expected, response.text
    if expected != 404:  # 404 bodies are plain text labelled JSON (DEF-016), tracked in L1
        assert not contract.body_violations(response)


@case(
    "TC-PET-GET-003", "A deleted pet is gone (404)", "P1", requirement="RQ-PET-GET", risks=("R-09",)
)
def test_get_pet_after_delete(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.delete_pet(pet["id"]).status_code == 200
    assert client.get_pet(pet["id"]).status_code == 404
