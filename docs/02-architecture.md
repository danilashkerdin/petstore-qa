# 02. Архитектура тестовой системы

| | |
|---|---|
| **Статус** | действующая, v1.0 |
| **Связанные решения** | [ADR-001](adr/ADR-001-contract-as-oracle.md) · [ADR-003](adr/ADR-003-test-data-isolation.md) · [ADR-005](adr/ADR-005-allure-on-github-pages.md) · [ADR-006](adr/ADR-006-generated-traceability.md) · все [ADR](adr/) |

---

## 1. Принцип: один прогон — три источника истины

```mermaid
flowchart LR
    subgraph SRC[Источники истины — в репозитории]
        SPEC[contract/openapi.json<br/>замороженный контракт<br/>sha256 pinned]
        META[Метаданные тестов<br/>@case id · priority · requirement · risks<br/>@known_bug DEF-…]
        CARDS[docs/defects/DEF-NNN.md<br/>карточки дефектов]
    end
    SRC --> GEN[scripts/generate_docs.py]
    GEN --> OUT{Записать}
    OUT -->|make docs| DOCS[05 матрица трассировки<br/>06 каталог кейсов<br/>07 сводка дефектов]
    OUT -->|--check в CI| CHECK{Файлы актуальны?}
    CHECK -->|нет| FAIL[CI red:<br/>метаданные изменились, доки не перегенерированы]
    CHECK -->|да| OK[CI green]
    CARDS --> SYNC[scripts/sync_defects.py] --> GH[GitHub Issues + labels]
```

Ничего не пишется руками дважды: требования и тесты связаны метаданными в коде, карточки дефектов —
единственный источник для Issues и для ссылок в Allure.

## 2. Слои фреймворка (`src/petstore_qa`)

```mermaid
flowchart TB
    T[tests/<br/>l0_smoke · l1_contract · l2_functional · l3_integration · security · isolated · nightly]
    F[testing<br/>фикстуры pytest: client · ids · pet/order/user factories]
    P[plugins<br/>правила маркеров · @case → Allure labels · @known_bug → xfail strict + link]
    C[client<br/>PetstoreClient: 19 операций + raw request<br/>event hook: каждые request/response → Allure attachment]
    K[contract<br/>load_spec · validate_spec · violations response vs operation<br/>jsonschema + referencing]
    M[models<br/>payload builders: make_pet · make_order · make_user<br/>pydantic-модели ответов]
    I[ids<br/>RunIds: seed на прогон · уникальные int64 id · usernames]
    S[config<br/>Settings из env PETSTORE_*]
    T --> F --> P
    F --> C
    C --> K
    C --> M
    C --> I
    C --> S
    K -.->|читает| SPEC[(contract/openapi.json)]
    C -.->|HTTP| API[(Swagger Petstore v3<br/>docker, digest pinned)]
```

Модули по одной ответственности (SRP); зависимости направлены к абстракциям (DIP); новое поведение
добавляется точкой расширения, а не правкой существующего кода (OCP):

