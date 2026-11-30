"""Access to the frozen OpenAPI snapshot and to its operations."""

from __future__ import annotations

import functools
import hashlib
import json
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from openapi_spec_validator import validate as _validate_openapi

REPO_ROOT = Path(__file__).resolve().parents[3]
CONTRACT_PATH = Path(
    os.environ.get("PETSTORE_CONTRACT_PATH", REPO_ROOT / "contract" / "openapi.json")
)
#: sha256 of the frozen contract. Bump it only together with an intentional snapshot update.
EXPECTED_SHA256 = "db117c373efb193628a3260a0aadfa05a2947f1d64f142a575e228639af183dd"

HTTP_METHODS = frozenset({"get", "put", "post", "delete", "patch", "head", "options", "trace"})


# ----------------------------------------------------------------------------- snapshot
@functools.lru_cache(maxsize=1)
def spec_bytes() -> bytes:
    """Raw bytes of the frozen contract."""
    return CONTRACT_PATH.read_bytes()


def sha256_hex(data: bytes) -> str:
    """Hex sha256 of ``data``."""
    return hashlib.sha256(data).hexdigest()


@functools.lru_cache(maxsize=1)
def spec_sha256() -> str:
    """sha256 of the frozen contract."""
    return sha256_hex(spec_bytes())


@functools.lru_cache(maxsize=1)
def load_spec() -> dict[str, Any]:
    """Parsed frozen contract."""
    return cast(dict[str, Any], json.loads(spec_bytes()))


def validate_spec(spec: dict[str, Any]) -> list[str]:
    """Validate an OpenAPI document; returns human-readable problems (empty when valid)."""
    try:
        _validate_openapi(spec)
    except Exception as exc:  # openapi-spec-validator raises opaque exception types
        return [str(exc)]
    return []


# ----------------------------------------------------------------------------- operations
@dataclass(frozen=True)
class Operation:
    """One operation of the contract."""

    method: str
    path: str
    spec: dict[str, Any]

    @property
    def key(self) -> str:
        """``METHOD /path``."""
        return f"{self.method.upper()} {self.path}"

    @property
    def operation_id(self) -> str:
        """``operationId`` from the contract."""
        return str(self.spec["operationId"])

    @property
    def tag(self) -> str:
        """First tag (``pet`` / ``store`` / ``user``)."""
        return str(self.spec["tags"][0])

    @property
    def request_body(self) -> dict[str, Any] | None:
        """``requestBody`` object or ``None``."""
        rb = self.spec.get("requestBody")
        return rb if isinstance(rb, dict) else None

    @property
    def body_required(self) -> bool:
        """Whether the contract marks the request body as required."""
        rb = self.request_body
        return bool(rb and rb.get("required", False))

    @property
    def request_media_types(self) -> tuple[str, ...]:
        """Content types the contract says the operation accepts."""
        rb = self.request_body
        return tuple(rb["content"]) if rb else ()

    @property
    def declared_statuses(self) -> tuple[str, ...]:
        """Response codes declared by the contract (incl. ``default``)."""
        return tuple(self.spec.get("responses", {}))

    def response(self, status: int | str) -> dict[str, Any] | None:
        """Response object for ``status`` (exact match, then ``default``)."""
        responses = self.spec.get("responses", {})
        key = str(status)
        if key in responses:
            return cast(dict[str, Any], responses[key])
        return cast(dict[str, Any] | None, responses.get("default"))

    def response_media_types(self, status: int | str) -> tuple[str, ...]:
        """Content types declared for ``status``."""
        r = self.response(status)
        return tuple(r.get("content", {})) if r else ()

    def response_schema(self, status: int | str, media_type: str) -> dict[str, Any] | None:
        """Schema declared for ``status`` + ``media_type`` (or ``None``)."""
        r = self.response(status)
        if not r:
            return None
        return cast(dict[str, Any] | None, r.get("content", {}).get(media_type, {}).get("schema"))

    def response_headers(self, status: int | str) -> dict[str, Any]:
        """Headers declared for ``status``."""
        r = self.response(status)
        return r.get("headers", {}) if r else {}

    @property
    def security(self) -> list[dict[str, list[str]]] | None:
        """Security requirements; ``None`` means "inherit global" (which is absent here)."""
        sec = self.spec.get("security")
        return sec if isinstance(sec, list) else None

    @property
    def required_schemes(self) -> tuple[str, ...]:
        """Names of the security schemes this operation requires (empty = public)."""
        sec = self.security if self.security is not None else load_spec().get("security")
        return tuple(scheme for req in sec or [] for scheme in req)


@functools.lru_cache(maxsize=1)
def operations() -> tuple[Operation, ...]:
    """All operations of the contract in document order."""
    ops: list[Operation] = []
    for path, item in load_spec()["paths"].items():
        for method, spec in item.items():
            if method in HTTP_METHODS:
                ops.append(Operation(method, path, spec))
    return tuple(ops)


def operation(method: str, path: str) -> Operation:
    """Look up an operation by ``method`` + ``path`` template (e.g. ``/pet/{petId}``)."""
    method = method.lower()
    for op in operations():
        if op.method == method and op.path == path:
            return op
    raise KeyError(f"{method.upper()} {path} is not in the contract")


def iter_operations() -> Iterator[Operation]:
    """Iterate over all operations."""
    return iter(operations())
