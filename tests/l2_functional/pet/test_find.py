"""L2 Functional — GET /pet/findByStatus and GET /pet/findByTags."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import Tag, make_pet
from petstore_qa.testing import Cleanup, PetFactory

pytestmark = pytest.mark.functional


def _ids(response: Any) -> list[int]:
    assert response.status_code == 200, response.text
    return [pet["id"] for pet in response.json()]


def _statuses(response: Any) -> set[str]:
    assert response.status_code == 200, response.text
    return {pet["status"] for pet in response.json()}


# ----------------------------------------------------------------------------- findByStatus
@case(
    id="TC-PET-FBS-001",
    title="Filter by one status returns the owned pet and nothing with another status",
    priority="P0",
    requirement="RQ-PET-FBS",
    risks=("R-14",),
)
def test_find_by_status_single(client: PetstoreClient, pet_factory: PetFactory) -> None:
    pending = pet_factory(status="pending")
    response = client.find_pets_by_status("pending")
    assert pending["id"] in _ids(response)
    assert _statuses(response) == {"pending"}


@case(
    id="TC-PET-FBS-002",
    title="Several status values return the union of matches",
    priority="P1",
    requirement="RQ-PET-FBS",
    risks=("R-14",),
)
@known_bug("DEF-013")
def test_find_by_status_multiple(client: PetstoreClient, pet_factory: PetFactory) -> None:
    pending = pet_factory(status="pending")
    sold = pet_factory(status="sold")
    response = client.find_pets_by_status(["pending", "sold"])
    assert {pending["id"], sold["id"]} <= set(_ids(response))


@case(
    id="TC-PET-FBS-003",
    title="Status outside the enum → 400",
    priority="P1",
    requirement="RQ-PET-FBS",
    risks=("R-06",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "status",
    ["zzz", "AVAILABLE", " available", ""],
    ids=["unknown", "uppercase", "whitespace", "empty"],
)
def test_find_by_status_invalid(status: str, client: PetstoreClient) -> None:
    assert client.find_pets_by_status(status).status_code == 400


@case(
    id="TC-PET-FBS-004",
    title="Without the status parameter the declared default (available) applies",
    priority="P2",
    requirement="RQ-PET-FBS",
    risks=("R-14",),
)
@known_bug("DEF-026")
def test_find_by_status_default(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.find_pets_by_status(None)
    assert pet["id"] in _ids(response)
    assert _statuses(response) == {"available"}


@case(
    id="TC-PET-FBS-005",
    title="A mix of valid and invalid status values is rejected (400)",
    priority="P2",
    requirement="RQ-PET-FBS",
    risks=("R-14",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "statuses",
    [
        pytest.param(["available", "zzz"], id="valid-first", marks=known_bug("DEF-013")),
        pytest.param(["zzz", "available"], id="invalid-first"),
    ],
)
def test_find_by_status_mixed_validity(statuses: list[str], client: PetstoreClient) -> None:
    assert client.find_pets_by_status(statuses).status_code == 400


@case(
    id="TC-PET-FBS-006",
    title="Comma-separated status is one (invalid) value per the declared serialization (I-7)",
    priority="P3",
    requirement="RQ-PET-FBS",
    risks=("R-11",),
    defects=("DEF-030",),
)
@pytest.mark.negative
def test_find_by_status_comma_separated(client: PetstoreClient) -> None:
    assert client.find_pets_by_status("available,pending").status_code == 400


def _add_tagged(
    client: PetstoreClient, cleanup: Cleanup, ids: RunIds, *tag_names: str
) -> dict[str, Any]:
    """Add a pet with the given tags and register it for deletion."""
    pet = make_pet(ids.next(), tags=[Tag(id=ids.next(), name=name) for name in tag_names])
    assert client.add_pet(pet).status_code == 200
    cleanup(lambda: client.delete_pet(pet["id"]))
    return pet


# ----------------------------------------------------------------------------- findByTags
@case(
    id="TC-PET-FBT-001",
    title="Filter by one tag returns the owned pet",
    priority="P0",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
def test_find_by_tags_single(client: PetstoreClient, ids: RunIds, pet_factory: PetFactory) -> None:
    tag = ids.tag()
    pet = pet_factory(tags=[{"id": ids.next(), "name": tag}])
    assert pet["id"] in _ids(client.find_pets_by_tags(tag))


@case(
    id="TC-PET-FBT-002",
    title="Unknown tag → 200 with an empty list",
    priority="P1",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
def test_find_by_tags_unknown(client: PetstoreClient, ids: RunIds) -> None:
    assert _ids(client.find_pets_by_tags(ids.tag())) == []


@case(
    id="TC-PET-FBT-003",
    title="Several tags return the union without duplicates",
    priority="P2",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
@known_bug("DEF-024")
def test_find_by_tags_multiple_no_duplicates(
    client: PetstoreClient, ids: RunIds, cleanup: Cleanup
) -> None:
    tag_a, tag_b = ids.tag(), ids.tag()
    only_a = _add_tagged(client, cleanup, ids, tag_a)
    both = _add_tagged(client, cleanup, ids, tag_a, tag_b)
    found = _ids(client.find_pets_by_tags([tag_a, tag_b]))
    assert sorted(found) == sorted({only_a["id"], both["id"]})


@case(
    id="TC-PET-FBT-004",
    title="Without the tags parameter → 400 (I-3)",
    priority="P2",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
@pytest.mark.negative
def test_find_by_tags_missing(client: PetstoreClient) -> None:
    assert client.find_pets_by_tags(None).status_code == 400


@case(
    id="TC-PET-FBT-005",
    title="Tag matching is case-sensitive (uppercase tag → empty)",
    priority="P3",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
def test_find_by_tags_case_sensitive(
    client: PetstoreClient, ids: RunIds, pet_factory: PetFactory
) -> None:
    tag = ids.tag()
    pet_factory(tags=[{"id": ids.next(), "name": tag}])
    assert _ids(client.find_pets_by_tags(tag.upper())) == []


@case(
    id="TC-PET-FBT-006",
    title="A pet with several tags is found by each of them",
    priority="P1",
    requirement="RQ-PET-FBT",
    risks=("R-14",),
)
def test_find_by_tags_pet_with_several_tags(
    client: PetstoreClient, ids: RunIds, pet_factory: PetFactory
) -> None:
    tag_a, tag_b = ids.tag(), ids.tag()
    pet = pet_factory(tags=[{"id": ids.next(), "name": tag_a}, {"id": ids.next(), "name": tag_b}])
    assert pet["id"] in _ids(client.find_pets_by_tags(tag_a))
    assert pet["id"] in _ids(client.find_pets_by_tags(tag_b))


@case(
    id="TC-PET-FBT-007",
    title="Comma-separated tags are one (unknown) tag per the declared serialization (I-7)",
    priority="P3",
    requirement="RQ-PET-FBT",
    risks=("R-11",),
    defects=("DEF-030",),
)
def test_find_by_tags_comma_separated(client: PetstoreClient) -> None:
    assert _ids(client.find_pets_by_tags("tag1,tag2")) == []
