"""L2 Functional — POST /pet/{petId} (updatePetWithForm): name × status pairwise."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.testing import MISSING_ID, PetFactory

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-PET-FRM", "risks": ("R-05",)}


@pytest.fixture
def rich_pet(pet_factory: PetFactory, ids: RunIds) -> dict[str, Any]:
    """A pet with every field set, so partial updates can be checked for data loss."""
    return pet_factory(
        status="sold",
        category={"id": 3, "name": "Lions"},
        tags=[{"id": ids.next(), "name": ids.tag()}],
        photoUrls=["https://example.com/a.jpg", "https://example.com/b.jpg"],
    )


@case("TC-PET-FRM-001", "Update name and status: persisted, other fields intact", "P0")
def test_form_update_name_and_status(client: PetstoreClient, rich_pet: dict[str, Any]) -> None:
    response = client.update_pet_with_form(rich_pet["id"], name="renamed", status="available")
    assert response.status_code == 200
    got = client.get_pet(rich_pet["id"]).json()
    assert (got["name"], got["status"]) == ("renamed", "available")
    assert got["category"] == rich_pet["category"]
    assert got["tags"] == rich_pet["tags"]
    assert got["photoUrls"] == rich_pet["photoUrls"]


@case("TC-PET-FRM-002", "Update only name: status must be preserved (partial update)", "P1")
@known_bug("DEF-010")
def test_form_update_name_only_keeps_status(
    client: PetstoreClient, rich_pet: dict[str, Any]
) -> None:
    response = client.update_pet_with_form(rich_pet["id"], name="only-name")
    assert response.status_code == 200
    assert client.get_pet(rich_pet["id"]).json().get("status") == "sold"


@case(
    "TC-PET-FRM-003",
    "Update only status: accepted, name preserved",
    "P2",
)
@known_bug("DEF-023")
def test_form_update_status_only(client: PetstoreClient, rich_pet: dict[str, Any]) -> None:
    response = client.update_pet_with_form(rich_pet["id"], status="available")
    assert response.status_code == 200
    got = client.get_pet(rich_pet["id"]).json()
    assert (got["name"], got["status"]) == (rich_pet["name"], "available")


@case(
    "TC-PET-FRM-004", "No parameters at all \u2192 4xx (nothing to update)", "P3", risks=("R-07",)
)
@pytest.mark.negative
def test_form_update_no_params(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.update_pet_with_form(pet["id"])
    assert 400 <= response.status_code < 500, response.text


@case("TC-PET-FRM-005", "Non-existent pet \u2192 404", "P1", risks=("R-08",))
@pytest.mark.negative
def test_form_update_not_found(client: PetstoreClient) -> None:
    assert client.update_pet_with_form(MISSING_ID, name="x", status="available").status_code == 404
