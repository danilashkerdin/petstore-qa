"""L2 Functional — PUT /pet (updatePet)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_pet
from petstore_qa.testing import INT64_MAX, MISSING_ID
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-PET-UPD", "risks": ("R-05",)}


@case("TC-PET-UPD-001", "Update an existing pet: 200, body conforms, changes persisted", "P0")
def test_update_pet_persists(client: PetstoreClient, pet: dict[str, Any], ids: RunIds) -> None:
    updated = {**pet, "name": ids.name("updated"), "status": "sold"}
    response = client.update_pet(updated)
    assert response.status_code == 200
    contract.assert_conforms(response, "put", "/pet")
    assert client.get_pet(pet["id"]).json() == {**updated, "tags": []}


@case("TC-PET-UPD-002", "Update with an XML body is persisted", "P1", risks=("R-16",))
def test_update_pet_xml(client: PetstoreClient, pet: dict[str, Any], ids: RunIds) -> None:
    updated = {**pet, "name": ids.name("xml-updated")}
    assert client.update_pet(xml_body("Pet", updated), content_type=contract.XML).status_code == 200
    assert client.get_pet(pet["id"]).json()["name"] == updated["name"]


@case("TC-PET-UPD-003", "Update with a form body is persisted", "P1", risks=("R-16",))
def test_update_pet_form(client: PetstoreClient, pet: dict[str, Any]) -> None:
    form = {"id": pet["id"], "name": "form-updated", "status": "available"}
    assert client.update_pet(form, content_type=contract.FORM).status_code == 200
    assert client.get_pet(pet["id"]).json()["name"] == "form-updated"


@case("TC-PET-UPD-004", "Response body equals the persisted state", "P1")
def test_update_pet_response_matches_storage(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.update_pet({**pet, "status": "pending"})
    assert response.json() == client.get_pet(pet["id"]).json()
    assert response.json()["status"] == "pending"


@case("TC-PET-UPD-005", "Update a non-existent pet \u2192 404", "P0", risks=("R-08",))
@pytest.mark.negative
def test_update_pet_not_found(client: PetstoreClient, ids: RunIds) -> None:
    assert client.update_pet(make_pet(MISSING_ID, name=ids.name("ghost"))).status_code == 404


@case(
    "TC-PET-UPD-006",
    "Update with int64 max id (missing) \u2192 404",
    "P2",
    risks=("R-15",),
)
@pytest.mark.negative
def test_update_pet_int64_max_not_found(client: PetstoreClient) -> None:
    assert client.update_pet(make_pet(INT64_MAX, name="ghost")).status_code == 404


@case(
    "TC-PET-UPD-007", "Update without id (optional field) never yields 5xx", "P1", risks=("R-07",)
)
@pytest.mark.negative
@known_bug("DEF-008")
def test_update_pet_without_id(client: PetstoreClient, pet: dict[str, Any]) -> None:
    body = {key: value for key, value in pet.items() if key != "id"}
    response = client.update_pet(body)
    assert response.status_code < 500, response.text