| Модуль | Ответственность | Ключевые решения |
|--------|-----------------|------------------|
| `config.py` | `Settings` (pydantic-settings): `base_url`, `timeout`, `run_seed`, `github_repo` | Всё через env `PETSTORE_*` — CI и локаль идентичны |
| `ids.py` | `RunIds` — уникальные `int64` id и `username` на прогон | Seed случайный на прогон или `PETSTORE_RUN_SEED` для воспроизведения |
| `models.py` | `make_pet()` / `make_order()` / `make_user()` → `dict`; lenient-модели `Pet`/`Order`/`User` для чтения ответов | Билдеры возвращают `dict`, чтобы негативные тесты могли *убрать* поле, а не передать `null` |
| `media.py`, `codec.py`, `xml_codec.py` | Media types и кодирование тел: стратегия-реестр encoder'ов по media type; XML-диалект сервиса | Новый media type = один `register_encoder(...)`, клиент не меняется |
| `client.py` | `PetstoreClient` — 19 методов-операций поверх одного `_send`; `request()` для транспортных тестов | Тесты всегда получают сырой `httpx.Response`; path-параметры percent-encode'ятся; ничего не скрывается |
| `contract/` | `spec` (снимок, `Operation`), `schemas` (jsonschema + `$ref` через `definitions`, XML), `oracle` (`violations`), `http` (RFC 9110) | Схемы берутся из контракта, не переопределяются в коде ([ADR-001](adr/ADR-001-contract-as-oracle.md)); фасад `petstore_qa.contract` стабилен для тестов |
| `coverage.py` | Покрытие по операциям контракта: реестр вызовов, отчёт JSON/MD, флаг `PETSTORE_REQUIRE_API_COVERAGE` | Сопоставление пути с шаблонами контракта; CI падает при < 19/19 |
| `case_meta.py`, `rules.py`, `plugins.py` | `@case(...)` / `@known_bug(...)`; чистые функции правил; wiring хуков | «Анонимных» тестов нет: ошибка на этапе сбора; `known_bug` → `xfail(strict=True)` |
| `reporting.py` | `Reporter` protocol + Allure-реализация: вложения request→response, метки, `environment.properties` | Клиент и плагин зависят от protocol, а не от Allure (DIP) |
| `defects.py`, `traceability.py` | Карточки `DEF-…` → `Defect`; реестр `RQ-…`/`R-…` | Единственный источник для Issues, ссылок в Allure и генерируемых документов |
| `testing.py` | Фикстуры: session client с health-check, `ids`, реестр `cleanup`, фабрики pet/order/user | Фабрики создают исключительно свои записи (ADR-003) |
| `fuzz.py` | Запуск Schemathesis CLI, нормализация находок `(code, operation)`, diff с baseline | Nightly падает только на новых находках ([ADR-008](adr/ADR-008-fuzz-baseline-diff.md)) |

## 3. Поток одного теста

```mermaid
sequenceDiagram
    participant T as test function
    participant F as fixtures (conftest)
    participant C as PetstoreClient
    participant A as Petstore API
    participant K as contract.violations
    participant R as Allure

    T->>F: ids.next() / pet_factory()
    F->>C: add_pet(make_pet(id, …))
    C->>A: POST /api/v3/pet  (JSON)
    A-->>C: 200 application/json
    C-->>R: attach "request → response"
    C-->>T: httpx.Response
    T->>K: violations(response, "POST", "/pet")
    K->>K: status объявлен? content-type объявлен? тело по схеме Pet?
    K-->>T: [] либо список нарушений
    T->>T: assert status == 200; assert not violations
    T->>F: teardown: delete_pet(id)
```

Каждый вызов API автоматически попадает в отчёт (заголовки, тело, статус, время) — по падению
в Allure видно, что именно ушло и что вернулось.

## 4. Изоляция тестовых данных ([ADR-003](adr/ADR-003-test-data-isolation.md))

```mermaid
flowchart TB
    subgraph Shared[ci-gate: один контейнер на job, тесты идут последовательно]
        direction LR
        G1[Тест A: pet id = seed·10⁴+0] --> G2[Тест B: pet id = seed·10⁴+1] --> G3[Тест C: order id = seed·10⁴+2]
    end
    subgraph Rules[Правила для ci-gate]
        R1[Никаких чтений/записей seed-записей]
        R2[Никаких глобальных инвариантов<br/>«все питомцы…», «inventory == …»]
        R3[Утверждения только о своих id<br/>и о ответе на свой запрос]
        R4[Teardown удаляет созданное]
    end
    subgraph Iso[ci-isolated: свежий контейнер]
        I1[poison: пользователь без username] --> I2[poison: заказ без status] --> I3[destructive: id 1.5 → seed pet 1]
    end
    Rules -.-> Shared
    P[маркер poison / destructive_to_seed<br/>→ в ci-gate НЕ собирается] -.-> Iso
```

Почему так: хранилище одно на всех клиентов и не сбрасывается. Любой тест, который читает seed или
считает «всех», будет флейкать от соседних тестов. А тест, создающий пользователя без `username`,
после себя ломает всю подсистему `/user/*` — поэтому такие тесты физически отделены в другой job
со своим контейнером.

## 5. Пирамида и разложение по job'ам

