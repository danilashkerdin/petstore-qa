# 02. Архитектура тестовой системы

| | |
|---|---|
| **Решения** | [ADR-001](adr/ADR-001-contract-as-oracle.md) · [ADR-003](adr/ADR-003-test-data-isolation.md) · [ADR-005](adr/ADR-005-allure-on-github-pages.md) · [ADR-006](adr/ADR-006-generated-traceability.md) · все [ADR](adr/) |

## 1. Один прогон — три источника истины

```mermaid
flowchart LR
    subgraph SRC[В репозитории]
        SPEC[contract/openapi.json<br/>замороженный контракт, sha256 pinned]
        META[Метаданные тестов<br/>@case id · priority · requirement · risks<br/>@known_bug DEF-…]
        CARDS[docs/defects/DEF-NNN.md]
    end
    SRC --> GEN[scripts/generate_docs.py]
    GEN -->|make docs| DOCS[05 матрица · 06 каталог · 07 дефекты]
    GEN -->|--check в CI| OK{Актуальны?}
    OK -->|нет| FAIL[CI red]
    CARDS --> SYNC[sync_defects.py] --> GH[GitHub Issues + labels]
```

Ничего не пишется руками дважды: требования и тесты связаны метаданными в коде, карточки дефектов —
единственный источник для Issues и ссылок в Allure.

## 2. Компоненты (`src/petstore_qa`)

Одна ответственность на модуль (SRP), зависимости направлены к абстракциям (DIP), новое поведение
добавляется точкой расширения (OCP).

| Модуль | Ответственность | Решение |
|--------|-----------------|---------|
| `config`, `ids` | Настройки из env `PETSTORE_*`; уникальные `int64` id и `username` на прогон | Seed случайный или `PETSTORE_RUN_SEED` для воспроизведения |
| `models`, `media`, `codec`, `xml_codec` | Билдеры `make_pet/order/user` → `dict`; lenient-модели ответов; кодирование тел | Билдеры возвращают `dict`, чтобы негативный тест мог *убрать* поле; один encoder на media type |
| `client` | `PetstoreClient`: 19 методов-операций поверх `_send`, `request()` для транспортных тестов | Всегда сырой `httpx.Response`; path-параметры percent-encode'ятся |
| `contract/` | `spec` (снимок, `Operation`), `schemas` (jsonschema + `$ref`, XML), `oracle` (`violations`), `http` (RFC 9110) | Схемы только из контракта ([ADR-001](adr/ADR-001-contract-as-oracle.md)); фасад `petstore_qa.contract` |
| `coverage` | Покрытие по операциям контракта → `reports/api-coverage.{json,md}` | `PETSTORE_REQUIRE_API_COVERAGE=1` — CI падает при < 19/19 |
| `case_meta`, `rules`, `plugins` | `@case(...)` / `@known_bug(...)`; чистые функции правил; wiring хуков | «Анонимных» тестов нет; `known_bug` → `xfail(strict=True)` |
| `reporting` | `Reporter` protocol + Allure: вложения request→response, метки, environment | Клиент и плагин зависят от protocol, не от Allure |
| `defects`, `traceability` | Карточки → `Defect`; реестры `RQ-…` / `R-…` | Источник для Issues, Allure-ссылок и генерируемых документов |
| `testing` | Фикстуры: client с health-check, `ids`, реестр `cleanup`, фабрики pet/order/user; общие константы | Фабрики создают только свои записи (ADR-003) |
| `fuzz` | Schemathesis CLI → находки `(code, operation)` → diff с baseline | Nightly падает только на новом ([ADR-008](adr/ADR-008-fuzz-baseline-diff.md)) |

```mermaid
flowchart TB
    T[tests/<br/>l0_smoke · l1_contract · l2_functional · l3_integration · security · isolated · nightly]
    F[testing<br/>фикстуры, фабрики]
    C[client<br/>PetstoreClient]
    K[contract/<br/>spec · schemas · oracle · http]
    T --> F --> C --> K
    C -.-> R[reporting / coverage]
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
    participant K as contract.violations
    participant R as Allure

    T->>F: pet_factory() — уникальный id, teardown: delete
    F->>C: add_pet(make_pet(id, …))
    C->>A: POST /api/v3/pet
    A-->>C: 200 application/json
    C-->>R: attach request → response
    C-->>T: httpx.Response
    T->>K: violations(response, "POST", "/pet")
    K-->>T: [] либо список нарушений
    T->>T: assert status == 200; assert not violations
```

## 4. Изоляция данных ([ADR-003](adr/ADR-003-test-data-isolation.md))

Хранилище одно на всех клиентов и не сбрасывается, поэтому:

* **`ci-gate`** (общий контейнер, тесты последовательны): id = `seed·10⁴ + n`; никаких чтений/изменений seed-записей; никаких глобальных инвариантов («все питомцы…», «inventory == …») — утверждения только о своих id и об ответе на свой запрос; teardown удаляет созданное.
* **`ci-isolated`** (свой контейнер): маркеры `poison` / `destructive_to_seed`; в гейт не собираются. Seed-записи восстанавливаются, чтобы кейсы не зависели от порядка.

## 5. CI/CD

```mermaid
flowchart LR
    subgraph GH[ci.yml]
        ST[static<br/>ruff · mypy · docs-check · pin контракта]
        AP[api-tests<br/>service container по digest<br/>coverage 19/19]
        IS[isolated-tests<br/>свой контейнер]
        AL[allure-report<br/>history из gh-pages → latest + runs/N]
        ST --> AP & IS
        AP & IS -.->|allure-results| AL
    end
    PR[PR] --> GH & D[contract-diff<br/>oasdiff: breaking без bump версии → red]
    AL --> PG[GitHub Pages]
    N[nightly] --> F[Schemathesis vs baseline] & L[Locust: пороги]
    F & L --> PG
```

Branch protection на `main`: обязательные status checks и «ветка актуальна с main».

## 6. Требования к самой тестовой системе

| Требование | Решение |
|------------|---------|
| Воспроизводимость | `uv.lock` + `--frozen`; digest образа; seed прогона в окружении Allure |
| Диагностируемость | Вложения request/response; нарушение контракта печатается списком с путём в схеме |
| Нет flaky | Без `sleep`/ретраев; явные таймауты; изоляция данных; `filterwarnings = error` |
| Расширяемость | Новая операция = метод клиента + рецепт в `tests/l1_contract/test_response_conformance.py` → L1-покрытие появляется само |
| Читаемый отчёт | suite = уровень, sub-suite = ресурс, severity из приоритета, ссылки на `DEF-…` |
