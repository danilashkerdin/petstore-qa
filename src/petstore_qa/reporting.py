"""Reporting seam (DIP): the client and the pytest plugin depend on :class:`Reporter`, Allure is one
implementation. Attachments/labels are derived from metadata — never typed by hand in tests.
"""

from __future__ import annotations

import os
import platform
from contextvars import ContextVar
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

import httpx
import pytest

from petstore_qa import case_meta, contract, defects, traceability
from petstore_qa import config as petstore_config
from petstore_qa.config import IMAGE

LEVEL_NAMES = {
    "smoke": "L0 Smoke",
    "contract": "L1 Contract",
    "functional": "L2 Functional",
    "integration": "L3 Integration",
}
SEVERITY_BY_PRIORITY = {"P0": "blocker", "P1": "critical", "P2": "normal", "P3": "minor"}
_AREA_BY_DIR = {
    "l0_smoke": "Smoke",
    "l1_contract": "Contract",
    "l3_integration": "Integration",
    "security": "Security",
    "isolated": "Isolated",
    "nightly": "Nightly",
}
_AREA_BY_RESOURCE = {"pet": "Pet", "store": "Store", "user": "User"}
_BODY_PREVIEW = 4000

_IN_TEST: ContextVar[bool] = ContextVar("petstore_in_test", default=False)


# ----------------------------------------------------------------------------- test scope
def in_test() -> bool:
    """Whether a test (setup -> teardown) is running right now; gates attachments."""
    return _IN_TEST.get()


def start_test() -> None:
    """Mark the beginning of a test (before fixtures, so their requests are captured too)."""
    _IN_TEST.set(True)


def end_test() -> None:
    """Mark the end of a test (after fixture teardown)."""
    _IN_TEST.set(False)


def allure_enabled(config: pytest.Config) -> bool:
    """Whether allure-pytest is active and this is a real run (not ``--collect-only``)."""
    return config.pluginmanager.hasplugin("allure_pytest") and not config.getoption("collectonly")


# ----------------------------------------------------------------------------- protocol
class Reporter(Protocol):
    """What the framework needs from a reporting backend."""

    def exchange(self, response: httpx.Response) -> None:
        """Record one HTTP request/response pair."""
        ...

    def test_started(self, item: pytest.Item) -> None:
        """Attach labels/links/title derived from the test metadata."""
        ...

    def session_started(self, config: pytest.Config) -> None:
        """Record run environment (image, contract fingerprint, seed, commit)."""
        ...


# ----------------------------------------------------------------------------- Allure backend
def _format_http(head: str, msg: httpx.Request | httpx.Response) -> str:
    lines = [f"{head} · {len(msg.content)} bytes"]
    for key, value in msg.headers.multi_items():
        lines.append(f"{key}: {value}")
    body = msg.content
    if body:
        text = body.decode("utf-8", "replace")
        more = f"... [{len(body)} bytes total]" if len(body) > _BODY_PREVIEW else ""
        lines += ["", text[:_BODY_PREVIEW] + more]
    return "\n".join(lines)


def _properties_escape(value: str) -> str:
    """Escape for Java ``.properties``: backslash, spaces (keys), newlines, non-ASCII."""
    out = value.replace("\\", "\\\\").replace("\n", "\\n").replace(" ", "\\ ")
    return "".join(ch if ord(ch) < 128 else f"\\u{ord(ch):04x}" for ch in out)


def _area(item: pytest.Item) -> str:
    parts = PurePosixPath(item.nodeid).parts
    base = parts.index("tests") if "tests" in parts else len(parts)
    if base + 1 >= len(parts):
        return "Other"
    top = parts[base + 1]
    if top == "l2_functional":
        nested = base + 2 < len(parts)
        return _AREA_BY_RESOURCE.get(parts[base + 2], "Functional") if nested else "Functional"
    return _AREA_BY_DIR.get(top, "Other")


def _level(item: pytest.Item) -> str:
    for name, title in LEVEL_NAMES.items():
        if item.get_closest_marker(name) is not None:
            return title
    return "Nightly"


class AllureReporter:
    """Reporter backed by allure-pytest (imported lazily: the backend is optional)."""

    def exchange(self, response: httpx.Response) -> None:
        if not in_test():
            return
        import allure  # noqa: PLC0415

        request = response.request
        elapsed_ms = response.elapsed.total_seconds() * 1000
        text = (
            f"→ REQUEST\n{_format_http(f'{request.method} {request.url} HTTP/1.1', request)}\n\n"
            f"← RESPONSE ({elapsed_ms:.0f} ms)\n"
            f"{_format_http(f'HTTP/{response.http_version} {response.status_code}', response)}"
        )
        name = f"{request.method} {request.url.path} → {response.status_code}"
        allure.attach(text, name=name, attachment_type=allure.attachment_type.TEXT)

    def test_started(self, item: pytest.Item) -> None:
        import allure  # noqa: PLC0415

        meta = case_meta.case_of(item)
        if meta is None:
            return
        params = getattr(item, "callspec", None)
        suffix = f" [{params.id}]" if params is not None else ""
        allure.dynamic.title(f"{meta.id} · {meta.title}{suffix}")
        allure.dynamic.parent_suite(_level(item))
        allure.dynamic.suite(_area(item))
        allure.dynamic.sub_suite(item.path.stem.removeprefix("test_").replace("_", " "))
        allure.dynamic.severity(SEVERITY_BY_PRIORITY[meta.priority])
        allure.dynamic.label("layer", _level(item))
        allure.dynamic.label("tc", meta.id)
        allure.dynamic.label("priority", meta.priority)
        allure.dynamic.label("requirement", meta.requirement)
        requirement = traceability.requirements().get(meta.requirement)
        if requirement:
            allure.dynamic.label("zone", requirement.zone)
        for risk in meta.risks:
            allure.dynamic.label("risk", risk)
        github = petstore_config.settings().github_url
        referenced = [str(m.args[0]) for m in item.iter_markers("known_bug") if m.args]
        for defect_id in [*referenced, *meta.defects]:
            card = defects.defect(defect_id)
            if card:
                allure.dynamic.link(
                    defects.issue_url(card, github), name=card.id, link_type="issue"
                )

    def session_started(self, config: pytest.Config) -> None:
        raw = str(
            config.getoption("allure_report_dir", default="allure-results") or "allure-results"
        )
        results_dir = Path(raw)
        if not results_dir.is_dir():
            return
        cfg = petstore_config.settings()
        env: dict[str, Any] = {
            "Image": IMAGE,
            "Base URL": cfg.base_url,
            "Contract sha256": contract.spec_sha256(),
            "Run seed": petstore_config.run_seed(),
            "Commit": os.environ.get("GITHUB_SHA", "local"),
            "Run ID": os.environ.get("GITHUB_RUN_ID", "local"),
            "Attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
            "Python": platform.python_version(),
        }
        lines = [
            f"{_properties_escape(key)}={_properties_escape(str(value))}"
            for key, value in env.items()
        ]
        (results_dir / "environment.properties").write_text(
            "\n".join(lines) + "\n", encoding="ascii"
        )


class NullReporter:
    """No-op backend (scripts, load generation, collection)."""

    def exchange(self, response: httpx.Response) -> None:
        return None

    def test_started(self, item: pytest.Item) -> None:
        return None

    def session_started(self, config: pytest.Config) -> None:
        return None


REPORTER: Reporter = AllureReporter()
