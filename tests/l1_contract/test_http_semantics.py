"""L1 Contract — RFC 9110 semantics that hold regardless of what the contract declares.

405 + Allow, TRACE disabled, HEAD without body, OPTIONS with Allow, unknown routes, body matches
``Content-Type`` (JSON parses / XML well-formed), error envelope shape.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx
import pytest

from petstore_qa import contract
from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient

pytestmark = pytest.mark.contract

JSON, XML = contract.JSON, contract.XML

# (method, api path template, path args builder) — unsupported method for the path
_UNSUPPORTED = [
    ("PATCH", "/pet/{}", lambda c: c["pet"]["id"]),
    ("PATCH", "/store/order/{}", lambda c: c["order"]["id"]),
    ("PATCH", "/user/{}", lambda c: c["user"]["username"]),
    ("PUT", "/pet/findByStatus", None),
    ("GET", "/pet", None),
    ("DELETE", "/store/inventory", None),
    ("POST", "/store/inventory", None),
    ("PUT", "/user/login", None),
    ("POST", "/user/logout", None),
    ("DELETE", "/user/login", None),
]


def _unsupported_ids() -> list[Any]:
    return [
        pytest.param(m, p, a, id=f"{m}-{p}", marks=known_bug("DEF-017")) for m, p, a in _UNSUPPORTED
    ]


@pytest.fixture
def ids_ctx(pet: dict[str, Any], order: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    return {"pet": pet, "order": order, "user": user}


@case(
    id="TC-CON-016",
    title="Unsupported method → 405 with an Allow header (RFC 9110 §15.4.6)",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-17",),
    defects=("DEF-033",),
)
@pytest.mark.parametrize(("method", "path", "args"), _unsupported_ids())
def test_405_with_allow(
    client: PetstoreClient, ids_ctx: dict[str, Any], method: str, path: str, args: Any
) -> None:
    response = client.api(method, path.format(args(ids_ctx)) if args else path)
    assert response.status_code == 405, response.text
    assert "Allow" in response.headers, f"{method} {path}: 405 without Allow"


@case(
    id="TC-CON-017",
    title="TRACE is disabled (403) on API paths and on the root",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-19",),
)
@pytest.mark.parametrize(
    "path", ["/api/v3/pet/1", "/api/v3/user/login", "/"], ids=["pet", "login", "root"]
)
def test_trace_disabled(client: PetstoreClient, path: str) -> None:
    response = client.request("TRACE", path)
    assert response.status_code == 403
    assert not contract.method_violations(response)


@case(
    id="TC-CON-018",
    title="HEAD answers like GET with headers but without a body (RFC 9110 §9.3.2)",
    priority="P2",
    requirement="RQ-HTTP-SEM",
    risks=("R-16",),
)
@pytest.mark.parametrize(
    "path", ["/pet/1", "/store/inventory", "/openapi.json"], ids=["pet", "inventory", "spec"]
)
def test_head_has_no_body(client: PetstoreClient, path: str) -> None:
    head = client.api("HEAD", path)
    assert head.status_code == 200
    assert head.content == b""
    assert contract.media_type(head.headers.get("content-type")) == JSON
    assert not contract.method_violations(head)


@case(
    id="TC-CON-019",
    title="OPTIONS lists the supported methods in Allow",
    priority="P2",
    requirement="RQ-HTTP-SEM",
    risks=("R-17",),
)
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/pet/1", {"GET", "DELETE", "POST", "HEAD", "OPTIONS"}),
        ("/user/login", {"GET", "HEAD", "OPTIONS"}),
    ],
    ids=["pet", "login"],
)
def test_options_allow(client: PetstoreClient, path: str, expected: set[str]) -> None:
    response = client.api("OPTIONS", path)
    assert response.status_code == 200
    assert {m.strip() for m in response.headers["Allow"].split(",")} == expected


@case(
    id="TC-CON-020",
    title="Unknown API routes answer 404 with a JSON error envelope",
    priority="P2",
    requirement="RQ-HTTP-SEM",
    risks=("R-11",),
)
@pytest.mark.parametrize(
    "path",
    ["/api/v3/nope", "/api/v3/pet/1/nope", "/api/v3/store/nope"],
    ids=["root", "pet-sub", "store-sub"],
)
def test_unknown_route_404(client: PetstoreClient, path: str) -> None:
    response = client.api("GET", path)
    assert response.status_code == 404
    assert not contract.error_schema_errors(response.text)


@case(
    id="TC-CON-021",
    title="Framework errors (400/404/405/415) use the {code, message} JSON envelope",
    priority="P2",
    requirement="RQ-HTTP-SEM",
    risks=("R-16",),
)
def test_error_envelope(client: PetstoreClient, pet: dict[str, Any]) -> None:
    responses = {
        400: client.get_pet("abc"),
        404: client.api("GET", "/nope"),
        405: client.api("PATCH", f"/pet/{pet['id']}"),
        415: client.add_pet(b"x", content_type="text/plain"),
    }
    for status, response in responses.items():
        assert response.status_code == status, (status, response.text)
        assert contract.media_type(response.headers.get("content-type")) == JSON
        assert not contract.error_schema_errors(response.text), response.text
        assert response.json()["code"] == status


# ----------------------------------------------------------------------------- body vs Content-Type
Factory = Callable[[PetstoreClient, dict[str, Any]], httpx.Response]


@dataclass(frozen=True)
class Bodied:
    """A response expected to carry a body: ``make`` produces it; ``defect`` explains a known failure."""

    label: str
    make: Factory
    defect: str | None = None


#: ``ctx`` carries the ids of records owned by the test (``pet``, ``order``)
JSON_BODIED: list[Bodied] = [
    Bodied("getPet200", lambda c, x: c.get_pet(x["pet"]["id"])),
    Bodied("400-bad-id", lambda c, x: c.get_pet("abc")),
    Bodied("405", lambda c, x: c.api("PATCH", f"/pet/{x['pet']['id']}")),
    Bodied("404-pet", lambda c, x: c.get_pet(0), "DEF-016"),
    Bodied("404-order", lambda c, x: c.get_order(0), "DEF-016"),
    Bodied("404-user", lambda c, x: c.get_user("no_such_user_zzz"), "DEF-016"),
    Bodied("logout", lambda c, x: c.logout(), "DEF-016"),
    Bodied("login", lambda c, x: c.login("a", "b"), "DEF-016"),
    Bodied("deletePet", lambda c, x: c.delete_pet(x["pet"]["id"]), "DEF-016"),
]

XML_BODIED: list[Bodied] = [
    Bodied("pet200", lambda c, x: c.get_pet(x["pet"]["id"], accept=XML)),
    Bodied("order200", lambda c, x: c.get_order(x["order"]["id"], accept=XML)),
    Bodied("findByStatus200", lambda c, x: c.find_pets_by_status("available", accept=XML)),
    Bodied("400-bad-id", lambda c, x: c.get_pet("abc", accept=XML)),
    Bodied("405", lambda c, x: c.api("PATCH", f"/pet/{x['pet']['id']}", accept=XML)),
    Bodied("415", lambda c, x: c.add_pet(b"x", content_type="text/plain", accept=XML)),
    Bodied("404-pet", lambda c, x: c.get_pet(0, accept=XML), "DEF-018"),
    Bodied("404-order", lambda c, x: c.get_order(0, accept=XML), "DEF-018"),
    Bodied("404-user", lambda c, x: c.get_user("no_such_user_zzz", accept=XML), "DEF-018"),
    Bodied("logout", lambda c, x: c.logout(accept=XML), "DEF-018"),
    Bodied("login", lambda c, x: c.login("a", "b", accept=XML), "DEF-018"),
    Bodied("deletePet", lambda c, x: c.delete_pet(x["pet"]["id"], accept=XML), "DEF-018"),
]


def _params(cases: list[Bodied]) -> list[Any]:
    return [
        pytest.param(b.label, id=b.label, marks=known_bug(b.defect) if b.defect else ())
        for b in cases
    ]


@pytest.fixture
def own(pet: dict[str, Any], order: dict[str, Any]) -> dict[str, Any]:
    """Ids of records owned by the test."""
    return {"pet": pet, "order": order}


def _make(cases: list[Bodied], label: str) -> Factory:
    return next(b.make for b in cases if b.label == label)


@case(
    id="TC-CON-022",
    title="A body served as application/json is valid JSON (RFC 9110 §8.3)",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-16",),
)
@pytest.mark.parametrize("label", _params(JSON_BODIED))
def test_json_body_parses(client: PetstoreClient, own: dict[str, Any], label: str) -> None:
    response = _make(JSON_BODIED, label)(client, own)
    assert contract.media_type(response.headers.get("content-type")) == JSON, label
    assert not contract.body_violations(response), label


@case(
    id="TC-CON-023",
    title="A body served as application/xml is well-formed XML (RFC 9110 §8.3)",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-16",),
)
@pytest.mark.parametrize("label", _params(XML_BODIED))
def test_xml_body_well_formed(client: PetstoreClient, own: dict[str, Any], label: str) -> None:
    response = _make(XML_BODIED, label)(client, own)
    assert contract.media_type(response.headers.get("content-type")) == XML, label
    assert not contract.body_violations(response), label
