"""Encoding of request bodies for the media types the contract accepts (strategy per media type).

Adding a media type = registering one encoder (open for extension, closed for modification).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from petstore_qa.media import FORM, JSON, media_type

Encoder = Callable[[Any], bytes]


@dataclass(frozen=True)
class Payload:
    """Bytes ready to send plus the ``Content-Type`` to declare (``None`` = no header)."""

    data: bytes
    content_type: str | None


def _json_encoder(body: Any) -> bytes:
    return json.dumps(body).encode()


def _form_value(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def _form_encoder(body: Mapping[str, Any]) -> bytes:
    flat = {k: _form_value(v) for k, v in body.items() if v is not None}
    return urlencode(flat).encode()


_ENCODERS: dict[str, Encoder] = {JSON: _json_encoder, FORM: _form_encoder}


def register_encoder(content_type: str, encoder: Encoder) -> None:
    """Teach :func:`encode` a new structured media type."""
    _ENCODERS[media_type(content_type)] = encoder


def encode(body: Any, content_type: str | None) -> Payload | None:
    """Encode ``body`` for ``content_type``; ``None`` body → ``None`` payload (no body at all).

    Raw ``str`` / ``bytes`` / ``bytearray`` are sent as-is. Structured bodies need a registered
    encoder for their media type; ``content_type=None`` sends raw bytes without the header.
    """
    if body is None:
        return None
    if isinstance(body, bytes | bytearray):
        return Payload(bytes(body), content_type)
    if isinstance(body, str):
        return Payload(body.encode(), content_type)
    mime = media_type(content_type)
    encoder = _ENCODERS.get(mime)
    if encoder is None:
        raise ValueError(f"don't know how to encode {type(body).__name__} as {content_type!r}")
    return Payload(encoder(body), content_type)
