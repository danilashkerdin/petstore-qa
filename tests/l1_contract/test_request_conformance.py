"""L1 Contract — request side: every declared request media type is accepted, undeclared → 415,
and a missing / ``null`` body never produces a 5xx (RFC 9110 §15.6.1).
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
from petstore_qa.ids import RunIds
from petstore_qa.models import make_order, make_pet, make_user
from petstore_qa.xml_codec import xml_body

pytestmark = pytest.mark.contract

PNG = b"\x89PNG\r\n\x1a\n fake-image-payload \x00"


@dataclass
class Ctx:
    """Prerequisites owned by one parametrised case."""

    client: PetstoreClient
    ids: RunIds
    pet: dict[str, Any]
    user: dict[str, Any]


Send = Callable[[Ctx, Any, str | None], httpx.Response]


@dataclass(frozen=True)
class RequestOp:
    """How to drive one operation with a body."""

    operation_id: str
    method: str
    path: str
    send: Send
    valid_body: Callable[[Ctx], Any]
    #: body suitable for ``application/x-www-form-urlencoded`` (flat), ``None`` when not declared
    form_body: Callable[[Ctx], Any] | None = None
    #: XML root element (class name); required when XML is a declared request media type
    xml_root: str = ""

    @property
    def op(self) -> contract.Operation:
        return contract.operation(self.method, self.path)


def _pet_form(c: Ctx) -> dict[str, Any]:
    return {"id": c.ids.next(), "name": c.ids.name("form-pet"), "status": "available"}


REQUEST_OPS: dict[str, RequestOp] = {
    op.operation_id: op
    for op in [
        RequestOp(
            "addPet",
            "post",
            "/pet",
            lambda c, b, ct: c.client.add_pet(b, content_type=ct),
            lambda c: make_pet(c.ids.next(), name=c.ids.name("pet")),
            _pet_form,
            xml_root="Pet",
        ),
        RequestOp(
            "updatePet",
            "put",
            "/pet",
            lambda c, b, ct: c.client.update_pet(b, content_type=ct),
            lambda c: {**c.pet, "name": c.ids.name("updated")},
            lambda c: {"id": c.pet["id"], "name": c.ids.name("updated"), "status": "available"},
            xml_root="Pet",
        ),
        RequestOp(
            "placeOrder",
            "post",
            "/store/order",
            lambda c, b, ct: c.client.place_order(b, content_type=ct),
            lambda c: make_order(c.ids.next(), pet_id=c.pet["id"], complete=True),
            lambda c: {
                "id": c.ids.next(),
                "petId": c.pet["id"],
                "quantity": 1,
                "status": "placed",
                "complete": "true",
            },
            xml_root="Order",
        ),
        RequestOp(
            "createUser",
            "post",
            "/user",
            lambda c, b, ct: c.client.create_user(b, content_type=ct),
            lambda c: make_user(c.ids.username()),
            lambda c: {"id": c.ids.next(), "username": c.ids.username(), "firstName": "Form"},
            xml_root="User",
        ),
        RequestOp(
            "updateUser",
            "put",
            "/user/{username}",
            lambda c, b, ct: c.client.update_user(c.user["username"], b, content_type=ct),
            lambda c: {**c.user, "firstName": "Updated"},
            lambda c: {"id": c.user["id"], "username": c.user["username"], "firstName": "Form"},
            xml_root="User",
        ),
        RequestOp(
            "createUsersWithListInput",
            "post",
            "/user/createWithList",
            lambda c, b, ct: c.client.create_users_with_list(b, content_type=ct),
            lambda c: [make_user(c.ids.username())],
        ),
        RequestOp(
            "uploadFile",
            "post",
            "/pet/{petId}/uploadImage",
            lambda c, b, ct: c.client.upload_image(c.pet["id"], b, content_type=ct),
            lambda c: PNG,
        ),
    ]
}

# form content type is declared by the contract for these operations only
_FORM_DEFECTS = {"createUser": "DEF-012", "updateUser": "DEF-012"}


def _declared_params() -> list[Any]:
    params: list[Any] = []
    for op_id, op in REQUEST_OPS.items():
        for media in op.op.request_media_types:
            defect = _FORM_DEFECTS.get(op_id) if media == contract.FORM else None
            params.append(
                pytest.param(
                    op_id,
                    media,
                    id=f"{op_id}:{media.split('/')[-1]}",
                    marks=known_bug(defect) if defect else (),
                )
            )
    return params


def _ops_where(predicate: Callable[[RequestOp], bool], defect: str | None = None) -> list[Any]:
    return [
        pytest.param(op_id, id=op_id, marks=known_bug(defect) if defect else ())
        for op_id, op in REQUEST_OPS.items()
        if predicate(op)
    ]


@pytest.fixture
def ctx(client: PetstoreClient, ids: RunIds, pet: dict[str, Any], user: dict[str, Any]) -> Ctx:
    return Ctx(client=client, ids=ids, pet=pet, user=user)


def _cleanup(ctx: Ctx, op: RequestOp, response: httpx.Response) -> None:
    """Delete what a 2xx may have created (only records this test owns)."""
    if not 200 <= response.status_code < 300:
        return
    try:
        body = response.json()
    except ValueError:
        return
    if op.operation_id == "addPet" and isinstance(body, dict) and isinstance(body.get("id"), int):
        ctx.client.delete_pet(body["id"])
    elif (
        op.operation_id == "placeOrder"
        and isinstance(body, dict)
        and isinstance(body.get("id"), int)
    ):
        ctx.client.delete_order(body["id"])


@case(
    id="TC-CON-014",
    title="Every request media type declared by the contract is accepted with 2xx",
    priority="P0",
    requirement="RQ-SPEC-VALID",
    risks=("R-16",),
)
@pytest.mark.parametrize(("op_id", "media"), _declared_params())
def test_declared_media_type_accepted(ctx: Ctx, op_id: str, media: str) -> None:
    op = REQUEST_OPS[op_id]
    if media == contract.FORM:
        assert op.form_body is not None
        body: Any = op.form_body(ctx)
    elif media == contract.XML:
        body = xml_body(op.xml_root, op.valid_body(ctx))
    else:
        body = op.valid_body(ctx)
    response = op.send(ctx, body, media)
    try:
        assert 200 <= response.status_code < 300, (
            f"{op_id} with {media}: {response.status_code} {response.text}"
        )
    finally:
        _cleanup(ctx, op, response)


@case(
    id="TC-CON-015",
    title="Undeclared request media type is rejected with 415 (RFC 9110 §15.5.16)",
    priority="P1",
    requirement="RQ-HTTP-SEM",
    risks=("R-11", "R-16"),
    defects=("DEF-033",),
)
@pytest.mark.parametrize("op_id", list(REQUEST_OPS))
def test_undeclared_media_type_rejected(ctx: Ctx, op_id: str) -> None:
    op = REQUEST_OPS[op_id]
    response = op.send(ctx, b"not-a-known-format", "text/plain")
    assert response.status_code == 415, response.text
    assert not contract.error_schema_errors(response.text)


@case(
    id="TC-CON-013",
    title="Missing request body: declared error for required bodies, never 5xx for optional ones",
    priority="P0",
    requirement="RQ-ROB-5XX",
    risks=("R-07",),
)
@pytest.mark.parametrize(
    "op_id",
    _ops_where(lambda o: o.op.body_required)
    + _ops_where(lambda o: not o.op.body_required, "DEF-012"),
)
def test_missing_body_is_handled(ctx: Ctx, op_id: str) -> None:
    op = REQUEST_OPS[op_id]
    response = op.send(ctx, None, None)
    if op.op.body_required:
        # required body absent → client error (400 as served; the contract declares 400/405)
        assert 400 <= response.status_code < 500, f"{op_id} without body → {response.status_code}"
    assert response.status_code < 500, f"{op_id} without body → {response.status_code}"


@case(
    id="TC-CON-012",
    title="JSON ``null`` body is rejected with 4xx, never 5xx",
    priority="P1",
    requirement="RQ-ROB-5XX",
    risks=("R-07",),
)
@pytest.mark.parametrize(
    "op_id",
    [
        pytest.param("addPet", id="addPet"),
        pytest.param("updatePet", id="updatePet"),
        pytest.param("placeOrder", id="placeOrder", marks=known_bug("DEF-012")),
        pytest.param("createUser", id="createUser", marks=known_bug("DEF-012")),
        pytest.param("updateUser", id="updateUser", marks=known_bug("DEF-012")),
        pytest.param(
            "createUsersWithListInput", id="createUsersWithListInput", marks=known_bug("DEF-012")
        ),
    ],
)
def test_null_body_is_handled(ctx: Ctx, op_id: str) -> None:
    op = REQUEST_OPS[op_id]
    response = op.send(ctx, "null", contract.JSON)
    assert response.status_code < 500, (
        f"{op_id} with JSON null → {response.status_code} {response.text}"
    )
    assert response.status_code >= 400
