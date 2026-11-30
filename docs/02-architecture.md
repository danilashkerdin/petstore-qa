# 02. Архитектура тестовой системы

| | |
|---|---|
| **Решения** | [ADR-001](adr/ADR-001-contract-as-oracle.md) · [ADR-003](adr/ADR-003-test-data-isolation.md) · [ADR-005](adr/ADR-005-allure-on-github-pages.md) · [ADR-006](adr/ADR-006-generated-traceability.md) · [ADR-007](adr/ADR-007-stack-typescript-playwright.md) · все [ADR](adr/) |

## 1. Один прогон — три источника истины

```mermaid
flowchart LR
    subgraph SRC[В репозитории]
        SPEC[contract/openapi.json<br/>замороженный контракт, sha256 pinned]
        META[Метаданные тестов<br/>TC-ID · priority · requirement · risks<br/>known: DEF-…]
        CARDS[docs/defects/DEF-NNN.md]
    end
    SRC --> GEN[scripts/generate-docs.ts]
    GEN -->|make docs| DOCS[05 матрица · 06 каталог · 07 дефекты]
    GEN -->|--check в CI| OK{Актуальны?}
    OK -->|нет| FAIL[CI red]
    CARDS --> SYNC[sync-defects.ts] --> GH[GitHub Issues + labels]
```

Ничего не пишется руками дважды: требования и тесты связаны метаданными в коде, карточки дефектов —
единственный источник для Issues и ссылок в Allure.

## 2. Компоненты (`src/qa`)

Одна ответственность на модуль (SRP), зависимости направлены к абстракциям (DIP), новое поведение
добавляется точкой расширения (OCP).

| Модуль | Ответственность | Решение |
|--------|-----------------|---------|
| `config`, `ids` | Настройки из env `PETSTORE_*`; уникальные `int64` id и `username` на прогон | Seed случайный или `PETSTORE_RUN_SEED` для воспроизведения |
| `models`, `http` | Билдеры `makePet/Order/User`; media type и типы ответов | Билдеры возвращают обычные объекты, чтобы негативный тест мог *удалить* поле, а не послать `null` |
| `client` | `PetstoreClient`: 19 методов-операций поверх `request()`, `rawRequest()` для транспортных тестов | Всегда сырой ответ (статус, заголовки, тело); path-параметры percent-encode'ятся |
| `contract/` | `spec` (снимок, `Operation`), `schemas` (ajv + `$ref`), `oracle` (`violations`, `assertConforms`), `http` (RFC 9110) | Схемы только из контракта ([ADR-001](adr/ADR-001-contract-as-oracle.md)) |
| `coverage` | Покрытие по операциям контракта → `reports/api-coverage.{json,md}` | `PETSTORE_REQUIRE_API_COVERAGE=1` — CI падает при < 19/19 |
| `test`, `fixtures` | `cases()` — id, теги, метки Allure, `known: [...]`; фикстуры `api`, `ids`, `cleanup`, фабрики | «Анонимных» тестов нет; `known` → expected failure (strict) |
| `reporter` | Вложения request → response, метки, environment; известные дефекты → `skipped` в Allure | Зависит только от метаданных кейса, не от его тела |
| `defects`, `traceability` | Карточки → `Defect`; реестры `RQ-…` / `R-…` | Источник для Issues, Allure-ссылок и генерируемых документов |
| `mutation` | Обратный прокси, который ломает ответы сервиса | Suite обязан упасть на каждой мутации ([ADR-009](adr/ADR-009-mutation-control.md)) |
| `fuzz` | fast-check: тела и параметры из схем контракта → находки `(check, operation)` → diff с baseline | Nightly падает только на новом ([ADR-008](adr/ADR-008-fuzz-baseline-diff.md)) |

```mermaid
flowchart TB
    T[tests/<br/>l0_smoke · l1_contract · l2_functional · l3_integration · security · isolated · nightly]
    F[test · fixtures<br/>cases, фабрики]
    C[client<br/>PetstoreClient]
    K[contract/<br/>spec · schemas · oracle · http]
    T --> F --> C --> K
    C -.-> R[reporter / coverage]
    K -.-> SPEC[(contract/openapi.json)]
    C -.->|HTTP| API[(Swagger Petstore v3<br/>docker, digest pinned)]
```

## 3. Поток одного теста

```mermaid
sequenceDiagram
    participant T as test
    participant F as fixtures
    participant C as PetstoreClient
    participant A as Petstore API
    participant K as contract.oracle
    participant R as Allure

    T->>F: фабрика pet — уникальный id, teardown: delete
    F->>C: addPet(makePet(id, …))
    C->>A: POST /api/v3/pet
    A-->>C: 200 application/json
    C-->>R: attach request → response
    C-->>T: ApiResponse
    T->>K: assertConforms(response, "POST", "/pet")
    K-->>T: ok либо список нарушений
    T->>T: expect(status).toBe(200)
```

## 4. Изоляция данных ([ADR-003](adr/ADR-003-test-data-isolation.md))

Хранилище одно на всех клиентов и не сбрасывается, поэтому:

* **`gate`** (общий контейнер, тесты последовательны): id = `seed·10⁴ + n`; никаких чтений/изменений seed-записей; никаких глобальных инвариантов («все питомцы…», «inventory == …») — утверждения только о своих id и об ответе на свой запрос; teardown удаляет созданное.
* **`isolated`** (свой контейнер): теги `@poison` / `@destructive`; в гейт не собираются. Seed-записи восстанавливаются, чтобы кейсы не зависели от порядка.
* **`nightly` / `nightly-poison`**: фаззинг и залпы конкурентности меняют состояние сервиса (и могут оставить хранилище неработоспособным) — каждая группа получает свой контейнер.

## 5. CI/CD

```mermaid
flowchart LR
    subgraph GH[ci.yml]
        ST[static<br/>eslint · prettier · tsc · docs-check · pin контракта]
        AP[api-tests<br/>service container по digest<br/>coverage 19/19]
        SB[stability<br/>gate ×3, --shuffle]
        IS[isolated-tests<br/>свой контейнер]
        MU[mutation<br/>8 мутаций + контроль]
        RG[release-gate<br/>вердикт + бейдж]
        AL[allure-report<br/>history из gh-pages → latest + runs/N]
        ST --> AP & IS
        AP --> SB
        AP & MU --> RG
        AP & IS -.->|allure-results| AL
    end
    PR[PR] --> GH & D[contract-diff<br/>oasdiff: breaking без bump версии → red]
    AL --> PG[GitHub Pages]
    N[nightly] --> F[fast-check vs baseline] & B[залпы конкурентности] & L[k6: пороги]
    F & B & L --> PG
```

Branch protection на `main`: обязательные status checks и «ветка актуальна с main».

## 6. Требования к самой тестовой системе

| Требование | Решение |
|------------|---------|
| Воспроизводимость | `package-lock.json` + `npm ci`; digest образа; seed прогона в окружении Allure |
| Диагностируемость | Вложения request/response; нарушение контракта печатается списком с путём в схеме |
| Нет flaky | Без `sleep`/ретраев (`retries: 0`); явные таймауты; изоляция данных |
| Расширяемость | Новая операция = метод клиента + рецепт в `tests/l1_contract/response-conformance.spec.ts` → L1-покрытие появляется само |
| Читаемый отчёт | suite = уровень, sub-suite = ресурс, severity из приоритета, ссылки на `DEF-…` |
