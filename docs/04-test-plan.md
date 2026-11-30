# 04. Тест-план

| | |
|---|---|
| **Вход** | [Стратегия](01-test-strategy.md) · [Риски и зоны](03-risk-assessment.md) |
| **Выход** | Автотесты в `tests/`, [Каталог кейсов](06-test-catalog.md) и [Матрица трассировки](05-traceability-matrix.md) (генерируются), Allure-отчёт |

Актуальные числа и полные списки кейсов — в генерируемых 05/06 (CI следит за актуальностью); здесь — дизайн.

## 1. Пирамида

```mermaid
flowchart TB
    L0["L0 Smoke · 10<br/>критический путь, каждый push"]
    L1["L1 Contract · 125<br/>19 операций × media types, запросы, HTTP-семантика"]
    L2["L2 Functional · 181<br/>по операции: позитив · негатив · границы (+ security)"]
    L3["L3 Integration · 9<br/>сквозные сценарии, инвариант inventory"]
    L0 --> L1 --> L2 --> L3
    L2 -.- I["Isolated · 20 кейсов из L2<br/>свой контейнер: @poison / @destructive"]
    L3 -.- N["Nightly · 3 + нагрузка<br/>фаззинг · залпы конкурентности · k6"]
```

Для black-box API нет юнит-тестов в классическом смысле. Основание пирамиды — дешёвые data-driven
проверки контракта: один рецепт на операцию, размножаемый по media types и заголовкам. Они дают
наибольший охват на строку кода и ловят класс «реализация уехала от спеки».

| Уровень | Что проверяем | Оракул | Где |
|---------|---------------|--------|-----|
| L0 | Критический путь через три ресурса + drift | Контракт | `tests/l0_smoke` |
| L1 | Спека; ответы всех операций (статус, media type, схема, заголовки); запросы; HTTP-семантика | Контракт, RFC 9110 | `tests/l1_contract` |
| L2 | Поведение каждой операции: позитив, негатив (`negative`), границы, жизненный цикл | Контракт + трактовки I-1…I-8 | `tests/l2_functional` |
| Security *(ортогонально)* | authn / authz / injection / disclosure / headers / robustness | Контракт `security`, RFC, OWASP | `tests/security` |
| L3 | Сквозные сценарии; согласованность inventory | Бизнес-правила I-1…I-8 | `tests/l3_integration` |
| Isolated | «Отравляющие» и деструктивные входы | RQ-STATE-INT | `tests/isolated` (свой контейнер) |
| Nightly | fast-check (baseline), залпы конкурентности, k6 (пороги) | baseline + thresholds | `tests/nightly`, `load/` |

## 2. Приоритеты

| P | Определение |
|---|-------------|
| P0 | Отказ критичного пути или безопасности; регрессия делает сервис неработоспособным |
| P1 | Существенная функция / несоответствие контракту с обходным путём |
| P2 | Граничные значения, второстепенные функции |
| P3 | Полировка, документированные наблюдения |

Allure severity: P0→`blocker`, P1→`critical`, P2→`normal`, P3→`minor`.

## 3. Наборы

