"""L2 Functional — DELETE /pet/{petId} (deletePet)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.testing import MISSING_ID

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-PET-DEL", "risks": ("R-09",)}


@case("TC-PET-DEL-001", "Delete an existing pet: 2xx, then 404", "P0")
def test_delete_pet_existing(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.delete_pet(pet["id"])
    assert 200 <= response.status_code < 300
    assert client.get_pet(pet["id"]).status_code == 404


@case("TC-PET-DEL-002", "Delete a non-existent pet \u2192 4xx (not a silent 200)", "P1")
@pytest.mark.negative
@known_bug("DEF-011")
def test_delete_pet_not_found(client: PetstoreClient) -> None:
    response = client.delete_pet(MISSING_ID)
    assert 400 <= response.status_code < 500, response.text


@case("TC-PET-DEL-003", "Delete with a non-integer petId \u2192 400", "P1", risks=("R-06",))
@pytest.mark.negative
def test_delete_pet_non_integer(client: PetstoreClient) -> None:
    assert client.delete_pet("abc").status_code == 400
