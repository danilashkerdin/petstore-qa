"""Security — information disclosure: versions, frameworks, internal class names."""

from __future__ import annotations

import re

import pytest

from petstore_qa.case_meta import case, known_bug
from petstore_qa.client import PetstoreClient
from petstore_qa.ids import RunIds
from petstore_qa.models import make_pet

pytestmark = [pytest.mark.contract, pytest.mark.security]

JAVA_CLASS = re.compile(r"(?:class |io\.swagger\.|java\.lang\.)")


@case(
    id="TC-SEC-DISC-001",
    title="Server header does not disclose the server version",
    priority="P2",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@known_bug("DEF-019")
def test_server_header_version(client: PetstoreClient) -> None:
    server = client.get_pet(1).headers.get("Server", "")
    assert not re.search(r"\d+\.\d+", server), f"Server header discloses a version: {server!r}"


@case(
    id="TC-SEC-DISC-002",
    title="OPTIONS does not publish a framework-generated WADL with versions",
    priority="P2",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@known_bug("DEF-019")
def test_options_wadl_disclosure(client: PetstoreClient) -> None:
    response = client.api(
        "OPTIONS", "/pet/1", accept=None
    )  # no Accept: the framework answers with WADL
    assert "wadl" not in response.headers.get("content-type", "").lower(), response.text[:200]
    assert "generatedBy" not in response.text


@case(
    id="TC-SEC-DISC-003",
    title="Error messages do not leak Java class names or request object dumps",
    priority="P2",
    requirement="RQ-SEC-DATA",
    risks=("R-12",),
)
@known_bug("DEF-019")
def test_error_messages_hide_internals(client: PetstoreClient, ids: RunIds) -> None:
    responses = [
        client.get_pet("abc"),  # "couldn't convert `abc` to type `class java.lang.Long`"
        client.add_pet(make_pet(ids.next()), content_type=None),  # dumps the RequestBody object
    ]
    for response in responses:
        assert response.status_code >= 400
        assert not JAVA_CLASS.search(response.text), response.text[:300]