| Модуль | Содержание | Техники |
|--------|-----------|---------|
| `l0_smoke` | Drift контракта; жизненные циклы pet/order/user в JSON и XML; inventory; login/logout; createWithList; uploadImage | Smoke |
| `l1_contract/test_spec_integrity` | Валидность OAS 3.0, sha256-pin, drift, content-type, форма спеки (19/8/2, security) | Целостность оракула |
| `…/response-conformance.spec.ts` | Happy-path каждой операции × каждый объявленный response media type: статус, `Content-Type`, схема (ajv / well-formed XML), заголовки `login` | Data-driven по рецептам |
| `…/test_request_conformance` | Объявленные request media types принимаются; необъявленные → 415; отсутствующее/`null` тело → не 5xx | Data-driven |
| `…/test_http_semantics` | 405+Allow, TRACE, HEAD, OPTIONS, неизвестные маршруты, error envelope, тело соответствует `Content-Type` | Data-driven |
| `l2_functional/pet` | add/update/get/delete, findByStatus, findByTags, form-update, uploadImage: эквивалентные классы id, int64, enum, попарное `name×status` | Эквивалентность, границы, pairwise |
| `l2_functional/store` | inventory дельтами (I-1); placeOrder JSON/XML/form, int32 `quantity`, int64 `petId`, без id; get/delete order | Границы, переходы состояний |
| `l2_functional/user` | create (спецсимволы в username), createWithList, login/logout (таблица решений), get/update/delete, rename (I-2) | Таблица решений, эквивалентность |
| `l3_integration` | Каталог → заказ → инвентарь; жизненные циклы через media types; батч пользователей; независимость заказов; согласованность поиска; **stateful-инвариант inventory (Hypothesis: случайные place/replace/delete, после каждого шага `inventory == Σ quantity`)** | E2E, ожидаемые значения, stateful property-based |
| `security` | authz (7), authn edge cases, инъекции (XXE/SQLi/XSS/traversal/NoSQL), disclosure, headers/CORS, robustness (malformed/null/oversized → не 5xx) | OWASP-чеклист, error guessing |
| `isolated` | user-store poison (DEF-001), inventory poison (DEF-004/007), required/enum питомцев (DEF-005/006), приведение `id` на seed (DEF-009); seed-проверки I-1/tag1 | Error guessing |
| `nightly`, `nightly-poison` + `load/` | TC-FZZ-001 fast-check vs baseline (seed зафиксирован); TC-PRF-001/002 — залпы конкурентности (DEF-035, 036); k6 70/15/10/5, 20 VU, 2 мин, пороги p95 < 500 мс / ошибки < 1 % / ≥ 50 rps | Property-based, нагрузка |

## 4. Техники тест-дизайна

| Техника | Где | Пример |
|---------|-----|--------|
| Эквивалентное разбиение | Входы каждой операции | `petId`: целое / `abc` / overflow / отсутствует |
| Граничные значения | int64 (0, −1, max, max+1), int32 (`quantity`), длины (0, 1, 300) | `9223372036854775808` → 400 |
| Таблица решений | `login`: пользователь существует × пароль верен | TC-USR-LOG-001…004 |
| Переходы состояний | pet / order / user жизненные циклы | TC-INT-002, TC-PET-DEL-001 |
| Попарное комбинирование | form-update: `name` × `status` | TC-PET-FRM-001…003 |
| Data-driven по контракту | рецепты × media types × заголовки | `response-conformance.spec.ts` |
| Property-based / фаззинг | входы из схем | TC-FZZ-001 |
| Error guessing | «отравляющие» входы | `tests/isolated/` |

## 5. Каденс

| Набор | Триггер | Окружение | Лимит |
|-------|---------|-----------|-------|
| Гейт: L0–L3 + security | push / PR в `main`, ручной | `ci-gate` | ≤ 5 мин |
| Isolated | тот же запуск, отдельный job | `ci-isolated` | ≤ 3 мин |
| Stability: гейт ×3, случайный порядок | тот же запуск, отдельный job | один контейнер без перезапусков | ≤ 3 мин |
| Fuzz + Load | nightly 03:00 UTC, ручной | `ci-nightly` | ≤ 20 мин |
| Локально | `make test`, `make isolated`, `make nightly` | `docker compose` | — |

## 6. Критерии

**Вход:** `make status` — сервис вверх, sha256 совпадают; `make lint typecheck docs-check` зелёные.

**Выход (гейт PR):** L0 100 %; нет падений вне known-кейсов; нет неожиданных проходов known-кейсов; изолированный job без новых падений; покрытие API 19/19.

**Выход (релизный):** нет открытых `blocker`/`critical` без `accepted-risk`; фаззинг и нагрузка в порогах.

**Приостановка:** drift контракта, недоступность образа, > 20 % падений по окружению.

## 7. Риски плана

| Риск | Митигация |
|------|-----------|
| Гейт «привыкает» к ~90 known | Отчёт отделяет known от failed; неожиданный проход ломает прогон; тренд виден в истории Allure |
| Дефекты контракта мешают судить реализацию | Тип `contract` в карточках; L1-кейсы ссылаются на карточку контракта |
| XML не проверяется структурно | Well-formedness + корень; по XSD не проверяется — контракт не содержит схем XML |
| Нагрузка на shared runner шумит | Мягкие пороги, фиксированный профиль, выводы — по тренду |
