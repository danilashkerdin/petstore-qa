"""Security — injection resistance: XXE, SQL injection in path, stored XSS payloads, path traversal,
NoSQL-like operators. Payloads must be treated as data: rejected with 4xx or stored verbatim
without being interpreted or executed."""

from __future__ import annotations

import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.testing import Cleanup, PetFactory

pytestmark = [pytest.mark.functional, pytest.mark.security]

XXE = """<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>
<Pet><id>{id}</id><name>&xxe;</name><photoUrls><photoUrl>x</photoUrl></photoUrls></Pet>"""
XSS = "<script>alert(document.domain)</script>"


@case(
    id="TC-SEC-INJ-001",
    title="XXE entity in an XML body is not expanded (no file content, 4xx)",
    priority="P0",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
@pytest.mark.negative
def test_xxe_not_expanded(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> None:
    pet_id = ids.next()
    cleanup(lambda: client.delete_pet(pet_id))
    response = client.add_pet(XXE.format(id=pet_id), content_type=contract.XML)
    assert response.status_code == 400, response.text
    assert "root:" not in response.text


@case(
    id="TC-SEC-INJ-002",
    title="SQL injection in a path parameter is rejected as a bad id (400)",
    priority="P1",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "payload",
    ["1' OR '1'='1", "1 OR 1=1", "1;DROP TABLE PET", "1 UNION SELECT NULL--"],
    ids=["quote", "numeric", "stacked", "union"],
)
def test_sqli_in_path(payload: str, client: PetstoreClient) -> None:
    response = client.get_pet(payload)
    assert response.status_code == 400, response.text
    assert "root:" not in response.text and "SQL" not in response.text


@case(
    id="TC-SEC-INJ-003",
    title="Stored XSS payload is returned as JSON data, never as HTML",
    priority="P1",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
def test_stored_xss_is_data(client: PetstoreClient, pet_factory: PetFactory) -> None:
    pet = pet_factory(name=XSS)
    response = client.get_pet(pet["id"])
    assert response.headers["content-type"].startswith("application/json")
    assert contract.media_type(response.headers.get("content-type")) != "text/html"
    assert (
        response.json()["name"] == XSS
    )  # verbatim, unescaped by the API — encoding is the consumer's job


@case(
    id="TC-SEC-INJ-004",
    title="Path traversal in username does not reach the filesystem (404, no file content)",
    priority="P1",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "payload",
    ["..%2F..%2Fetc%2Fpasswd", "%2e%2e%2f%2e%2e%2fetc%2fpasswd", "....//....//etc/passwd"],
    ids=["traversal", "double-encoded", "dots"],
)
def test_path_traversal_in_username(payload: str, client: PetstoreClient) -> None:
    response = client.request("GET", f"/api/v3/user/{payload}")
    assert response.status_code == 404, response.text
    assert "root:" not in response.text


@case(
    id="TC-SEC-INJ-005",
    title="NoSQL operator object as a field value is rejected (400)",
    priority="P2",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
@pytest.mark.negative
def test_nosql_operator_rejected(client: PetstoreClient, ids: RunIds) -> None:
    response = client.add_pet({"id": ids.next(), "name": {"$gt": ""}, "photoUrls": []})
    assert response.status_code == 400, response.text


@case(
    id="TC-SEC-INJ-006",
    title="Injection strings in query parameters are validated, not interpreted",
    priority="P2",
    requirement="RQ-SEC-INJ",
    risks=("R-19",),
)
@pytest.mark.negative
@pytest.mark.parametrize(
    "payload",
    ["available'--", "available; DROP TABLE PET;--", "john@email.com' OR '1'='1"],
    ids=["quote-dash", "stacked", "or"],
)
def test_injection_in_query(payload: str, client: PetstoreClient) -> None:
    assert client.find_pets_by_status(payload).status_code == 400
