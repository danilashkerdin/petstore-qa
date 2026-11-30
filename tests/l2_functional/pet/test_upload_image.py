"""L2 Functional — POST /pet/{petId}/uploadImage (uploadFile)."""

from __future__ import annotations

from typing import Any

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.testing import MISSING_ID

pytestmark = pytest.mark.functional

# requirement and risks shared by the cases of this module (overridable per test)
CASE = {"requirement": "RQ-PET-UPL", "risks": ("R-22",)}


@case("TC-PET-UPL-001", "Upload an octet-stream body \u2192 200", "P0")
def test_upload_image_ok(client: PetstoreClient, pet: dict[str, Any]) -> None:
    response = client.upload_image(pet["id"], b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]


@case(
    "TC-PET-UPL-002",
    "Response is an ApiResponse {code, type, message}",
    "P2",
    risks=("R-22", "R-12"),
)
@known_bug("DEF-022")
def test_upload_image_response_shape(client: PetstoreClient, pet: dict[str, Any]) -> None:
    body = client.upload_image(pet["id"]).json()
    assert {"code", "type", "message"} <= set(body), body
    assert "photoUrls" not in body, "server exposes internal photo paths instead of ApiResponse"


@case("TC-PET-UPL-003", "Upload for a non-existent pet \u2192 404", "P1", risks=("R-08",))
@pytest.mark.negative
def test_upload_image_pet_not_found(client: PetstoreClient) -> None:
    assert client.upload_image(MISSING_ID).status_code == 404


@case("TC-PET-UPL-004", "additionalMetadata query parameter is accepted", "P2")
def test_upload_image_with_metadata(client: PetstoreClient, pet: dict[str, Any]) -> None:
    assert client.upload_image(pet["id"], additional_metadata="dog photo #1").status_code == 200
