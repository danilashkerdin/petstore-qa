"""Media types used across the contract, the client and the oracle."""

from __future__ import annotations

JSON = "application/json"
XML = "application/xml"
FORM = "application/x-www-form-urlencoded"
OCTET = "application/octet-stream"


def media_type(content_type: str | None) -> str:
    """MIME type without parameters, lower-case.

    ``application/json; charset=utf-8`` becomes ``application/json``;
    a missing header becomes ``""``.
    """
    return (content_type or "").split(";")[0].strip().lower()
