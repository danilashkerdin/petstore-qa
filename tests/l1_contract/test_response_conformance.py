"""L1 Contract — every operation's happy-path response conforms to the contract for every declared
response media type: status declared, ``Content-Type`` declared, body valid against the schema
(JSON → jsonschema, XML → well-formed + root element), declared headers present and valid.

One data-driven test; the recipe list is the single place to extend when the contract grows.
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

pytestmark = pytest.mark.contract

JSON, XML = contract.JSON, contract.XML


@dataclass
class Ctx:
    """Prerequisites owned by one parametrised case (created by the ``prereq`` fixture)."""

    client: PetstoreClient
    ids: RunIds
    pet: dict[str, Any]
    order: dict[str, Any]
    user: dict[str, Any]


@dataclass(frozen=True)
class Recipe:
    case_id: str
    method: str
    path: str
    request: Callable[[Ctx], httpx.Response]
    defect: str | None = None


def _pet(c: Ctx) -> dict[str, Any]:
    return c.pet


RECIPES: list[Recipe] = [
    Recipe("getPetById:json", "get", "/pet/{petId}", lambda c: c.client.get_pet(c.pet["id"])),
    Recipe(
        "getPetById:xml", "get", "/pet/{petId}", lambda c: c.client.get_pet(c.pet["id"], accept=XML)
    ),
    Recipe(
        "addPet:json",
        "post",
        "/pet",
        lambda c: c.client.add_pet(make_pet(c.ids.next(), name=c.ids.name("pet"))),
    ),
    Recipe(
        "addPet:xml",
        "post",
        "/pet",
        lambda c: c.client.add_pet(make_pet(c.ids.next(), name=c.ids.name("pet")), accept=XML),
    ),
    Recipe(
        "updatePet:json",
        "put",
        "/pet",
        lambda c: c.client.update_pet({**_pet(c), "name": c.ids.name("updated")}),
    ),
    Recipe(
        "updatePet:xml",
        "put",
        "/pet",
        lambda c: c.client.update_pet({**_pet(c), "name": c.ids.name("updated")}, accept=XML),
    ),
    Recipe(
        "findPetsByStatus:json",
        "get",
        "/pet/findByStatus",
        lambda c: c.client.find_pets_by_status(["available", "pending"]),
    ),
    Recipe(
        "findPetsByStatus:xml",
        "get",
        "/pet/findByStatus",
        lambda c: c.client.find_pets_by_status("available", accept=XML),
    ),
    Recipe(
        "findPetsByTags:json",
        "get",
        "/pet/findByTags",
        lambda c: c.client.find_pets_by_tags("tag1"),
    ),
    Recipe(
        "findPetsByTags:xml",
        "get",
        "/pet/findByTags",
        lambda c: c.client.find_pets_by_tags("tag1", accept=XML),
    ),
    Recipe(
        "updatePetWithForm:json",
        "post",
        "/pet/{petId}",
        lambda c: c.client.update_pet_with_form(
            c.pet["id"], name=c.ids.name("form"), status="sold"
        ),
        defect="DEF-023",
    ),
    Recipe(
        "deletePet",
        "delete",
        "/pet/{petId}",
        lambda c: c.client.delete_pet(c.pet["id"]),
        defect="DEF-032",
    ),
    Recipe(
        "uploadFile:json",
        "post",
        "/pet/{petId}/uploadImage",
        # passes the ApiResponse schema: the schema allows any object (see DEF-022 / TC-PET-UPL-002)
        lambda c: c.client.upload_image(c.pet["id"]),
    ),
    Recipe("getInventory:json", "get", "/store/inventory", lambda c: c.client.get_inventory()),
    Recipe(
        "placeOrder:json",
        "post",
        "/store/order",
        lambda c: c.client.place_order(
            make_order(
                c.ids.next(), pet_id=c.pet["id"], quantity=2, ship_date="2026-05-05T10:00:00.000Z"
            )
        ),
    ),
    Recipe(
        "getOrderById:json",
        "get",
        "/store/order/{orderId}",
        lambda c: c.client.get_order(c.order["id"]),
    ),
    Recipe(
        "getOrderById:xml",
        "get",
        "/store/order/{orderId}",
        lambda c: c.client.get_order(c.order["id"], accept=XML),
    ),
    Recipe(
        "deleteOrder",
        "delete",
        "/store/order/{orderId}",
        lambda c: c.client.delete_order(c.order["id"]),
        defect="DEF-032",
    ),
    Recipe(
        "createUser:json",
        "post",
        "/user",
        lambda c: c.client.create_user(make_user(c.ids.username())),
    ),
    Recipe(
        "createUser:xml",
        "post",
        "/user",
        lambda c: c.client.create_user(make_user(c.ids.username()), accept=XML),
    ),
    Recipe(
        "createUsersWithListInput:json",
        "post",
        "/user/createWithList",
        lambda c: c.client.create_users_with_list([make_user(c.ids.username())]),
        defect="DEF-029",
    ),
    Recipe(
        "createUsersWithListInput:xml",
        "post",
        "/user/createWithList",
        lambda c: c.client.create_users_with_list([make_user(c.ids.username())], accept=XML),
        defect="DEF-029",
    ),
    Recipe(
        "loginUser:json",
        "get",
        "/user/login",
        lambda c: c.client.login(c.user["username"], c.user["password"]),
        defect="DEF-016",
    ),
    Recipe(
        "loginUser:xml",
        "get",
        "/user/login",
        lambda c: c.client.login(c.user["username"], c.user["password"], accept=XML),
        defect="DEF-018",
    ),
    Recipe("logoutUser:json", "get", "/user/logout", lambda c: c.client.logout()),
    Recipe("logoutUser:xml", "get", "/user/logout", lambda c: c.client.logout(accept=XML)),
    Recipe(
        "getUserByName:json",
        "get",
        "/user/{username}",
        lambda c: c.client.get_user(c.user["username"]),
    ),
    Recipe(
        "getUserByName:xml",
        "get",
        "/user/{username}",
        lambda c: c.client.get_user(c.user["username"], accept=XML),
    ),
    Recipe(
        "updateUser:json",
        "put",
        "/user/{username}",
        lambda c: c.client.update_user(c.user["username"], {**c.user, "firstName": "Updated"}),
    ),
    Recipe(
        "updateUser:xml",
        "put",
        "/user/{username}",
        lambda c: c.client.update_user(
            c.user["username"], {**c.user, "firstName": "Updated"}, accept=XML
        ),
    ),
    Recipe(
        "deleteUser",
        "delete",
        "/user/{username}",
        lambda c: c.client.delete_user(c.user["username"]),
        defect="DEF-032",
    ),
]


def _params() -> list[Any]:
    return [
        pytest.param(r, id=r.case_id, marks=known_bug(r.defect) if r.defect else ())
        for r in RECIPES
    ]


@pytest.fixture
def prereq(
    client: PetstoreClient,
    ids: RunIds,
    pet_factory: Any,
    order_factory: Any,
    user_factory: Any,
) -> Ctx:
    pet = pet_factory()
    order = order_factory(pet_id=pet["id"])
    user = user_factory()
    return Ctx(client=client, ids=ids, pet=pet, order=order, user=user)


@case(
    id="TC-CON-010",
    title="Happy-path response conforms to the contract for every operation and media type",
    priority="P0",
    requirement="RQ-SPEC-VALID",
    risks=("R-06", "R-11", "R-16", "R-21", "R-22"),
)
@pytest.mark.parametrize("recipe", _params())
def test_response_conforms(prereq: Ctx, recipe: Recipe) -> None:
    response = recipe.request(prereq)
    assert 200 <= response.status_code < 300, (
        f"{recipe.case_id}: {response.status_code} {response.text}"
    )
    contract.assert_conforms(response, recipe.method, recipe.path)


@case(
    id="TC-CON-011",
    title="login 200 carries X-Rate-Limit (int32) and X-Expires-After (RFC 3339 date-time)",
    priority="P2",
    requirement="RQ-USR-LOG",
    risks=("R-21",),
)
@known_bug("DEF-025")
def test_login_headers(client: PetstoreClient, user: dict[str, Any]) -> None:
    response = client.login(user["username"], user["password"])
    assert response.status_code == 200
    assert response.headers.get("X-Rate-Limit", "").isdigit()
    assert (
        response.headers.get("X-Rate-Limit")
        and -(2**31) <= int(response.headers["X-Rate-Limit"]) < 2**31
    )
    assert not contract.header_violations(
        response.headers, contract.operation("get", "/user/login").response_headers(200)
    )
