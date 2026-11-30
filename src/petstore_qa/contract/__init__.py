"""The frozen OpenAPI contract as the test oracle (ADR-001).

Public surface (kept stable for the tests):

* snapshot: :data:`EXPECTED_SHA256`, :func:`spec_bytes`, :func:`spec_sha256`, :func:`load_spec`,
  :func:`validate_spec`
* operations: :class:`Operation`, :func:`operations`, :func:`operation`
* schema validation: :func:`schema_errors`
* oracles: :func:`violations` / :func:`assert_conforms` (contract),
  :func:`http_semantics_violations` (RFC 9110), :func:`error_schema_errors`
"""

from __future__ import annotations

from petstore_qa.contract.http import (
    body_violations,
    error_schema_errors,
    http_semantics_violations,
    method_violations,
)
from petstore_qa.contract.oracle import assert_conforms, header_violations, violations
from petstore_qa.contract.schemas import schema_errors, xml_violations
from petstore_qa.contract.spec import (
    CONTRACT_PATH,
    EXPECTED_SHA256,
    HTTP_METHODS,
    REPO_ROOT,
    Operation,
    iter_operations,
    load_spec,
    operation,
    operations,
    sha256_hex,
    spec_bytes,
    spec_sha256,
    validate_spec,
)
from petstore_qa.media import FORM, JSON, OCTET, XML, media_type

__all__ = [
    "CONTRACT_PATH",
    "EXPECTED_SHA256",
    "FORM",
    "HTTP_METHODS",
    "JSON",
    "OCTET",
    "REPO_ROOT",
    "XML",
    "Operation",
    "assert_conforms",
    "body_violations",
    "error_schema_errors",
    "header_violations",
    "http_semantics_violations",
    "iter_operations",
    "load_spec",
    "media_type",
    "method_violations",
    "operation",
    "operations",
    "schema_errors",
    "sha256_hex",
    "spec_bytes",
    "spec_sha256",
    "validate_spec",
    "violations",
    "xml_violations",
]
