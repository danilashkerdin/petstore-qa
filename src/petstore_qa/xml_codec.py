"""XML request bodies in the dialect the service accepts (JAXB-style).

Lists are wrapped in the key element; the item element is ``photoUrl`` / ``tag`` / ``item``.
Nested mappings become nested elements. ``None`` values are omitted.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from xml.sax.saxutils import escape

_LIST_ITEM_TAGS = {"photoUrls": "photoUrl", "tags": "tag"}


def xml_body(root: str, data: Mapping[str, Any]) -> str:
    """Encode ``data`` as ``<root>…</root>``."""
    return f"<{root}>{_children(data)}</{root}>"


def _children(data: Mapping[str, Any]) -> str:
    return "".join(_child(key, value) for key, value in data.items() if value is not None)


def _child(key: str, value: Any) -> str:
    if isinstance(value, Mapping):
        return f"<{key}>{_children(value)}</{key}>"
    if isinstance(value, Sequence) and not isinstance(value, str | bytes):
        item = _LIST_ITEM_TAGS.get(key, "item")
        inner = "".join(_item(item, v) for v in value if v is not None)
        return f"<{key}>{inner}</{key}>"
    return f"<{key}>{_text(value)}</{key}>"


def _item(item: str, value: Any) -> str:
    inner = _children(value) if isinstance(value, Mapping) else escape(str(value))
    return f"<{item}>{inner}</{item}>"


def _text(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    return escape(str(value))
