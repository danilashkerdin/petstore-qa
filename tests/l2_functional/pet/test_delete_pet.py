"""L2 Functional — DELETE /pet/{petId} (deletePet)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.functional

MISSING_ID = 9_876_543_210


@case(
    id="TC-PET-DEL-001",
    title="Delete an existing pet: 2xx, then 404",
    priority="P0",
    requirement="RQ-PET-DEL",
    risks=("R-09",),
)
def test_delete_pet_existing(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.delete_pet(pet["id"])
    assert 200 <= response.status_code < 300
    assert client.get_pet(pet["id"]).status_code == 404


@case(
    id="TC-PET-DEL-002",
    title="Delete a non-existent pet → 4xx (not a silent 200)",
    priority="P1",
    requirement="RQ-PET-DEL",
    risks=("R-09",),
)
@pytest.mark.negative
@known_bug("DEF-011")
def test_delete_pet_not_found(client: PetstoreClient) -> None:
    response = client.delete_pet(MISSING_ID)
    assert 400 <= response.status_code < 500, response.text


@case(
    id="TC-PET-DEL-003",
    title="Delete with a non-integer petId → 400",
    priority="P1",
    requirement="RQ-PET-DEL",
    risks=("R-06",),
)
@pytest.mark.negative
def test_delete_pet_non_integer(client: PetstoreClient) -> None:
    assert client.delete_pet("abc").status_code == 400


@case(
    id="TC-PET-DEL-004",
    title="Delete with the api_key header declared by the contract",
    priority="P3",
    requirement="RQ-PET-DEL",
    risks=("R-04",),
)
def test_delete_pet_with_api_key(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert 200 <= client.delete_pet(pet["id"], api_key="special-key").status_code < 300
