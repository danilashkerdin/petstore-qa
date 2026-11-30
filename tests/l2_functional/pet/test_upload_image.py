"""L2 Functional — POST /pet/{petId}/uploadImage (uploadFile)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.functional

MISSING_ID = 9_876_543_210


@case(
    id="TC-PET-UPL-001",
    title="Upload an octet-stream body → 200",
    priority="P0",
    requirement="RQ-PET-UPL",
    risks=("R-22",),
)
def test_upload_image_ok(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.upload_image(pet["id"], b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]


@case(
    id="TC-PET-UPL-002",
    title="Response body is an ApiResponse {code, type, message} as declared by the contract",
    priority="P2",
    requirement="RQ-PET-UPL",
    risks=(
        "R-22",
        "R-12",
    ),
)
@known_bug("DEF-022")
def test_upload_image_response_shape(client: PetstoreClient, pet: dict[str, Any]) -> None:
    body = client.upload_image(pet["id"]).json()
    assert {"code", "type", "message"} <= set(body), body
    assert "photoUrls" not in body, "server exposes internal photo paths instead of ApiResponse"


@case(
    id="TC-PET-UPL-003",
    title="Upload for a non-existent pet → 404",
    priority="P1",
    requirement="RQ-PET-UPL",
    risks=("R-08",),
)
@pytest.mark.negative
def test_upload_image_pet_not_found(client: PetstoreClient) -> None:
    assert client.upload_image(MISSING_ID).status_code == 404


@case(
    id="TC-PET-UPL-004",
    title="additionalMetadata query parameter is accepted",
    priority="P2",
    requirement="RQ-PET-UPL",
    risks=("R-22",),
)
def test_upload_image_with_metadata(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.upload_image(pet["id"], additional_metadata="dog photo #1").status_code == 200


@case(
    id="TC-PET-UPL-005",
    title="Missing body (octet-stream declared, body optional) never yields 5xx",
    priority="P1",
    requirement="RQ-PET-UPL",
    risks=("R-07",),
)
@pytest.mark.negative
@known_bug("DEF-012")
def test_upload_image_without_body(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.upload_image(pet["id"], None)
    assert response.status_code < 500, response.text
