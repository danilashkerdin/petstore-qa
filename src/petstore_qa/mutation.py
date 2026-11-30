"""Mutation control: prove the suite *fails* when the service misbehaves (negative control).

A tiny reverse proxy sits between the tests and the real service and applies one ``Mutation`` to
every successful API response (drop a field, change a type, break the content type, …). The suite
must go red for every mutation and stay green for the ``none`` control. Surviving mutations mean
the tests are blind to that class of defects.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx

CONTENT_TYPE = "Content-Type".lower()
HopByHop = {
    "host",
    "connection",
    "content-length",
    "transfer-encoding",
    "content-encoding",
    "accept-encoding",
    "keep-alive",
}


@dataclass
class Served:
    """A response on its way back to the tests, ready to be mutated."""

    status: int
    headers: list[tuple[str, str]]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body)

    def set_json(self, value: Any) -> None:
        self.body = json.dumps(value).encode()

    def set_header(self, name: str, value: str) -> None:
        self.headers = [(k, v) for k, v in self.headers if k.lower() != name.lower()]
        self.headers.append((name, value))

    def drop_header(self, name: str) -> None:
        self.headers = [(k, v) for k, v in self.headers if k.lower() != name.lower()]

    @property
    def is_json(self) -> bool:
        return any(
            k.lower() == CONTENT_TYPE and v.split(";")[0].strip() == "application/json"
            for k, v in self.headers
        )

    @property
    def is_success(self) -> bool:
        return 200 <= self.status < 300


Mutator = Callable[[Served], None]


def _edit_object(r: Served, edit: Callable[[dict[str, Any]], None]) -> None:
    """Apply ``edit`` to the body object (or the first element of an array body)."""
    value = r.json()
    obj = _first_object(value)
    if obj is None:
        r.set_json({})
        return
    edit(obj)
    r.set_json(value)


def _drop_one_field(obj: dict[str, Any]) -> None:
    for key in ("name", "status", "quantity", "username", "code", "message"):
        if key in obj:
            del obj[key]
            return
    obj.pop(next(iter(obj)))


def _wrong_type(obj: dict[str, Any]) -> None:
    if "id" in obj:
        obj["id"] = "not-an-int"
    else:
        obj[next(iter(obj))] = "mutated"


def _enum_violation(obj: dict[str, Any]) -> None:
    if "status" in obj:
        obj["status"] = "mutated"
    elif "complete" in obj:
        obj["complete"] = "yes"


def _first_object(value: Any) -> dict[str, Any] | None:
    """The object to mutate: the body itself, or the first element of an array body."""
    if isinstance(value, dict):
        return value
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return value[0]
    return None


def _payload_shape(r: Served) -> None:
    value = r.json()
    r.set_json([value] if isinstance(value, dict) else (value[0] if value else {}))


def _status_500(r: Served) -> None:
    if r.is_success:
        r.status = 500


def _content_type_xml(r: Served) -> None:
    if r.is_json:
        r.set_header(CONTENT_TYPE, "application/xml")


def _plain_text(r: Served) -> None:
    if r.is_json:
        r.body = b"ok"


def _drop_login_headers(r: Served) -> None:
    r.drop_header("X-Rate-Limit")
    r.drop_header("X-Expires-After")


@dataclass(frozen=True)
class Mutation:
    name: str
    description: str
    apply: Mutator


MUTATIONS: tuple[Mutation, ...] = (
    Mutation(
        "drop-field",
        "a field disappears from the payload",
        lambda r: _edit_object(r, _drop_one_field),
    ),
    Mutation(
        "wrong-type", "a numeric field becomes a string", lambda r: _edit_object(r, _wrong_type)
    ),
    Mutation(
        "enum-violation",
        "status is set outside the enum",
        lambda r: _edit_object(r, _enum_violation),
    ),
    Mutation("payload-shape", "object ↔ array shape is swapped", _payload_shape),
    Mutation("status-500", "successful responses become 500", _status_500),
    Mutation("content-type-xml", "JSON served as application/xml", _content_type_xml),
    Mutation("plain-text", "plain text served as application/json", _plain_text),
    Mutation("drop-login-headers", "X-Rate-Limit / X-Expires-After disappear", _drop_login_headers),
)
CONTROL = Mutation("none", "control: proxy is transparent", lambda r: None)


# ----------------------------------------------------------------------------- the proxy
class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    upstream: str
    mutate: Mutator

    def log_message(self, *args: object) -> None:  # quiet
        return None

    def _handle(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HopByHop}
        headers["Accept-Encoding"] = "identity"
        try:
            upstream = httpx.request(
                self.command or "GET",
                f"{self.upstream}{self.path}",
                headers=headers,
                content=body,
                timeout=15,
            )
        except httpx.HTTPError as exc:
            self.send_error(502, str(exc))
            return
        served = Served(
            upstream.status_code,
            [(k, v) for k, v in upstream.headers.multi_items() if k.lower() not in HopByHop],
            upstream.content,
        )
        if "/api/v3/" in self.path and served.is_success:
            with suppress(
                ValueError, TypeError, KeyError, StopIteration
            ):  # not JSON / unexpected shape
                self.mutate(served)
        self.send_response(served.status)
        for key, value in served.headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(served.body)))
        self.end_headers()
        self.wfile.write(served.body)

    # every verb maps to the same handler (N815: http.server expects these exact names)
    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = do_TRACE = _handle  # noqa: N815


@contextmanager
def mutation_proxy(upstream: str, mutate: Mutator) -> Iterator[str]:
    """Run the proxy in a background thread; yields its base URL."""
    handler = type(
        "_BoundHandler",
        (_Handler,),
        {"upstream": upstream.rstrip("/"), "mutate": staticmethod(mutate)},
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
