"""Typed HTTP client for the 19 contract operations (docs/02-architecture.md §2-3).

Design rules:

* one method per operation, each a single line on top of :meth:`PetstoreClient._send` (DRY);
* every method returns the raw :class:`httpx.Response` - nothing is hidden from the test;
* ``content_type`` / ``accept`` / ``headers`` are explicit so media-type and security negative
  tests go through the same code path as happy-path tests;
* reporting goes through the :class:`~petstore_qa.reporting.Reporter` protocol (DIP): the client
  does not know about Allure.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any
from urllib.parse import quote

import httpx

from petstore_qa import codec, coverage, reporting
from petstore_qa.codec import Payload
from petstore_qa.config import Settings
from petstore_qa.config import settings as default_settings
from petstore_qa.media import JSON, OCTET

#: anything :func:`petstore_qa.codec.encode` understands: dict/list (structured), str/bytes (raw),
#: or None (no body)
Body = Any
Headers = Mapping[str, str] | None
Params = Sequence[tuple[str, str]]

_UPLOAD_PNG = b"\x89PNG\r\n\x1a\n fake-image-payload \x00"


def path_param(value: int | str) -> str:
    """Encode a value as a single path segment (``a/b`` → ``a%2Fb``), as SDK generators do."""
    return quote(str(value), safe="")


def multi(name: str, values: str | Iterable[str] | None) -> list[tuple[str, str]]:
    """Repeat ``name`` for every value (OpenAPI ``style=form, explode=true``)."""
    if values is None:
        return []
    many = [values] if isinstance(values, str) else list(values)
    return [(name, v) for v in many]


class PetstoreClient:
    """Synchronous client bound to one base URL."""

    def __init__(
        self,
        config: Settings | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        reporter: reporting.Reporter | None = None,
    ) -> None:
        self.config = config or default_settings()
        self._reporter = reporter if reporter is not None else reporting.REPORTER
        self._http = httpx.Client(
            base_url=self.config.base_url,
            timeout=self.config.timeout,
            transport=transport,
            headers={"Accept": JSON},
        )

    def close(self) -> None:
        """Release connections."""
        self._http.close()

    # ------------------------------------------------------------------ transport
    def request(
        self,
        method: str,
        path: str,
        *,
        params: Params | None = None,
        payload: Payload | None = None,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """Send to ``path`` (relative to ``base_url``) and return the raw response.

        ``payload.content_type=None`` sends the body without a ``Content-Type`` header;
        ``accept=None`` sends no ``Accept`` header.
        """
        hdrs: dict[str, str] = dict(headers or {})
        if accept is not None:
            hdrs["Accept"] = accept
        if payload is not None and payload.content_type is not None:
            hdrs["Content-Type"] = payload.content_type
        http_request = self._http.build_request(
            method.upper(),
            path,
            params=params,  # type: ignore[arg-type]
            headers=hdrs,
            content=payload.data if payload is not None else None,
        )
        if accept is None:
            del http_request.headers["Accept"]  # httpx adds ``Accept: */*`` by default
        response = self._http.send(http_request)
        coverage.COVERAGE.record(response.request.method, response.request.url.path)
        self._reporter.exchange(response)
        return response

    def _send(
        self,
        method: str,
        path: str,
        *,
        params: Params | None = None,
        body: Any = None,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """Send to an API path (``/api/v3`` prefix added); ``body`` is encoded for ``content_type``.

        ``content_type=None`` sends the body without a ``Content-Type`` header;
        ``accept=None`` sends no ``Accept`` header.
        """
        return self.request(
            method,
            self.config.api_prefix + path,
            params=params,
            payload=codec.encode(body, content_type),
            accept=accept,
            headers=headers,
        )

    def api(
        self,
        method: str,
        path: str,
        *,
        params: Params | None = None,
        headers: Headers = None,
        accept: str | None = JSON,
    ) -> httpx.Response:
        """Raw request to an API path without a body (transport-level tests: PATCH, HEAD, …)."""
        return self.request(
            method,
            self.config.api_prefix + path,
            params=params,
            headers=headers,
            accept=accept,
        )

    # ------------------------------------------------------------------ pet
    def add_pet(
        self,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /pet`` - addPet."""
        return self._send(
            "POST", "/pet", body=body, content_type=content_type, accept=accept, headers=headers
        )

    def update_pet(
        self,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``PUT /pet`` - updatePet."""
        return self._send(
            "PUT", "/pet", body=body, content_type=content_type, accept=accept, headers=headers
        )

    def find_pets_by_status(
        self,
        statuses: str | Iterable[str] | None,
        *,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``GET /pet/findByStatus`` - repeated ``status`` parameters."""
        return self.api(
            "GET",
            "/pet/findByStatus",
            params=multi("status", statuses),
            accept=accept,
            headers=headers,
        )

    def find_pets_by_tags(
        self,
        tags: str | Iterable[str] | None,
        *,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``GET /pet/findByTags`` - repeated ``tags`` parameters."""
        return self.api(
            "GET", "/pet/findByTags", params=multi("tags", tags), accept=accept, headers=headers
        )

    def get_pet(
        self, pet_id: int | str, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``GET /pet/{petId}`` - getPetById."""
        return self.api("GET", f"/pet/{path_param(pet_id)}", accept=accept, headers=headers)

    def update_pet_with_form(
        self,
        pet_id: int | str,
        *,
        name: str | None = None,
        status: str | None = None,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /pet/{petId}`` - updatePetWithForm (query ``name`` / ``status``)."""
        params = multi("name", name) + multi("status", status)
        return self.api(
            "POST", f"/pet/{path_param(pet_id)}", params=params, accept=accept, headers=headers
        )

    def delete_pet(
        self,
        pet_id: int | str,
        *,
        api_key: str | None = None,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``DELETE /pet/{petId}`` - deletePet."""
        hdrs = dict(headers or {})
        if api_key is not None:
            hdrs["api_key"] = api_key
        return self.api("DELETE", f"/pet/{path_param(pet_id)}", accept=accept, headers=hdrs)

    def upload_image(
        self,
        pet_id: int | str,
        data: bytes | None = _UPLOAD_PNG,
        *,
        additional_metadata: str | None = None,
        content_type: str | None = OCTET,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /pet/{petId}/uploadImage`` - uploadFile (``octet-stream`` body)."""
        return self._send(
            "POST",
            f"/pet/{path_param(pet_id)}/uploadImage",
            params=multi("additionalMetadata", additional_metadata),
            body=data,
            content_type=content_type,
            accept=accept,
            headers=headers,
        )

    # ------------------------------------------------------------------ store
    def get_inventory(
        self, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``GET /store/inventory`` - getInventory."""
        return self.api("GET", "/store/inventory", accept=accept, headers=headers)

    def place_order(
        self,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /store/order`` - placeOrder."""
        return self._send(
            "POST",
            "/store/order",
            body=body,
            content_type=content_type,
            accept=accept,
            headers=headers,
        )

    def get_order(
        self, order_id: int | str, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``GET /store/order/{orderId}`` - getOrderById."""
        return self.api(
            "GET", f"/store/order/{path_param(order_id)}", accept=accept, headers=headers
        )

    def delete_order(
        self, order_id: int | str, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``DELETE /store/order/{orderId}`` - deleteOrder."""
        return self.api(
            "DELETE", f"/store/order/{path_param(order_id)}", accept=accept, headers=headers
        )

    # ------------------------------------------------------------------ user
    def create_user(
        self,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /user`` - createUser."""
        return self._send(
            "POST", "/user", body=body, content_type=content_type, accept=accept, headers=headers
        )

    def create_users_with_list(
        self,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``POST /user/createWithList`` - createUsersWithListInput."""
        return self._send(
            "POST",
            "/user/createWithList",
            body=body,
            content_type=content_type,
            accept=accept,
            headers=headers,
        )

    def login(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``GET /user/login`` - loginUser."""
        params = multi("username", username) + multi("password", password)
        return self.api("GET", "/user/login", params=params, accept=accept, headers=headers)

    def logout(self, *, accept: str | None = JSON, headers: Headers = None) -> httpx.Response:
        """``GET /user/logout`` - logoutUser."""
        return self.api("GET", "/user/logout", accept=accept, headers=headers)

    def get_user(
        self, username: str, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``GET /user/{username}`` - getUserByName."""
        return self.api("GET", f"/user/{path_param(username)}", accept=accept, headers=headers)

    def update_user(
        self,
        username: str,
        body: Any,
        *,
        content_type: str | None = JSON,
        accept: str | None = JSON,
        headers: Headers = None,
    ) -> httpx.Response:
        """``PUT /user/{username}`` - updateUser."""
        return self._send(
            "PUT",
            f"/user/{path_param(username)}",
            body=body,
            content_type=content_type,
            accept=accept,
            headers=headers,
        )

    def delete_user(
        self, username: str, *, accept: str | None = JSON, headers: Headers = None
    ) -> httpx.Response:
        """``DELETE /user/{username}`` - deleteUser."""
        return self.api("DELETE", f"/user/{path_param(username)}", accept=accept, headers=headers)