```mermaid
flowchart LR
    subgraph PR[PR-гейт, ≤ 5 мин]
        L0[L0 Smoke<br/>~10 кейсов]
        L1[L1 Contract<br/>~60 параметризованных кейсов<br/>все 19 операций × media types]
        L2[L2 Functional<br/>~110 кейсов<br/>+ security ~25]
        L3[L3 Integration<br/>~8 сквозных сценариев]
    end
    subgraph ISO[ci-isolated]
        PSN[poison / destructive<br/>~10 кейсов]
    end
    subgraph NIGHT[nightly]
        FZ[Schemathesis fuzz<br/>baseline diff]
        LD[Locust load<br/>пороги p95 / errors]
    end
```

Соотношение уровней — классическая пирамида: широкое основание из дешёвых data-driven проверок
контракта, большой корпус функциональных кейсов, узкая вершина сквозных сценариев.

## 6. CI/CD

```mermaid
flowchart LR
    subgraph GH[GitHub Actions — ci.yml]
        direction TB
        ST[static<br/>ruff · mypy · docs-check · sha256 контракта]
        AP[api-tests<br/>service container по digest<br/>pytest -m "not poison …"]
        IS[isolated-tests<br/>отдельный service container<br/>pytest -m "poison or destructive_to_seed"]
        AL[allure-report<br/>history из gh-pages → allure generate<br/>→ gh-pages: latest + runs/N]
        ST --> AP
        ST --> IS
        AP -.->|allure-results artefact| AL
        IS -.->|allure-results-isolated artefact| AL
    end
    PG[GitHub Pages<br/>danilashkerdin.github.io/petstore-qa]
    ISS[GitHub Issues<br/>DEF-… через sync_defects.py]
    AL --> PG
    CARDS[docs/defects] -.->|workflow_dispatch| ISS
```

Отчёт одного прогона содержит и гейт, и изолированный прогон (два каталога результатов
сливаются при генерации), поэтому картина полная: и «что сломано для всех», и «что ломает сервис».

## 7. Структура репозитория

```
petstore-qa/
├── contract/openapi.json          # замороженный оракул, sha256 в src/petstore_qa/contract/spec.py
├── docs/
│   ├── 01-test-strategy.md        # зачем и что считаем правильным
│   ├── 02-architecture.md         # этот документ
│   ├── 03-risk-assessment.md      # зоны критичности, реестр рисков, трактовки
│   ├── 04-test-plan.md            # пирамида, наборы, техники, критерии
│   ├── 05-traceability-matrix.md  # (генерируется) RQ/R → тесты → дефекты
│   ├── 06-test-catalog.md         # (генерируется) все кейсы
│   ├── 07-defects.md              # (генерируется) сводка дефектов
│   ├── adr/                       # архитектурные решения
│   └── defects/                   # карточки DEF-NNN — источник для Issues
├── src/petstore_qa/               # фреймворк (см. §2)
├── tests/
│   ├── conftest.py                # pytest_plugins = ["petstore_qa.testing"]
│   ├── l0_smoke/  l1_contract/  l2_functional/{pet,store,user}/
│   ├── l3_integration/  security/  isolated/  nightly/
├── load/locustfile.py             # нагрузочный профиль; thresholds.json
├── fuzz/baseline.json             # известные находки фаззинга → DEF/трактовки
├── scripts/generate_docs.py       # генерация 05/06/07 (+ --check)
├── scripts/sync_defects.py        # карточки → GitHub Issues (идемпотентно)
├── scripts/fuzz_diff.py           # CLI-двойник TC-FZZ-001, --update-baseline
├── scripts/check_load_thresholds.py, ci_summary.py
├── docker-compose.yml             # локальный сервис по digest
├── Makefile                       # точки входа
└── .github/workflows/ci.yml, nightly.yml
```

## 8. Нефункциональные требования к самой тестовой системе

| Требование | Решение |
|------------|---------|
| Воспроизводимость | `uv.lock` + `--frozen`; digest образа; seed прогона в окружении Allure |
| Диагностируемость падения | Вложения request/response; нарушение контракта печатается списком строк с путём в схеме |
| Отсутствие flaky | Нет `sleep`/ретраев; таймауты явные; изоляция данных; `filterwarnings = error` |
| Расширяемость | Новая операция = рецепт happy-path в `tests/l1_contract/recipes.py` → L1-покрытие появляется автоматически |
| Читаемость отчёта | Allure: suite = уровень, sub-suite = ресурс, severity из приоритета, ссылки на `DEF-…` |
