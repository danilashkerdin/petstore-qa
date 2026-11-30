"""Shared pytest fixtures (loaded via ``pytest_plugins = ["petstore_qa.testing"]`` in conftest.py).

Factories create *exclusively owned* records with run-unique ids and delete them on teardown
through the :fixture:`cleanup` registry (ADR-003). Tests never touch seed data and never assert
on global counts.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest

from petstore_qa import config
from petstore_qa.client import PetstoreClient
from petstore_qa.config import Settings
from petstore_qa.ids import RunIds
from petstore_qa.models import make_order, make_pet, make_user

Cleanup = Callable[[Callable[[], object]], None]

# Shared test values: ids that never exist, integer boundaries, sentinel for "the owned record".
MISSING_ID = 9_876_543_210
INT32_MAX = 2_147_483_647
INT64_MAX = 9_223_372_036_854_775_807
INT64_OVERFLOW = "9223372036854775808"
OWN = object()


def own(own_id: int, value: object) -> object:
    """``own_id`` when ``value`` is the :data:`OWN` sentinel, else ``value``."""
    return own_id if value is OWN else value


PetFactory = Callable[..., dict[str, Any]]
OrderFactory = Callable[..., dict[str, Any]]
UserFactory = Callable[..., dict[str, Any]]


# ----------------------------------------------------------------------------- session
@pytest.fixture(scope="session")
def app_settings() -> Settings:
    """Resolved framework settings."""
    return config.settings()


@pytest.fixture(scope="session")
def ids() -> RunIds:
    """Run-unique id generator (``PETSTORE_RUN_SEED`` or random, resolved once per run)."""
    return RunIds.create(config.run_seed())


@pytest.fixture(scope="session")
def client(app_settings: Settings) -> Iterator[PetstoreClient]:
    """HTTP client for the whole session; fails fast when the service is not reachable."""
    api = PetstoreClient(app_settings)
    try:
        health = api.get_pet(1)
    except httpx.HTTPError as exc:
        pytest.fail(
            f"Petstore is not reachable at {app_settings.base_url}: {exc!r}. "
            "Start it with `make up`."
        )
    if health.status_code != 200:
        pytest.fail(
            f"Petstore at {app_settings.base_url} is not healthy: GET /pet/1 → {health.status_code}"
        )
    yield api
    api.close()


# ----------------------------------------------------------------------------- teardown registry
@pytest.fixture
def cleanup() -> Iterator[Cleanup]:
    """Register callables to run at teardown (last registered runs first)."""
    calls: list[Callable[[], object]] = []
    yield calls.append
    for call in reversed(calls):
        call()


# ----------------------------------------------------------------------------- factories
@pytest.fixture
def pet_factory(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> PetFactory:
    """Create valid pets owned by the test; they are deleted on teardown."""

    def _make(
        *, name: str | None = None, status: str = "available", **overrides: Any
    ) -> dict[str, Any]:
        pet = make_pet(ids.next(), name=name or ids.name("pet"), status=status)
        pet.update(overrides)
        response = client.add_pet(pet)
        assert response.status_code == 200, (
            f"pet_factory: add_pet failed: {response.status_code} {response.text}"
        )
        cleanup(lambda: client.delete_pet(pet["id"]))
        return pet

    return _make


@pytest.fixture
def pet(pet_factory: PetFactory) -> dict[str, Any]:
    """One valid, available pet."""
    return pet_factory()


@pytest.fixture
def order_factory(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> OrderFactory:
    """Create valid orders owned by the test; they are deleted on teardown."""

    def _make(
        *,
        pet_id: int,
        quantity: int = 1,
        status: str = "placed",
        complete: bool = False,
        **overrides: Any,
    ) -> dict[str, Any]:
        order = make_order(
            ids.next(), pet_id=pet_id, quantity=quantity, status=status, complete=complete
        )
        order.update(overrides)
        response = client.place_order(order)
        assert response.status_code == 200, (
            f"order_factory: place_order failed: {response.status_code} {response.text}"
        )
        cleanup(lambda: client.delete_order(order["id"]))
        return order

    return _make


@pytest.fixture
def order(order_factory: OrderFactory, pet: dict[str, Any]) -> dict[str, Any]:
    """One valid ``placed`` order for :fixture:`pet`."""
    return order_factory(pet_id=pet["id"])


@pytest.fixture
def user_factory(client: PetstoreClient, ids: RunIds, cleanup: Cleanup) -> UserFactory:
    """Create valid users owned by the test; they are deleted on teardown."""

    def _make(**overrides: Any) -> dict[str, Any]:
        username = overrides.pop("username", None) or ids.username()
        user = make_user(username, user_id=ids.next())
        user.update(overrides)
        response = client.create_user(user)
        assert response.status_code == 200, (
            f"user_factory: create_user failed: {response.status_code} {response.text}"
        )
        cleanup(lambda: client.delete_user(user["username"]))
        return user

    return _make


@pytest.fixture
def user(user_factory: UserFactory) -> dict[str, Any]:
    """One valid user."""
    return user_factory()
