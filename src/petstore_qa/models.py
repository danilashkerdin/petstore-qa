"""Payload builders and response models mirroring the contract schemas.

Builders return plain ``dict`` so negative tests can *omit* a field (which is different from
sending ``null``). Response models are lenient (``extra="ignore"``): strict validation of
responses is done against the contract itself in :mod:`petstore_qa.contract`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

PET_STATUSES: tuple[str, ...] = ("available", "pending", "sold")
ORDER_STATUSES: tuple[str, ...] = ("placed", "approved", "delivered")


# ----------------------------------------------------------------------------- response models
class _Lenient(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class Category(_Lenient):
    id: int | None = None
    name: str | None = None


class Tag(_Lenient):
    id: int | None = None
    name: str | None = None


class Pet(_Lenient):
    id: int | None = None
    name: str | None = None
    category: Category | None = None
    photo_urls: list[str] = Field(default_factory=list, alias="photoUrls")
    tags: list[Tag] = Field(default_factory=list)
    # not an Enum on purpose: a bogus status in a response must be *observable*, not crash parsing
    status: str | None = None


class Order(_Lenient):
    id: int | None = None
    pet_id: int | None = Field(default=None, alias="petId")
    quantity: int | None = None
    ship_date: str | None = Field(default=None, alias="shipDate")
    status: str | None = None
    complete: bool | None = None


class User(_Lenient):
    id: int | None = None
    username: str | None = None
    first_name: str | None = Field(default=None, alias="firstName")
    last_name: str | None = Field(default=None, alias="lastName")
    email: str | None = None
    password: str | None = None
    phone: str | None = None
    user_status: int | None = Field(default=None, alias="userStatus")


class ApiResponse(_Lenient):
    code: int | None = None
    type: str | None = None
    message: str | None = None


# ----------------------------------------------------------------------------- builders
def make_pet(
    pet_id: int | None,
    *,
    name: str = "doggie",
    status: str = "available",
    photo_urls: Sequence[str] = ("https://example.com/doggie.jpg",),
    category: Category | None = None,
    tags: Sequence[Tag] = (),
) -> dict[str, Any]:
    """Valid ``Pet`` payload (``name`` and ``photoUrls`` present, ``status`` inside the enum)."""
    pet: dict[str, Any] = {
        "id": pet_id,
        "name": name,
        "photoUrls": list(photo_urls),
        "status": status,
    }
    if category is not None:
        pet["category"] = category.model_dump(exclude_none=True)
    if tags:
        pet["tags"] = [t.model_dump(exclude_none=True) for t in tags]
    return pet


def make_order(
    order_id: int | None,
    *,
    pet_id: int,
    quantity: int = 1,
    status: str = "placed",
    complete: bool = False,
    ship_date: str | None = None,
) -> dict[str, Any]:
    """Valid ``Order`` payload; ``ship_date`` is an RFC 3339 timestamp when given."""
    order: dict[str, Any] = {
        "id": order_id,
        "petId": pet_id,
        "quantity": quantity,
        "status": status,
        "complete": complete,
    }
    if ship_date is not None:
        order["shipDate"] = ship_date
    return order


def make_user(
    username: str,
    *,
    user_id: int | None = None,
    first_name: str = "QA",
    last_name: str = "User",
    email: str | None = None,
    password: str = "correct-horse-battery-staple",
    phone: str = "+1-555-0100",
    user_status: int = 1,
) -> dict[str, Any]:
    """Valid ``User`` payload."""
    return {
        "id": user_id,
        "username": username,
        "firstName": first_name,
        "lastName": last_name,
        "email": email if email is not None else f"{username}@example.com",
        "password": password,
        "phone": phone,
        "userStatus": user_status,
    }
