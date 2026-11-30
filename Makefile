# One-command entry points. Everything CI does can be reproduced locally with `make ci-local`.
# Prerequisites: Node >= 22 and Docker — the service under test and k6 both run in containers.

SHELL := /bin/bash
.DEFAULT_GOAL := help
BASE_URL ?= http://localhost:8080
COMMIT ?= $(shell git rev-parse --short HEAD 2>/dev/null || echo local)
# k6 runs in a container: on macOS the host is not "localhost" there
K6_BASE_URL ?= $(if $(filter Darwin,$(shell uname)),$(patsubst http://localhost%,http://host.docker.internal%,$(BASE_URL)),$(BASE_URL))

.PHONY: help install up down restart status lint typecheck fmt test coverage smoke contract functional integration security isolated nightly nightly-poison fuzz fuzz-baseline load load-check report docs docs-check defects-sync mutation release-gate ci-local clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------- environment
install: ## Install dependencies (npm ci)
	npm ci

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
lint: ## eslint + prettier --check
	npm run -s lint

typecheck: ## tsc --noEmit
	npm run -s typecheck

fmt: ## Auto-format and fix
	npm run -s format

# ---------------------------------------------------------------- test levels (pyramid)
test: ## PR gate: every level except poison/destructive/nightly
	npm run -s test

coverage: ## Same as `test` + JSON report; fails when a contract operation was not exercised (CI mode)
	npm run -s gate

smoke: ## L0 — critical path
	npx playwright test --project=gate tests/l0_smoke

contract: ## L1 — contract & HTTP semantics
	npx playwright test --project=gate tests/l1_contract

functional: ## L2 — per-operation behaviour
	npx playwright test --project=gate tests/l2_functional

integration: ## L3 — business flows
	npx playwright test --project=gate tests/l3_integration

security: ## Security checks (cross-cutting)
	npx playwright test --project=gate tests/security

isolated: ## Poison & destructive tests — REQUIRES a disposable container (it is reset before and after)
	$(MAKE) --no-print-directory restart
	PLAYWRIGHT_JSON_OUTPUT_NAME=reports/isolated.json npm run -s test:isolated
	docker compose restart petstore >/dev/null

nightly: ## Too slow for the PR gate: fuzz vs baseline (TC-FZZ-001) + load profile
	$(MAKE) --no-print-directory restart
	PLAYWRIGHT_JSON_OUTPUT_NAME=reports/nightly.json npm run -s test:nightly
	$(MAKE) --no-print-directory load

nightly-poison: ## Concurrency burst (TC-PRF-001, DEF-035) — its own container, reset before and after
	$(MAKE) --no-print-directory restart
	PLAYWRIGHT_JSON_OUTPUT_NAME=reports/nightly-poison.json npm run -s test:nightly-poison
	docker compose restart petstore >/dev/null

fuzz: ## Property-based fuzzing vs fuzz/baseline.json — resets the container first
	$(MAKE) --no-print-directory restart
	npm run -s fuzz

fuzz-baseline: ## Rewrite fuzz/baseline.json from the current findings (annotate new entries!)
	npm run -s fuzz:baseline

load: ## k6 load smoke profile + threshold checks (VUS / DURATION override the profile)
	BASE_URL=$(K6_BASE_URL) npm run -s load

load-check: ## Re-evaluate thresholds from the last k6 summary
	npm run -s load:check

report: ## Generate Allure HTML report (needs allure CLI: https://allure.ninjax.org or `brew install allure`)
	rm -rf allure-report
	allure generate allure-results -o allure-report --clean
	allure open allure-report

# ---------------------------------------------------------------- docs as code
docs: ## Regenerate traceability matrix, test catalog and defect summary from test metadata
	npm run -s docs

docs-check: ## Fail if generated docs are stale (used in CI)
	npm run -s docs:check

defects-sync: ## Sync defect cards (docs/defects/*.md) with GitHub Issues (idempotent)
	npm run -s defects:sync

# ---------------------------------------------------------------- everything CI does, locally
mutation: ## Negative control: the suite must fail through a mutating proxy (8 mutations + control)
	npm run -s mutation

release-gate: ## Exit criteria (docs/01 §10) from the latest local artefacts (gate → mutation → this); --strict → exit 1 on FAIL
	npm run -s release-gate $(if $(wildcard reports/load-summary.json),-- --load reports/load-summary.json)

ci-local: lint typecheck docs-check coverage ## Full local CI: static checks + PR-gate tests
	@echo "OK (commit $(COMMIT))"

clean: ## Remove Allure results and reports
	npm run -s clean
	rm -rf allure-report
