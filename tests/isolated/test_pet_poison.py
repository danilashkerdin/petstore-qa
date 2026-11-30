"""Isolated — poison: pets with missing required fields or a non-enum status persist as broken
records (DEF-005, DEF-006)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_pet
from petstore_qa.testing import Cleanup, PetFactory

pytestmark = [pytest.mark.functional, pytest.mark.poison]


def _owned(ids: RunIds, cleanup: Cleanup, client: PetstoreClient) -> int:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    return pet_id


@case(
    id="TC-PSN-008",
    title="addPet without name (required) is rejected with 405",
    priority="P1",
    requirement="RQ-PET-ADD",
    risks=("R-06",),
)
@pytest.mark.negative
@known_bug("DEF-005")
def test_add_pet_without_name_rejected(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    response = client.add_pet({"id": _owned(ids, cleanup, client), "photoUrls": []})
    assert response.status_code == 405, response.text


@case(
    id="TC-PSN-009",
    title="addPet without photoUrls (required) is rejected with 405",
    priority="P1",
    requirement="RQ-PET-ADD",
    risks=("R-06",),
)
@pytest.mark.negative
@known_bug("DEF-005")
def test_add_pet_without_photo_urls_rejected(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    response = client.add_pet({"id": _owned(ids, cleanup, client), "name": "no-photos"})
    assert response.status_code == 405, response.text


@case(
    id="TC-PSN-010",
    title="addPet with a status outside the enum is rejected with 405",
    priority="P1",
    requirement="RQ-PET-ADD",
    risks=("R-06",),
)
@pytest.mark.negative
@known_bug("DEF-006")
def test_add_pet_bogus_status_rejected(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    response = client.add_pet(make_pet(_owned(ids, cleanup, client), status="bogus"))
    assert response.status_code == 405, response.text


@case(
    id="TC-PSN-011",
    title="updatePet without name is rejected and keeps the stored name",
    priority="P1",
    requirement="RQ-PET-UPD",
    risks=("R-05", "R-06"),
)
@pytest.mark.negative
@known_bug("DEF-005")
def test_update_pet_without_name_rejected(client: PetstoreClient, pet: dict[str, Any]) -> None:
    body = {k: v for k, v in pet.items() if k != "name"}
    response = client.update_pet(body)
    assert response.status_code in (400, 405), response.text
    assert client.get_pet(pet["id"]).json().get("name") == pet["name"]


@case(
    id="TC-PSN-012",
    title="updatePet with a status outside the enum is rejected",
    priority="P1",
    requirement="RQ-PET-UPD",
    risks=("R-06",),
)
@pytest.mark.negative
@known_bug("DEF-006")
def test_update_pet_bogus_status_rejected(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.update_pet({**pet, "status": "bogus"})
    assert response.status_code in (400, 405), response.text


@case(
    id="TC-PSN-013",
    title="updatePetWithForm with a status outside the enum is rejected",
    priority="P1",
    requirement="RQ-PET-FRM",
    risks=("R-06",),
)
@pytest.mark.negative
@known_bug("DEF-006")
def test_form_update_bogus_status_rejected(client: PetstoreClient, pet_factory: PetFactory) -> None:
    pet = pet_factory()
    response = client.update_pet_with_form(pet["id"], name="x", status="bogus")
    assert response.status_code in (400, 405), response.text
