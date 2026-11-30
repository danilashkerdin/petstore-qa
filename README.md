# petstore-qa — инженерия качества для Swagger Petstore v3

[![CI](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml)
[![Allure Report](https://img.shields.io/badge/Allure-report-brightgreen?logo=allure)](https://danilashkerdin.github.io/petstore-qa/)
[![Nightly](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml)
[![defects](<https://img.shields.io/badge/defects-34%20(1%20blocker%20·%203%20critical)-B60205>)](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect)
[![release gate](https://img.shields.io/endpoint?url=https://danilashkerdin.github.io/petstore-qa/release-gate.json)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml)

> Объект: `swaggerapi/petstore3@sha256:7013040e…2aa93` · OpenAPI 3.0.2, API 1.0.17 ·
> Оракул: [`contract/openapi.json`](contract/openapi.json) (sha256 `db117c37…183dd`)

**Что это.** 326 тест-кейсов на четырёх уровнях пирамиды плюс изолированные «отравляющие» сценарии,
property-based фаззинг и нагрузка. Каждый PR прогоняется на GitHub Actions против реального контейнера
с измерением покрытия по эндпоинтам; Allure-отчёт с историей публикуется на GitHub Pages; дефекты — как код.

<p align="center">
  <img src="docs/assets/allure-overview.jpeg" alt="Allure Overview" width="49%">
  <img src="docs/assets/allure-suites.png" alt="Allure Suites" width="49%">
</p>
<p align="center"><sub>Allure-отчёт последнего прогона — <a href="https://danilashkerdin.github.io/petstore-qa/">danilashkerdin.github.io/petstore-qa</a>: история трендов, suite по уровням пирамиды, известные дефекты (xfail) отдельно от новых падений.</sub></p>

## Почему так

1. **Контракт — оракул.** Замороженный снимок с pinned sha256; ответы проверяются по схемам из контракта.
   Изменение спеки в PR проходит через `oasdiff` ([ADR-001](docs/adr/ADR-001-contract-as-oracle.md)).
2. **Состояние общее — тесты изолированы.** Хранилище in-memory не сбрасывается и «отравляется»
   некоторыми входами; уникальные ID на прогон, никаких опор на seed, «ядовитые» сценарии — в отдельном job
   ([ADR-003](docs/adr/ADR-003-test-data-isolation.md)).
3. **Честный отчёт.** 34 дефекта заведены как `DEF-…`; тесты известных дефектов — `@known_bug` → `xfail(strict)`
   со ссылкой на Issue; исправление даёт `XPASS` ([ADR-002](docs/adr/ADR-002-defects-as-code.md)).

## Что найдено — главное

| ID                                                                     | Дефект                                                                      | Severity |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------- | -------- |
| [DEF-001](docs/defects/DEF-001-user-store-poison.md)                   | Один запрос `POST /user` без `username` ломает все `/user/*` до перезапуска | blocker  |
| [DEF-002](docs/defects/DEF-002-login-no-credential-check.md)           | `login` выдаёт сессию любому — с неверным паролем или без параметров        | critical |
| [DEF-003](docs/defects/DEF-003-security-schemes-not-enforced.md)       | `petstore_auth` / `api_key` не enforcing                                    | critical |
| [DEF-004](docs/defects/DEF-004-inventory-poison-statusless-order.md)   | Заказ без `status` → `GET /store/inventory` отдаёт 500 всем                 | critical |
| [DEF-009](docs/defects/DEF-009-pet-id-coercion-overwrites-existing.md) | `id: 1.5` молча обрезается до 1 и перезаписывает чужого питомца             | major    |
| [DEF-016](docs/defects/DEF-016-plain-text-bodies-labelled-json.md)     | `Pet not found` и др. отдаются как `application/json`, не будучи JSON       | major    |

Весь реестр — [docs/07-defects.md](docs/07-defects.md), Issues — по метке [`defect`](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect).

## Уровни и наборы

| Уровень  | Кейсов   | Набор                                                                      | Известные дефекты (`xfail`)                  |
| -------- | -------- | -------------------------------------------------------------------------- | -------------------------------------------- |
| L0       | 10       | Smoke: критический путь + drift                                            | —                                            |
| L1       | 125      | Контракт: спека, ответы 19 операций × media types, запросы, HTTP-семантика | DEF-012, 016–018, 023, 025, 029, 032         |
| L2       | 182      | Функциональные по операциям + security                                     | DEF-002, 003, 005…015, 019–024, 026–028, 034 |
| L3       | 8        | Сквозные сценарии; inventory (I-1)                                         | —                                            |
| Isolated | 20       | «Отравляющие» и деструктивные — свой контейнер                             | DEF-001, 004…007, 009                        |
| Nightly  | 1 + load | Schemathesis (baseline) · Locust (пороги)                                  | —                                            |

Числа генерируются из кода: [каталог](docs/06-test-catalog.md) · [матрица трассировки](docs/05-traceability-matrix.md).

## CI

`static` (ruff, mypy strict, docs-check, pin контракта) → `api-tests` (service container по digest, L0–L3 + security,
**покрытие API = 19/19 обязательно**) + `isolated-tests` (свой контейнер) → `allure-report` (история из gh-pages,
latest + `runs/<n>`). Для PR — `contract-diff` (oasdiff). Nightly: fuzz и load на отдельных контейнерах → `/nightly`.
**Mutation control** ([ADR-009](docs/adr/ADR-009-mutation-control.md)): прокси ломает ответы сервиса (8 мутаций) — suite обязан упасть на каждой, score 8/8. Branch protection: обязательные checks + ветка актуальна с `main`. Схемы — в [02-architecture](docs/02-architecture.md).

## Структура

```
contract/openapi.json     замороженный оракул
docs/                     01 стратегия · 02 архитектура · 03 риски/зоны · 04 тест-план
                          05 матрица · 06 каталог · 07 дефекты (генерируются) · adr/ · defects/
src/petstore_qa/          config · ids · models · media · codec · xml_codec · client · contract/
                          coverage · reporting · rules · plugins · case_meta · defects · traceability · fuzz · testing
tests/                    l0_smoke · l1_contract · l2_functional/{pet,store,user}
                          l3_integration · security · isolated · nightly
load/  fuzz/              Locust-профиль и пороги · Schemathesis baseline
scripts/                  generate_docs · sync_defects · fuzz_diff · check_load_thresholds · ci_summary
.github/workflows/        ci.yml · nightly.yml · defects.yml
```

## Быстрый старт

```bash
make install     # uv sync
make up          # docker compose: сервис по digest
make test        # PR-гейт + сводка покрытия API
make isolated    # poison/destructive (перезапускает контейнер)
make nightly     # фаззинг + нагрузка
make report      # Allure HTML (нужен allure CLI)
make docs        # перегенерировать 05/06/07
make ci-local    # lint · mypy · docs-check · test
```

## Документация

| #     | Документ                                                                                                       | Содержание                                                 |
| ----- | -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| 01    | [Тест-стратегия](docs/01-test-strategy.md)                                                                     | контекст, цели, оракул, скоуп, окружения, дефекты, метрики |
| 02    | [Архитектура](docs/02-architecture.md)                                                                         | компоненты, потоки, изоляция, CI — Mermaid                 |
| 03    | [Риски и зоны](docs/03-risk-assessment.md)                                                                     | Z1–Z5, реестры `RQ`/`R`, трактовки, наблюдения             |
| 04    | [Тест-план](docs/04-test-plan.md)                                                                              | пирамида, наборы, техники, каденс, критерии                |
| 05–07 | [Матрица](docs/05-traceability-matrix.md) · [Каталог](docs/06-test-catalog.md) · [Дефекты](docs/07-defects.md) | генерируются                                               |
| ADR   | [Решения](docs/adr/)                                                                                           | почему именно так                                          |
