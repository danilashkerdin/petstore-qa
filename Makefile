# One-command entry points. Everything CI does can be reproduced locally with `make ci-local`.
# Dependencies are managed by uv (https://docs.astral.sh/uv/) — no global installs needed.

SHELL := /bin/bash
.DEFAULT_GOAL := help
UV ?= uv
BASE_URL ?= http://localhost:8080
IMAGE := swaggerapi/petstore3@sha256:7013040e865d642be5ddafd113116710acdb16addb0c4c59d29f0a6d68d2aa93
COMMIT ?= $(shell git rev-parse --short HEAD 2>/dev/null || echo local)

PYTEST := $(UV) run --frozen pytest
# Everything that is allowed to touch a shared container: no poison, no seed destruction, not nightly-only.
GATE_MARKERS := not poison and not destructive_to_seed and not nightly_only

.PHONY: help install up down restart status lint typecheck fmt test coverage smoke contract functional integration security isolated nightly fuzz fuzz-baseline load report docs docs-check defects-sync mutation release-gate ci-local clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------- environment
install: ## Create .venv and install all dependency groups
	$(UV) sync --frozen --all-groups

up: ## Start the service under test (docker compose, pinned digest)
	docker compose up -d --wait --force-recreate

down: ## Stop the service
	docker compose down

restart: ## Restart the service = reset ALL in-memory state
	docker compose restart petstore
	@until curl -sf $(BASE_URL)/api/v3/pet/1 >/dev/null; do sleep 1; done; echo "petstore is up at $(BASE_URL)"

status: ## Show service health and contract fingerprint
	@curl -sf $(BASE_URL)/api/v3/pet/1 >/dev/null && echo "service: UP at $(BASE_URL)" || (echo "service: DOWN"; exit 1)
	@echo "served contract sha256: $$(curl -s $(BASE_URL)/api/v3/openapi.json | shasum -a 256 | cut -c1-64)"
	@echo "frozen contract sha256: $$(shasum -a 256 contract/openapi.json | cut -c1-64)"

# ---------------------------------------------------------------- static checks
lint: ## ruff (lint + format check)
	$(UV) run --frozen ruff check .
	$(UV) run --frozen ruff format --check .

typecheck: ## mypy strict
	$(UV) run --frozen mypy

fmt: ## Auto-format and fix
	$(UV) run --frozen ruff check --fix .
	$(UV) run --frozen ruff format .

# ---------------------------------------------------------------- test levels (pyramid)
test: ## PR gate: all levels except poison/destructive/nightly (API coverage summary at the end)
	$(PYTEST) -m "$(GATE_MARKERS)"

coverage: ## Same as `test` but fail when any contract operation was not exercised (CI mode)
	PETSTORE_REQUIRE_API_COVERAGE=1 $(PYTEST) -m "$(GATE_MARKERS)"

smoke: ## L0 — critical path (< 60 s)
	$(PYTEST) tests/l0_smoke

contract: ## L1 — contract & HTTP semantics
	$(PYTEST) tests/l1_contract

functional: ## L2 — per-operation behaviour
	$(PYTEST) tests/l2_functional

integration: ## L3 — business flows
	$(PYTEST) tests/l3_integration

security: ## Security checks (cross-cutting)
	$(PYTEST) tests/security

isolated: ## Poison & destructive-to-seed tests — REQUIRES a disposable container (it will be reset before and after)
	docker compose restart petstore >/dev/null && until curl -sf $(BASE_URL)/api/v3/pet/1 >/dev/null; do sleep 1; done
	$(PYTEST) -m "poison or destructive_to_seed" --alluredir=allure-results-isolated --clean-alluredir
	docker compose restart petstore >/dev/null

nightly: ## Everything that is too slow for the PR gate: fuzz + load
	$(PYTEST) tests/nightly

fuzz: ## Property-based fuzzing with Schemathesis (baseline diff) — resets the container first
	docker compose restart petstore >/dev/null && until curl -sf $(BASE_URL)/api/v3/pet/1 >/dev/null; do sleep 1; done
	$(UV) run --frozen pytest tests/nightly/test_fuzz_contract.py

fuzz-baseline: ## Rewrite fuzz/baseline.json from the current findings (annotate new entries!)
	$(UV) run --frozen python scripts/fuzz_diff.py --update-baseline

load: ## Load smoke profile with Locust and threshold checks
	$(UV) run --frozen --group load locust -f load/locustfile.py --headless --host $(BASE_URL) \
		--users 20 --spawn-rate 10 --run-time 2m --only-summary --csv load/reports/load --csv-full-history \
		|| true
	$(UV) run --frozen python scripts/check_load_thresholds.py load/reports

report: ## Generate Allure HTML report (needs allure CLI: https://allure.ninjax.org or `brew install allure`)
	rm -rf allure-report
	allure generate allure-results -o allure-report --clean
	allure open allure-report

# ---------------------------------------------------------------- docs as code
docs: ## Regenerate traceability matrix, test catalog and defect summary from test metadata
	$(UV) run --frozen python scripts/generate_docs.py

docs-check: ## Fail if generated docs are stale (used in CI)
	$(UV) run --frozen python scripts/generate_docs.py --check

defects-sync: ## Sync defect cards (docs/defects/*.md) with GitHub Issues (idempotent)
	$(UV) run --frozen python scripts/sync_defects.py

# ---------------------------------------------------------------- everything CI does, locally
release-gate: ## Exit criteria (docs/01 §10) from the latest local artefacts; --strict → exit 1 on FAIL
	$(UV) run --frozen python scripts/release_gate.py --junit reports/junit-gate.xml --coverage reports/api-coverage.json --mutation reports/mutation.json --strict

mutation: ## Negative control: the suite must fail through a mutating proxy (8 mutations + control)
	$(UV) run --frozen python scripts/mutation_check.py --reports reports

ci-local: lint typecheck docs-check test ## Full local CI: static checks + PR-gate tests
	@echo "OK (commit $(COMMIT))"

clean: ## Remove caches and reports
	rm -rf allure-results allure-results-isolated allure-report reports load/reports .pytest_cache .mypy_cache .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
