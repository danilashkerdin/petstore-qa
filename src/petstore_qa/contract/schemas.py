"""Validation of payloads against schemas addressed by a JSON pointer into the contract.

JSON: jsonschema Draft 4 (OpenAPI 3.0 schemas) with ``$ref`` resolved through ``definitions``.
XML: well-formedness (defusedxml) plus the root element declared by ``xml.name``.
"""

from __future__ import annotations

import copy
import functools
from typing import Any
from xml.etree.ElementTree import Element

from defusedxml.ElementTree import fromstring as _xml_fromstring
from jsonschema import Draft4Validator, FormatChecker
from jsonschema.protocols import Validator

from petstore_qa.contract.spec import Operation, load_spec

_REF_PREFIX = "#/components/schemas/"


# ----------------------------------------------------------------------------- JSON Schema
@functools.lru_cache(maxsize=1)
def _definitions() -> dict[str, Any]:
    """``components/schemas`` with internal refs rewritten to ``#/definitions/<name>``."""
    defs: dict[str, Any] = copy.deepcopy(load_spec()["components"]["schemas"])
    for schema in defs.values():
        _rewrite_refs(schema)
    return defs


def _rewrite_refs(node: Any) -> None:
    """In place: ``#/components/schemas/X`` → ``#/definitions/X`` (recursively)."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str) and value.startswith(_REF_PREFIX):
                node[key] = "#/definitions/" + value.removeprefix(_REF_PREFIX)
            else:
                _rewrite_refs(value)
    elif isinstance(node, list):
        for item in node:
            _rewrite_refs(item)


def pointer_escape(token: str) -> str:
    """Escape a token for a JSON pointer (RFC 6901): ``~`` → ``~0``, ``/`` → ``~1``."""
    return token.replace("~", "~0").replace("/", "~1")


@functools.lru_cache(maxsize=4096)
def _validator(pointer: str) -> Validator:
    """Draft-4 validator for a self-contained copy of the schema at ``pointer`` (RFC 6901)."""
    schema: Any = load_spec()
    for part in pointer.removeprefix("/").split("/"):
        token = part.replace("~1", "/").replace("~0", "~")
        schema = schema[int(token)] if isinstance(schema, list) else schema[token]
    self_contained = copy.deepcopy(schema)
    _rewrite_refs(self_contained)
    self_contained["definitions"] = _definitions()
    return Draft4Validator(self_contained, format_checker=FormatChecker())


def schema_pointer(op: Operation, status: int | str, media_type: str) -> str:
    """JSON pointer of the response schema for ``op`` / ``status`` / ``media_type``."""
    key = str(status) if str(status) in op.spec["responses"] else "default"
    return (
        f"/paths/{pointer_escape(op.path)}/{op.method}/responses/{key}"
        f"/content/{pointer_escape(media_type)}/schema"
    )


def schema_errors(instance: Any, pointer: str) -> list[str]:
    """Validate ``instance`` against the schema at ``pointer``; returns readable problems."""
    return [
        f"{'/'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
        for err in _validator(pointer).iter_errors(instance)
    ]


# ----------------------------------------------------------------------------- XML
def parse_xml(body: str) -> Element | str:
    """Parsed root element or an error message when the body is not well-formed."""
    try:
        return _xml_fromstring(body)
    except Exception as exc:  # any parse failure means "not well-formed"
        return f"XML body is not well-formed: {type(exc).__name__}"


def _resolve(schema: dict[str, Any]) -> dict[str, Any]:
    seen = 0
    while "$ref" in schema and seen < 16:
        assert schema["$ref"].startswith("#/"), f"external refs are not supported: {schema['$ref']}"
        node: Any = load_spec()
        for part in schema["$ref"][2:].split("/"):
            node = node[part]
        schema = node
        seen += 1
    return schema


def xml_violations(body: str, schema: dict[str, Any] | None) -> list[str]:
    """Well-formed XML + root element as declared by ``xml.name`` (arrays are not name-checked)."""
    root = parse_xml(body)
    if isinstance(root, str):
        return [root]
    if not schema:
        return []
    resolved = _resolve(schema)
    expected = resolved.get("xml", {}).get("name")
    if resolved.get("type") == "array" or not expected or expected.startswith("#"):
        return []
    tag = root.tag.rsplit("}", 1)[-1]
    if tag.lower() != expected.lower():
        return [f"XML root element is <{tag}>, contract declares <{expected}>"]
    return []
