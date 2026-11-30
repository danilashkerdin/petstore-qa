"""Requirement registry for traceability (ADR-006).

One ``RQ-…`` per contract operation (keyed by ``operationId``) plus the quality attributes
from docs/03-risk-assessment.md §3. The generated traceability matrix and the collection-time
validation both read this module, so the documentation and the code cannot disagree.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from petstore_qa import contract

# operationId → requirement id (see docs/03-risk-assessment.md §3)
OPERATION_REQUIREMENTS: dict[str, str] = {
    "addPet": "RQ-PET-ADD",
    "updatePet": "RQ-PET-UPD",
    "findPetsByStatus": "RQ-PET-FBS",
    "findPetsByTags": "RQ-PET-FBT",
    "getPetById": "RQ-PET-GET",
    "updatePetWithForm": "RQ-PET-FRM",
    "deletePet": "RQ-PET-DEL",
    "uploadFile": "RQ-PET-UPL",
    "getInventory": "RQ-INV-GET",
    "placeOrder": "RQ-ORD-PLC",
    "getOrderById": "RQ-ORD-GET",
    "deleteOrder": "RQ-ORD-DEL",
    "createUser": "RQ-USR-CRT",
    "createUsersWithListInput": "RQ-USR-LST",
    "loginUser": "RQ-USR-LOG",
    "logoutUser": "RQ-USR-LGO",
    "getUserByName": "RQ-USR-GET",
    "updateUser": "RQ-USR-UPD",
    "deleteUser": "RQ-USR-DEL",
}

# id → (title, zone, source)
QUALITY_REQUIREMENTS: dict[str, tuple[str, str, str]] = {
    "RQ-SPEC-VALID": ("Frozen contract is a valid OpenAPI 3.0 document", "Z4", "ADR-001"),
    "RQ-SPEC-DRIFT": (
        "Deployed contract equals the frozen snapshot byte-for-byte",
        "Z4",
        "ADR-001",
    ),
    "RQ-HTTP-SEM": (
        "RFC 9110 semantics: 405 + Allow, 415, body matches Content-Type, XML well-formed",
        "Z4",
        "RFC 9110",
    ),
    "RQ-SEC-AUTHN": ("login rejects invalid credentials with 400", "Z2", "Contract loginUser"),
    "RQ-SEC-AUTHZ": (
        "Declared security schemes are enforced (401/403 without valid credentials)",
        "Z2",
        "Contract security",
    ),
    "RQ-SEC-DATA": (
        "Responses expose no secrets or internals (passwords, Java classes, temp paths, versions)",
        "Z2",
        "OWASP ASVS V13/V14",
    ),
    "RQ-SEC-HDR": ("Security headers and restrictive CORS", "Z4", "OWASP Secure Headers"),
    "RQ-SEC-INJ": ("Resistance to XXE, SQL injection, stored XSS payloads", "Z3", "OWASP ASVS V5"),
    "RQ-ROB-5XX": ("No client input causes a 5xx", "Z5", "RFC 9110 §15.6.1"),
    "RQ-STATE-INT": ("No input makes the service unusable for other clients", "Z1", "ADR-003"),
}


@dataclass(frozen=True)
class Requirement:
    """One requirement."""

    id: str
    title: str
    zone: str
    source: str
    operation_id: str | None = None

    @property
    def operation_key(self) -> str | None:
        """``METHOD /path`` of the related operation, if any."""
        if not self.operation_id:
            return None
        for op in contract.operations():
            if op.operation_id == self.operation_id:
                return op.key
        return None


@lru_cache(maxsize=1)
def requirements() -> dict[str, Requirement]:
    """All requirements keyed by id (sorted)."""
    regs: dict[str, Requirement] = {}
    for op in contract.operations():
        rq = OPERATION_REQUIREMENTS.get(op.operation_id)
        if rq is None:
            raise ValueError(f"operation {op.key} ({op.operation_id}) has no requirement id")
        regs[rq] = Requirement(
            id=rq,
            title=f"{op.key} — {op.spec.get('summary', op.operation_id)}",
            zone={"pet": "Z3", "store": "Z1", "user": "Z2"}[op.tag],
            source=f"Contract `{op.operation_id}`",
            operation_id=op.operation_id,
        )
    for rq, (title, zone, source) in QUALITY_REQUIREMENTS.items():
        regs[rq] = Requirement(id=rq, title=title, zone=zone, source=source)
    return dict(sorted(regs.items()))


def requirement_for_operation(method: str, path: str) -> str:
    """``RQ-…`` id of a contract operation."""
    return OPERATION_REQUIREMENTS[contract.operation(method, path).operation_id]


_RISK_ROW = re.compile(r"^\|\s*(R-\d{2})\s*\|", re.MULTILINE)
_INTERP_ROW = re.compile(r"^\|\s*(I-\d+)\s*\|", re.MULTILINE)


@lru_cache(maxsize=1)
def risk_ids() -> tuple[str, ...]:
    """Risk ids parsed from the risk register table of docs/03-risk-assessment.md."""
    text = (contract.REPO_ROOT / "docs" / "03-risk-assessment.md").read_text(encoding="utf-8")
    return tuple(_RISK_ROW.findall(text))


@lru_cache(maxsize=1)
def interpretation_ids() -> tuple[str, ...]:
    """Fixed-interpretation ids (``I-…``) parsed from docs/03-risk-assessment.md."""
    text = (contract.REPO_ROOT / "docs" / "03-risk-assessment.md").read_text(encoding="utf-8")
    return tuple(_INTERP_ROW.findall(text))
