"""Locust load profile for Swagger Petstore (nightly smoke, thresholds in load/thresholds.json).

Mix: 70 % getPetById, 15 % findByStatus, 10 % placeOrder, 5 % addPet. Writes use unique ids so
repeated runs never collide. Run: `make load` (or .github/workflows/nightly.yml).
"""

from __future__ import annotations

import itertools
import time

from locust import HttpUser, between, task

API = "/api/v3"
_counter = itertools.count()
_BASE = int(time.time()) * 1000


def _next_id() -> int:
    return _BASE + next(_counter)


class PetstoreUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(70)
    def get_pet(self) -> None:
        self.client.get(f"{API}/pet/1", name="GET /pet/{id}")

    @task(15)
    def find_by_status(self) -> None:
        self.client.get(f"{API}/pet/findByStatus?status=available", name="GET /pet/findByStatus")

    @task(10)
    def place_order(self) -> None:
        pet_id = _next_id()
        self.client.post(
            f"{API}/store/order",
            json={"id": pet_id, "petId": 1, "quantity": 1, "status": "placed", "complete": False},
            name="POST /store/order",
        )

    @task(5)
    def add_pet(self) -> None:
        self.client.post(
            f"{API}/pet",
            json={
                "id": _next_id(),
                "name": "load-doggie",
                "photoUrls": ["https://example.com/d.jpg"],
                "status": "available",
            },
            name="POST /pet",
        )
