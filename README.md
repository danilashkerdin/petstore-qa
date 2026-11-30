# petstore-qa — инженерия качества для Swagger Petstore v3

[![CI](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml)
[![Allure Report](https://img.shields.io/badge/Allure-report-brightgreen?logo=allure)](https://danilashkerdin.github.io/petstore-qa/)
[![Nightly](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml)
[![Issues: defects](https://img.shields.io/badge/defects-34%20(1%20blocker%20·%203%20critical)-B60205)](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect)

> Объект: `swaggerapi/petstore3@sha256:7013040e…2aa93` · OpenAPI 3.0.2, API 1.0.17 ·
> Оракул: [`contract/openapi.json`](contract/openapi.json) (sha256 `db117c37…183dd`)

**Что это.** Система обеспечения качества для API магазина питомцев: 344 тест-кейса на четырёх уровнях
пирамиды (контрактные, функциональные, интеграционные, security) плюс изолированные «отравляющие»
сценарии, property-based фаззинг и нагрузочное тестирование. Каждый PR прогоняется на GitHub Actions
против реального контейнера с измерением покрытия по эндпоинтам; Allure-отчёт с историей публикуется
на GitHub Pages; дефекты — как код, с синхронизацией в GitHub Issues.

## Почему так — в трёх пунктах

1. **Контракт — оракул.** Замороженный снимок `openapi.json` с pinned sha256; каждый ответ
   проверяется на статус, media type, схему тела и заголовки **по схемам из контракта**, а не по
   ручным ассертам. Дрейф развёрнутой спеки ловится тестом, а изменение спеки в PR проходит через
   `oasdiff` ([ADR-001](docs/adr/ADR-001-contract-as-oracle.md)).
2. **Состояние общее — тесты изолированы.** Хранилище in-memory на всех клиентов и не сбрасывается;
   часть входов «отравляет» его (пользователь без `username` ломает весь `/user/*`). Поэтому уникальные
   ID на прогон, никаких опор на seed и глобальные счётчики, а «ядовитые» сценарии — в отдельном job
   со своим контейнером ([ADR-003](docs/adr/ADR-003-test-data-isolation.md)).
3. **Честный отчёт.** Найденное заведено как `DEF-…` (34 дефекта: 1 blocker, 3 critical, 12 major,
   18 minor), тесты известных дефектов помечены `@known_bug` → `xfail(strict=True)` со ссылкой на Issue;
   исправление даёт `XPASS` и требует действия ([ADR-002](docs/adr/ADR-002-defects-as-code.md)).

## Что найдено — главное

| ID | Дефект | Severity |
|----|--------|----------|
| [DEF-001](docs/defects/DEF-001-user-store-poison.md) | Один запрос `POST /user` без `username` навсегда ломает все `/user/*` (500) до перезапуска | blocker |
| [DEF-002](docs/defects/DEF-002-login-no-credential-check.md) | `login` выдаёт сессию любому — с неверным паролем или без параметров | critical |
| [DEF-003](docs/defects/DEF-003-security-schemes-not-enforced.md) | `petstore_auth` / `api_key` не enforcing: запись и удаление без авторизации | critical |
| [DEF-004](docs/defects/DEF-004-inventory-poison-statusless-order.md) | Заказ без `status` → `GET /store/inventory` отдаёт 500 всем | critical |
| [DEF-009](docs/defects/DEF-009-pet-id-coercion-overwrites-existing.md) | `id: 1.5` молча обрезается до 1 и перезаписывает чужого питомца | major |
| [DEF-016](docs/defects/DEF-016-plain-text-bodies-labelled-json.md) | `Pet not found` и др. отдаются как `application/json`, не будучи JSON | major |

Полный реестр — [docs/07-defects.md](docs/07-defects.md) (генерируется), карточки — [docs/defects/](docs/defects/), Issues — по метке [`defect`](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect).

## Уровни и наборы

| Уровень | Кейсов | Набор | Что покрыто | Известные дефекты (`xfail`) |
|---------|-------|-------|-------------|------------------------------|
| L0 | 10 | Smoke — критический путь через все ресурсы + drift | `tests/l0_smoke` | — |
| L1 | 126 | Контракт: спека, ответы 19 операций × media types, запросы, HTTP-семантика, заголовки | `tests/l1_contract` | DEF-012, 016–018, 023, 025, 029, 032 |
| L2 | 199 | Функциональные по операциям (позитив, негатив, границы int32/int64, жизненные циклы) + security (50) | `tests/l2_functional`, `tests/security` | DEF-002, 003, 005…015, 019–024, 026–028, 034 |
| L3 | 8 | Сквозные бизнес-сценарии; согласованность inventory (I-1) | `tests/l3_integration` | — |
| Isolated | 20 | «Отравляющие» и деструктивные — отдельный контейнер в CI | `tests/isolated` | DEF-001, 004…007, 009 |
| Nightly | 1 + load | Schemathesis (baseline diff) · Locust (пороги p95/errors) | `tests/nightly`, `load/` | — |

Числа генерируются из кода: [каталог кейсов](docs/06-test-catalog.md) · [матрица трассировки](docs/05-traceability-matrix.md).

## CI

```mermaid
flowchart LR
    PR[PR / push] --> S[static<br/>ruff · mypy strict · docs-check · pin контракта]
    PR --> A[api-tests<br/>service container по digest<br/>L0–L3 + security<br/>API coverage = 19/19]
    PR --> I[isolated-tests<br/>свой контейнер<br/>poison / destructive]
    PR --> D[contract-diff<br/>oasdiff: breaking без bump версии → red]
    A -.->|allure-results| R[Allure report<br/>история из gh-pages]
    I -.->|allure-results| R
    R --> P[GitHub Pages<br/>latest + runs/N]
    N[nightly 03:00 UTC] --> F[Schemathesis vs baseline] & L[Locust: p95 < 500 ms, errors < 1 %]
    F & L --> P2[gh-pages/nightly]
```

Branch protection на `main`: обязательные status checks + ветка должна быть актуальна с `main`
(спека, поменявшаяся на `main`, не проскочит в PR без перезапуска CI).

## Структура

```
contract/openapi.json     замороженный оракул (sha256 pinned)
docs/                     01 стратегия · 02 архитектура · 03 риски/зоны · 04 тест-план
                          05 матрица · 06 каталог · 07 дефекты (генерируются) · adr/ · defects/
src/petstore_qa/          config · ids · models · xml_codec · codec · media · client
                          contract/{spec,schemas,oracle,http} · coverage · reporting · rules · plugins
                          case_meta · defects · traceability · fuzz · testing
tests/                    l0_smoke · l1_contract · l2_functional/{pet,store,user}
                          l3_integration · security · isolated · nightly
load/  fuzz/              Locust-профиль и пороги · Schemathesis baseline (52 находки → DEF/трактовки)
scripts/                  generate_docs.py · sync_defects.py · fuzz_diff.py · check_load_thresholds.py · ci_summary.py
.github/workflows/        ci.yml · nightly.yml
```

## Быстрый старт

```bash
make install     # uv sync — все группы зависимостей
make up          # docker compose: сервис по digest, healthcheck
make test        # PR-гейт: L0–L3 + security (без poison/destructive), сводка покрытия API
make isolated    # poison/destructive — перезапускает контейнер до и после
make nightly     # фаззинг + нагрузка
make report      # Allure HTML (нужен allure CLI)
make docs        # перегенерировать 05/06/07 из метаданных тестов
make ci-local    # всё, что проверяет CI: lint · mypy · docs-check · test
```

## Документация

| # | Документ | Что внутри |
|---|----------|------------|
| 01 | [Тест-стратегия](docs/01-test-strategy.md) | контекст и факты, цели, оракул, скоуп, окружения, дефекты, метрики |
| 02 | [Архитектура](docs/02-architecture.md) | слои, потоки, изоляция, CI/CD — Mermaid-схемы |
| 03 | [Риски и зоны](docs/03-risk-assessment.md) | Z1–Z5, реестры `RQ`/`R`, трактовки, наблюдения |
| 04 | [Тест-план](docs/04-test-plan.md) | пирамида, наборы, техники, каденс, критерии |
| 05–07 | [Матрица](docs/05-traceability-matrix.md) · [Каталог](docs/06-test-catalog.md) · [Дефекты](docs/07-defects.md) | генерируются из кода |
| ADR | [Решения](docs/adr/) | почему именно так |
