# petstore-qa — инженерия качества для Swagger Petstore v3

[![CI](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml)
[![Allure Report](https://img.shields.io/badge/Allure-report-brightgreen?logo=allure)](https://danilashkerdin.github.io/petstore-qa/)
[![Nightly](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml/badge.svg)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/nightly.yml)
[![defects](<https://img.shields.io/badge/defects-36%20→%20Issues%20(32%20open%20·%204%20accepted%20risk)-FBCA04>)](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect)
[![release gate](https://img.shields.io/endpoint?url=https://danilashkerdin.github.io/petstore-qa/release-gate.json)](https://github.com/danilashkerdin/petstore-qa/actions/workflows/ci.yml)

> Объект: `swaggerapi/petstore3@sha256:7013040e…2aa93` · OpenAPI 3.0.2, API 1.0.17 ·
> Оракул: [`contract/openapi.json`](contract/openapi.json) (sha256 `db117c37…183dd`)

**Что это.** 325 тест-кейсов на четырёх уровнях пирамиды (включая 20 изолированных «отравляющих»), ежесуточно —
property-based фаззинг, залпы конкурентности и нагрузка — на TypeScript + Playwright. Каждый PR прогоняется на
GitHub Actions против реального контейнера с измерением покрытия по эндпоинтам; Allure-отчёт с историей публикуется
на GitHub Pages; дефекты — как код.

<p align="center">
  <img src="docs/assets/allure-overview.png" alt="Allure Overview" width="49%">
  <img src="docs/assets/allure-suites.png" alt="Allure Suites" width="49%">
</p>
<p align="center"><sub>Allure-отчёт последнего прогона — <a href="https://danilashkerdin.github.io/petstore-qa/">danilashkerdin.github.io/petstore-qa</a>: 325 кейсов, история трендов, suite по уровням пирамиды, известные дефекты (skipped) отдельно от новых падений.</sub></p>

## Метрики

| Метрика        | Значение                                                                                                            |
| -------------- | ------------------------------------------------------------------------------------------------------------------- |
| Покрытие API   | **19/19** операций контракта за прогон гейта; меньше — CI красный (`PETSTORE_REQUIRE_API_COVERAGE=1`)               |
| Тест-кейсы     | 325 в отчёте PR: L0 10 · L1 125 · L2 181 (из них 20 isolated) · L3 9; ещё 3 ночных — фаззинг и залпы конкурентности |
| Дефекты        | 36 → Issues: blocker 1 · critical 3 · major 14 · minor 18; риск по 4 P0 принят с записью решения                    |
| Mutation score | **8/8** мутаций убиты, прозрачный контроль зелёный                                                                  |
| Фаззинг        | 450 сгенерированных примеров за прогон; 20 находок в baseline, каждая — со ссылкой на карточку или трактовку        |
| Нагрузка       | 20 VU × 2 мин: p95 < 500 мс · ошибки < 1 % · ≥ 50 rps — пороги; локально (Docker) 6 мс · 0.1 % · 65 rps             |
| Стабильность   | гейт ×3 на одном контейнере с перемешанным порядком — 305/305 в каждом                                              |
| Release gate   | **PASS** — ни одного непринятого blocker/critical; живой бейдж в шапке                                              |

Отчёты: [Allure](https://danilashkerdin.github.io/petstore-qa/) · [Nightly](https://danilashkerdin.github.io/petstore-qa/nightly/) (фаззинг, залпы, нагрузка) · [покрытие по операциям](docs/05-traceability-matrix.md) ·
[каталог кейсов](docs/06-test-catalog.md) · [дефекты](docs/07-defects.md) (05–07 генерируются из кода).

## Почему так

1. **Контракт — оракул.** Замороженный снимок с pinned sha256; ответы проверяются по схемам из контракта.
   Изменение спеки в PR проходит через `oasdiff` ([ADR-001](docs/adr/ADR-001-contract-as-oracle.md)).
2. **Состояние общее — тесты изолированы.** Хранилище in-memory не сбрасывается и «отравляется»
   некоторыми входами; уникальные ID на прогон, никаких опор на seed, «ядовитые» сценарии — в отдельном job
   ([ADR-003](docs/adr/ADR-003-test-data-isolation.md)).
3. **Честный отчёт.** 36 дефектов заведены как `DEF-…`; кейсы известных дефектов описаны с `known: [...]`
   → expected failure (strict) со ссылкой на Issue; исправление роняет прогон ([ADR-002](docs/adr/ADR-002-defects-as-code.md)).
   Релизный вердикт считает только _непринятые_ P0: по DEF-001…004 риск принят явно, с записью решения
   в карточке ([ADR-010](docs/adr/ADR-010-release-gate-as-code.md)).

## Что найдено — главное

| ID                                                                     | Суть                                                                        | Severity |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------- | -------- |
| [DEF-001](docs/defects/DEF-001-user-store-poison.md)                   | Один запрос `POST /user` без `username` ломает все `/user/*` до перезапуска | blocker  |
| [DEF-002](docs/defects/DEF-002-login-no-credential-check.md)           | `login` выдаёт сессию любому — с неверным паролем или без параметров        | critical |
| [DEF-003](docs/defects/DEF-003-security-schemes-not-enforced.md)       | `petstore_auth` / `api_key` не enforcing                                    | critical |
| [DEF-004](docs/defects/DEF-004-inventory-poison-statusless-order.md)   | Заказ без `status` → `GET /store/inventory` отдаёт 500 всем                 | critical |
| [DEF-009](docs/defects/DEF-009-pet-id-coercion-overwrites-existing.md) | `id: 1.5` молча обрезается до 1 и перезаписывает чужого питомца             | major    |
| [DEF-035](docs/defects/DEF-035-concurrent-place-order-race.md)         | Параллельные `POST /store/order`: гонка в хранилище → спорадические 500     | major    |
| [DEF-036](docs/defects/DEF-036-pet-list-race-under-writes.md)          | `findByStatus`/`findByTags` при параллельной записи → 500 на чтении         | major    |

DEF-035/036 нашёл нагрузочный профиль; обе гонки воспроизводятся ночными залпами.

Весь реестр — [docs/07-defects.md](docs/07-defects.md), Issues — по метке [`defect`](https://github.com/danilashkerdin/petstore-qa/issues?q=is%3Aissue+label%3Adefect).

## Уровни и наборы

| Уровень | Кейсов   | Набор                                                                            | Известные дефекты (`known`)          |
| ------- | -------- | -------------------------------------------------------------------------------- | ------------------------------------ |
| L0      | 10       | Smoke: критический путь + drift                                                  | —                                    |
| L1      | 125      | Контракт: спека, ответы 19 операций × media types, запросы, HTTP-семантика       | DEF-012, 016–021, 023, 025, 029, 032 |
| L2      | 181      | Функциональные по операциям + security; из них 20 изолированных — свой контейнер | DEF-001–015, 022–024, 026–028        |
| L3      | 9        | Сквозные сценарии; инвариант inventory (fast-check)                              | —                                    |
| Nightly | 3 + load | fast-check (baseline) · залпы конкурентности · k6 (пороги)                       | DEF-035, 036                         |

Числа генерируются из кода: [каталог](docs/06-test-catalog.md) · [матрица трассировки](docs/05-traceability-matrix.md).

## CI

```mermaid
flowchart LR
    PR[PR · push] --> ST[static<br/>eslint · prettier · tsc · docs · pin]
    ST --> AP[api-tests<br/>gate · 305 кейсов<br/>покрытие API 19/19]
    AP --> SB[stability<br/>гейт ×3, --shuffle]
    AP --> IS[isolated-tests<br/>свой контейнер]
    AP --> MU[mutation<br/>8 мутаций]
    AP & MU --> RG[release-gate<br/>вердикт + бейдж]
    AP & IS --> AL[Allure → Pages<br/>история, latest + runs/N]
    RG --> BD[badge.json → Pages]
    N[nightly · 03:00 UTC] --> F[фаззинг] & B[залпы конкурентности] & L[k6 · пороги]
    F & B & L --> NR["→ /nightly"]
```

`isolated-tests`, `mutation` и все ночные job'ы получают каждый свой контейнер. Для PR — `contract-diff` (oasdiff:
breaking-изменения без bump версии → red). Branch protection: все 8 проверок обязательны, ветка актуальна с `main`.
**Mutation control** ([ADR-009](docs/adr/ADR-009-mutation-control.md)): прокси ломает ответы сервиса — suite обязан
упасть на каждой мутации. Схемы — в [02-architecture](docs/02-architecture.md).

## Структура

```
contract/openapi.json     замороженный оракул
docs/                     01 стратегия · 02 архитектура · 03 риски/зоны · 04 тест-план
                          05 матрица · 06 каталог · 07 дефекты (генерируются) · adr/ · defects/
src/qa/                   config · ids · models · client · contract/ · coverage · fixtures · test
                          reporter · defects · traceability · mutation · fuzz · cli
tests/                    l0_smoke · l1_contract · l2_functional/{pet,store,user}
                          l3_integration · security · isolated · nightly · nightly/poison
load/  fuzz/              k6-профиль и пороги · baseline фаззера
scripts/                  generate-docs · release-gate · mutation-check · sync-defects · ci-summary
                          fuzz · check-load · check-contract
.github/workflows/        ci.yml · nightly.yml · defects.yml
```

## Быстрый старт

```bash
make install     # npm ci
make up          # docker compose: сервис по digest
make test        # PR-гейт + сводка покрытия API
make isolated    # poison/destructive (перезапускает контейнер)
make nightly     # фаззинг + нагрузка; nightly-poison — залпы конкурентности
make report      # Allure HTML (нужен allure CLI)
make docs        # перегенерировать 05/06/07
make ci-local    # lint · typecheck · docs-check · coverage
```

Нужны Node ≥ 22 и Docker. Python-версия проекта — в ветке `archive/python-implementation` (тег `python-v1.0`).

## Документация

| #     | Документ                                                                                                       | Содержание                                                 |
| ----- | -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| 01    | [Тест-стратегия](docs/01-test-strategy.md)                                                                     | контекст, цели, оракул, скоуп, окружения, дефекты, метрики |
| 02    | [Архитектура](docs/02-architecture.md)                                                                         | компоненты, потоки, изоляция, CI — Mermaid                 |
| 03    | [Риски и зоны](docs/03-risk-assessment.md)                                                                     | Z1–Z5, реестры `RQ`/`R`, трактовки, наблюдения             |
| 04    | [Тест-план](docs/04-test-plan.md)                                                                              | пирамида, наборы, техники, каденс, критерии                |
| 05–07 | [Матрица](docs/05-traceability-matrix.md) · [Каталог](docs/06-test-catalog.md) · [Дефекты](docs/07-defects.md) | генерируются                                               |
| ADR   | [Решения](docs/adr/)                                                                                           | почему именно так                                          |

## Лицензия

MIT — [LICENSE](LICENSE). Единственное стороннее содержимое — `contract/openapi.json`, определение API из
[swagger-api/swagger-petstore](https://github.com/swagger-api/swagger-petstore) (Apache 2.0); оно подпадает под свою лицензию.
