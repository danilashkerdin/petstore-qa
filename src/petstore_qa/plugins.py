"""pytest plugin (entry point ``petstore_qa`` in pyproject) — wiring only.

Rules live in :mod:`petstore_qa.rules`, Allure labels in :mod:`petstore_qa.reporting`.
"""

from __future__ import annotations

import pytest

from petstore_qa import config as petstore_config
from petstore_qa import contract, reporting, rules


def pytest_report_header(config: pytest.Config) -> list[str]:
    cfg = petstore_config.settings()
    seed = petstore_config.run_seed()
    return [
        f"petstore: {cfg.base_url} · contract sha256 {contract.spec_sha256()[:12]}…",
        f"run seed {seed} (reproduce with PETSTORE_RUN_SEED={seed})",
    ]


def pytest_sessionstart(session: pytest.Session) -> None:
    if reporting.allure_enabled(session.config):
        reporting.REPORTER.session_started(session.config)


def pytest_collection_modifyitems(
    session: pytest.Session, config: pytest.Config, items: list[pytest.Item]
) -> None:
    problems = rules.collection_problems(items)
    if problems:
        raise pytest.UsageError("test metadata violations:\n  - " + "\n  - ".join(problems))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    # before any fixture: requests made inside fixtures are captured as well
    reporting.start_test()


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_call(item: pytest.Item) -> None:
    # allure-pytest rewrites the test name at the end of its setup hookwrapper,
    # so dynamic labels/title are applied here, at the start of the call phase
    if reporting.allure_enabled(item.config):
        reporting.REPORTER.test_started(item)


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item: pytest.Item, nextitem: pytest.Item | None) -> None:
    reporting.end_test()
