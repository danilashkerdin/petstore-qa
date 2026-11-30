"""L1 Contract — integrity of the oracle itself and of the deployed contract (ADR-001)."""

from __future__ import annotations

import httpx
import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.contract


@case(
    id="TC-CON-001",
    title="Frozen contract snapshot is a valid OpenAPI 3.0 document",
    priority="P0",
    requirement="RQ-SPEC-VALID",
    risks=("R-10",),
)
def test_frozen_spec_is_valid_openapi() -> None:
    problems = contract.validate_spec(contract.load_spec())
    assert not problems, (
        "frozen contract/openapi.json is not a valid OpenAPI 3.0 document:\n" + "\n".join(problems)
    )


@case(
    id="TC-CON-002",
    title="Frozen contract sha256 matches the pinned fingerprint",
    priority="P0",
    requirement="RQ-SPEC-VALID",
    risks=("R-10",),
)
def test_frozen_spec_fingerprint() -> None:
    assert contract.sha256_hex(contract.spec_bytes()) == contract.EXPECTED_SHA256


@case(
    id="TC-CON-003",
    title="Deployed contract is byte-identical to the frozen snapshot",
    priority="P0",
    requirement="RQ-SPEC-DRIFT",
    risks=("R-10",),
)
def test_deployed_spec_has_no_drift(client: PetstoreClient) -> None:
    response = client.api("GET", "/openapi.json")
    assert response.status_code == 200
    assert contract.sha256_hex(response.content) == contract.spec_sha256(), (
        "deployed /api/v3/openapi.json differs from contract/openapi.json — the service changed; "
        "re-run reconnaissance and update the snapshot intentionally"
    )


@case(
    id="TC-CON-004",
    title="Deployed contract is served as application/json",
    priority="P2",
    requirement="RQ-SPEC-DRIFT",
    risks=("R-16",),
)
def test_deployed_spec_content_type(client: PetstoreClient) -> None:
    response = client.api("GET", "/openapi.json")
    assert contract.media_type(response.headers.get("content-type")) == contract.JSON
    assert response.json()["openapi"] == "3.0.2"


@case(
    id="TC-CON-005",
    title="Contract has the expected shape: 19 operations, 8 schemas, 2 security schemes",
    priority="P1",
    requirement="RQ-SPEC-VALID",
    risks=("R-10",),
)
def test_contract_shape() -> None:
    spec = contract.load_spec()
    assert len(contract.operations()) == 19
    assert len(spec["components"]["schemas"]) == 8
    assert set(spec["components"]["securitySchemes"]) == {"api_key", "petstore_auth"}
    assert all(op.operation_id for op in contract.operations())
    assert all(op.spec.get("responses") for op in contract.operations())
    protected = {op.key for op in contract.operations() if op.required_schemes}
    assert protected == {
        "PUT /pet",
        "POST /pet",
        "GET /pet/findByStatus",
        "GET /pet/findByTags",
        "GET /pet/{petId}",
        "POST /pet/{petId}",
        "DELETE /pet/{petId}",
        "POST /pet/{petId}/uploadImage",
        "GET /store/inventory",
    }


@case(
    id="TC-CON-024",
    title="HEAD /openapi.json answers 200 without a body",
    priority="P3",
    requirement="RQ-SPEC-DRIFT",
    risks=("R-16",),
)
def test_deployed_spec_head(client: PetstoreClient) -> None:
    response: httpx.Response = client.api("HEAD", "/openapi.json")
    assert response.status_code == 200
    assert response.content == b""
