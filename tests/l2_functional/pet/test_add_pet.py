"""L2 Functional — POST /pet (addPet)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import Category, Tag, make_pet
from petstore_qa.testing import INT64_MAX, Cleanup
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-PET-ADD", "risks": ("R-06",)}


@case("TC-PET-ADD-001", "Add a valid pet: 200, body conforms, retrievable", "P0")
def test_add_valid_pet(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet = make_pet(ids.next(), name=ids.name("dog"))
    cleanup(lambda: client.delete_pet(pet["id"]))
    response = client.add_pet(pet)
    assert response.status_code == 200
    contract.assert_conforms(response, "post", "/pet")
    assert client.get_pet(pet["id"]).json() == {**pet, "tags": []}


@case("TC-PET-ADD-002", "Add a pet with an XML body", "P1", risks=("R-16",))
def test_add_pet_xml_body(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet = make_pet(ids.next(), name=ids.name("xml"))
    cleanup(lambda: client.delete_pet(pet["id"]))
    response = client.add_pet(xml_body("Pet", pet), content_type=contract.XML)
    assert response.status_code == 200
    assert client.get_pet(pet["id"]).json()["name"] == pet["name"]


@case("TC-PET-ADD-003", "Add a pet with a form body (declared media type)", "P1", risks=("R-16",))
def test_add_pet_form_body(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    response = client.add_pet(
        {"id": pet_id, "name": ids.name("form"), "status": "available"}, content_type=contract.FORM
    )
    assert response.status_code == 200
    got = client.get_pet(pet_id)
    assert got.status_code == 200 and got.json()["name"] == response.json()["name"]


@case("TC-PET-ADD-004", "Nested category and tags are echoed and persisted", "P1")
def test_add_pet_nested_fields(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet = make_pet(
        ids.next(), category=Category(id=5, name="Dogs"), tags=[Tag(id=ids.next(), name=ids.tag())]
    )
    cleanup(lambda: client.delete_pet(pet["id"]))
    response = client.add_pet(pet)
    assert response.status_code == 200
    assert response.json()["category"] == {"id": 5, "name": "Dogs"}
    assert client.get_pet(pet["id"]).json()["tags"] == pet["tags"]


@case("TC-PET-ADD-005", "Unicode name round-trips unchanged", "P2")
def test_add_pet_unicode_name(client: PetstoreClient, pet_factory: Any) -> None:
    pet = pet_factory(name="кот 🐈 naïve")
    assert client.get_pet(pet["id"]).json()["name"] == "кот 🐈 naïve"


@case("TC-PET-ADD-006", "int64 max id is accepted (upper boundary)", "P2", risks=("R-15",))
def test_add_pet_int64_max_id(client: PetstoreClient, cleanup: Cleanup) -> None:
    cleanup(lambda: client.delete_pet(INT64_MAX))
    response = client.add_pet(make_pet(INT64_MAX, name="maxint"))
    assert response.status_code == 200
    assert client.get_pet(INT64_MAX).status_code == 200


@case("TC-PET-ADD-007", "photoUrls must be an array \u2192 400 for a string", "P1")
@pytest.mark.negative
def test_add_pet_photo_urls_not_array(client: PetstoreClient, ids: RunIds) -> None:
    response = client.add_pet({"id": ids.next(), "name": "x", "photoUrls": "not-a-list"})
    assert response.status_code == 400


@case("TC-PET-ADD-008", "id omitted (optional field) never yields 5xx", "P1", risks=("R-07",))
@pytest.mark.negative
@known_bug("DEF-008")
def test_add_pet_without_id(client: PetstoreClient, cleanup: Cleanup, ids: RunIds) -> None:
    response = client.add_pet({"name": ids.name("noid"), "photoUrls": ["https://x/1.jpg"]})
    assert response.status_code < 500, response.text
    cleanup(lambda: client.delete_pet(response.json().get("id", 0)))


@case("TC-PET-ADD-009", "Unknown fields are ignored and not echoed", "P3")
def test_add_pet_unknown_fields_ignored(client: PetstoreClient, pet_factory: Any) -> None:
    pet = pet_factory(hacker="field")
    assert "hacker" not in client.get_pet(pet["id"]).json()


@case(
    "TC-PET-ADD-010",
    "Adding a pet with an existing id replaces it",
    "P3",
    risks=("R-08",),
)
def test_add_pet_same_id_replaces(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.add_pet({**pet, "name": "REPLACED"}).status_code == 200
    assert client.get_pet(pet["id"]).json()["name"] == "REPLACED"


@case("TC-PET-ADD-011", "status: null is stored as no status", "P3")
def test_add_pet_null_status(client: PetstoreClient, pet_factory: Any) -> None:
    pet = pet_factory(status=None)
    got = client.get_pet(pet["id"]).json()
    assert "status" not in got or got["status"] is None


@case("TC-PET-ADD-012", "Content-Type with a charset parameter is accepted", "P3", risks=("R-16",))
def test_add_pet_content_type_with_charset(client: PetstoreClient, pet_factory: Any) -> None:
    pet = pet_factory()
    again = client.add_pet(
        {**pet, "name": "charset"}, content_type="application/json; charset=utf-8"
    )
    assert again.status_code == 200
