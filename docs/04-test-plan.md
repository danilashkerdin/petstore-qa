# 04. Тест-план

| | |
|---|---|
| **Статус** | действующий, v1.0 |
| **Вход** | [Стратегия](01-test-strategy.md) · [Риски и зоны](03-risk-assessment.md) · [Архитектура](02-architecture.md) |
| **Выход** | Автотесты в `tests/`, [Каталог кейсов (ген.)](06-test-catalog.md), [Матрица трассировки (ген.)](05-traceability-matrix.md), Allure-отчёт |

---

## 1. Пирамида тестирования

```mermaid
flowchart TB
    L3["L3 Integration · ~8 кейсов<br/>сквозные бизнес-сценарии, дорогие, медленные"]
    L2["L2 Functional · ~95 кейсов (+ security ~20)<br/>по операции: позитив · негатив · границы"]
    L1["L1 Contract · ~70 параметризованных кейсов<br/>19 операций × media types, заголовки, HTTP-семантика"]
    L0["L0 Smoke · 10 кейсов<br/>критический путь, < 60 c, каждый push"]
    L0 --> L1 --> L2 --> L3
```

Для black-box API нет «юнит-тестов» в классическом смысле. Основание пирамиды здесь — **дешёвые
data-driven проверки контракта**: один тест-рецепт на операцию, размножаемый по media types и
заголовкам. Они дают наибольший охват на строку кода и ловят класс «реализация уехала от спеки».

| Уровень | Что проверяем | Оракул | Скорость | Где выполняется |
|---------|---------------|--------|----------|-----------------|
| **L0 Smoke** | Критический путь через все три ресурса + drift контракта | Контракт + факты | секунды | PR-гейт, nightly, перед любым набором |
| **L1 Contract** | Целостность спеки; конформность ответов (статус, media type, схема, заголовки); объявленные request media types; HTTP-семантика | Контракт (приоритет 1), RFC 9110 (2) | ~10 c | PR-гейт |
| **L2 Functional** | Поведение каждой операции: позитив, негатив, граничные значения, жизненный цикл | Контракт + трактовки [03, §5](03-risk-assessment.md) | ~30 c | PR-гейт |
| **L3 Integration** | Сквозные сценарии через ресурсы; согласованность состояния (inventory) | Бизнес-правила I-1…I-8 | ~10 c | PR-гейт |
| **Security** (ортогонально) | authn / authz / injection / disclosure / headers / robustness — с уровнем L1 или L2 | Контракт `security`, RFC, OWASP | ~10 c | PR-гейт |
| **Isolated** | «Отравляющие» и деструктивные сценарии | Контракт + RQ-STATE-INT | ~5 c | Отдельный job, свежий контейнер |
| **Nightly** | Property-based фаззинг (Schemathesis), нагрузка (Locust) | Baseline + пороги | минуты | `nightly.yml` |

## 2. Приоритеты кейсов

| P | Определение | Наборы, где обязательно |
|---|-------------|-------------------------|
| P0 | Отказ критичного пути или безопасности; регрессия делает сервис неработоспособным | Smoke, nightly, гейт |
| P1 | Существенная функция / несоответствие контракту с обходным путём | Гейт |
| P2 | Граничные значения, второстепенные функции | Гейт |
| P3 | Полировка, softening/hardening, документированные наблюдения | Гейт |

Severity в Allure: P0→`blocker`, P1→`critical`, P2→`normal`, P3→`minor`.

## 3. Наборы и содержание

### 3.1 L0 Smoke — `tests/l0_smoke/` (`@smoke`, 10 кейсов)

| ID | Сценарий | P |
|----|----------|---|
| TC-SMOKE-001 | Сервис отвечает, питомец по своему id читается | P0 |
| TC-SMOKE-002 | Развёрнутый контракт совпадает с замороженным (drift) | P0 |
| TC-SMOKE-003 | Pet: add → get → update → findByStatus → delete → 404 | P0 |
| TC-SMOKE-004 | Pet в XML: add (XML body) → get (Accept XML) | P1 |
| TC-SMOKE-005 | Order: place → get → delete → 404 | P0 |
| TC-SMOKE-006 | Inventory: map статус → целое | P0 |
| TC-SMOKE-007 | User: create → get → update → delete → 404 | P0 |
| TC-SMOKE-008 | login → logout | P0 |
| TC-SMOKE-009 | createWithList(2) → оба читаются | P1 |
| TC-SMOKE-010 | uploadImage → 2xx | P1 |

### 3.2 L1 Contract — `tests/l1_contract/` (`@contract`)

| Файл | Группа | Содержание | Кейсов |
|------|--------|-----------|--------|
| `test_spec_integrity.py` | Спека | Валидность OAS 3.0; sha256 == pin; развёрнутая == замороженной; content-type; ожидаемая форма (19 операций, 2 security-схемы) | 5 |
| `test_response_conformance.py` | Ответы | Параметризовано: happy-path каждой операции × каждый объявленный response media type → статус объявлен, `Content-Type` объявлен, тело валидно по схеме (JSON — jsonschema, XML — well-formed + корневой элемент), заголовки ответа (`login`) на месте и по формату | ~30 |
| `test_request_conformance.py` | Запросы | Обязательное тело отсутствует → объявленная ошибка; каждый объявленный request media type принимается (2xx); необъявленный → 415; тело `null` / отсутствует на optional-body операциях → не 5xx | ~30 |
| `test_http_semantics.py` | RFC 9110 | 405 + `Allow` на каждом пути; `TRACE` отключён; `HEAD` без тела; `OPTIONS` с `Allow`; неизвестный маршрут 404; тело ошибки парсится и соответствует `Content-Type`; XML-ошибки well-formed | ~25 |

### 3.3 L2 Functional — `tests/l2_functional/` (`@functional`, `@negative` где негатив)

| Модуль | Кейсы (ID-префикс) | Техники |
|--------|--------------------|---------|
| `pet/test_add_pet.py` | ADD-001…: JSON/XML/form, вложенные category/tags, unicode, int64 max, `null` status, unknown fields, повторный add того же id, `photoUrls` не массив, без `id` (xfail DEF-008), без `name` (изолир.) | Эквивалентность, границы, state transition |
| `pet/test_update_pet.py` | UPD-001…: обновление JSON/XML, 404, malformed, без `id` (xfail DEF-008), int64 max, тело == сохранённое | Эквивалентность, границы |
| `pet/test_get_pet.py` | GET-001…: 200, 404, не-целое, int64 overflow, отрицательный/0, float, после delete, ведущие нули | Границы (0, −1, max, max+1), |
| `pet/test_find_by_status.py` | FBS-001…: один статус, несколько (xfail DEF-013), невалидный, без параметра (xfail DEF-025), регистр, пробел, пусто, валид+невалид (xfail DEF-013), без чужих статусов | Эквивалентность, комбинаторика |
| `pet/test_find_by_tags.py` | FBT-001…: один тег, неизвестный, несколько (xfail DEF-023), без параметра, регистр, питомец с несколькими тегами, запятая | Эквивалентность |
| `pet/test_update_with_form.py` | FRM-001…: name+status, только name (xfail DEF-010), только status (xfail DEF-022), без параметров, 404, прочие поля сохраняются | Попарное комбинирование параметров |
| `pet/test_upload_image.py` | UPL-001…: 200, схема ApiResponse (xfail DEF-021), 404, 415, без тела (xfail DEF-012), `additionalMetadata` | Эквивалентность |
| `pet/test_delete_pet.py` | DEL-001…: 2xx → 404, несуществующий (xfail DEF-011), не-целое, с `api_key` | State transition |
| `store/test_inventory.py` | INV-001…: форма map, ключи, дельта +N при place, дельта −N при delete (I-1) | Переходы состояний, ожидаемое значение |
| `store/test_place_order.py` | PLC-001…: JSON/XML/form, shipDate round-trip, int32 max / overflow, отрицательный (xfail DEF-014), без id, два без id (xfail DEF-026), без тела (xfail DEF-012), form без `complete` (xfail DEF-012), form `shipDate` (xfail DEF-027), `complete` default | Границы int32, эквивалентность |
| `store/test_get_order.py` | OGET-001…: 200, 404, не-целое, int64 max, отрицательный/0, после delete | Границы |
| `store/test_delete_order.py` | ODEL-001…: 2xx → 404, несуществующий (xfail DEF-011), не-целое | State transition |
| `user/test_create_user.py` | CRT-001…: JSON/XML, спецсимволы в username (unicode, пробел, `/`), 300 символов, без id, malformed, пароль в ответе (xfail DEF-015), без тела (xfail DEF-012), form (xfail DEF-012) | Эквивалентность, границы |
| `user/test_create_with_list.py` | LST-001…: 3 пользователя, пустой список, объект вместо массива, malformed, без тела (xfail DEF-012), пароль в ответе (xfail DEF-015) | Эквивалентность |
| `user/test_login.py` | LOG-001…: валидные креды + заголовки, неверный пароль / неизвестный / без параметров (xfail DEF-002), тело — строка | Решающая таблица (user × password) |
| `user/test_logout.py` | LGO-001…: logout, logout без login | Эквивалентность |
| `user/test_get_user.py` | UGET-001…: 200, 404, после delete, спецсимволы | Эквивалентность |
| `user/test_update_user.py` | UUPD-001…: JSON/XML, 404, form (xfail DEF-012), malformed, rename (I-2), без тела (xfail DEF-012), пароль в ответе (xfail DEF-015) | Эквивалентность |
| `user/test_delete_user.py` | UDEL-001…: 2xx → 404, несуществующий (xfail DEF-011), пустой username | State transition |

### 3.4 L3 Integration — `tests/l3_integration/` (`@integration`, 8 кейсов)

| ID | Сценарий | P |
|----|----------|---|
| TC-INT-001 | Каталог → заказ → инвентарь: pet (available) → order qty 3 → inventory `placed` +3 → delete order → −3 | P0 |
| TC-INT-002 | Жизненный цикл питомца через media types: add JSON → update XML → form → uploadImage → findByStatus → delete → 404 | P1 |
| TC-INT-003 | Жизненный цикл пользователя: create → get → login → logout → update → delete → 404 | P0 |
| TC-INT-004 | Пакет: createWithList(3) → update одного → delete одного → остальные целы | P1 |
| TC-INT-005 | Два заказа на одного питомца независимы (delete одного не трогает другой) | P2 |
| TC-INT-006 | Согласованность поиска: PUT status → findByStatus(new) содержит, findByStatus(old) не содержит | P1 |
| TC-INT-007 | Inventory после серии из 5 заказов со смешанными статусами == сумма дельт | P1 |
| TC-INT-008 | Rename пользователя (I-2) сохраняет данные | P3 |

### 3.5 Security — `tests/security/` (`@security` + уровень L1/L2)

| Файл | Кейсы | Уровень | Известные дефекты |
|------|-------|---------|-------------------|
| `test_authorization.py` | AUTHZ-001…007: pet/store/user без кредов, с мусорным `api_key`/Bearer → 401/403 | L2 | DEF-003 (все xfail) |
| `test_authentication.py` | AUTHN-001 SQLi в login; AUTHN-002 login удалённого пользователя → 400 | L2 | DEF-002 (xfail) |
| `test_injection.py` | INJ-001 XXE; INJ-002 SQLi в path; INJ-004 stored XSS → JSON; INJ-005 path traversal; INJ-006 NoSQL-оператор | L2 | — (все проходят) |
| `test_information_disclosure.py` | DISC-001 `Server`; DISC-002 WADL/`OPTIONS`; DISC-003 Java-классы в сообщениях | L1/L2 | DEF-018 (xfail) |
| `test_headers_cors.py` | HDR-001 nosniff; HDR-002 XFO/CSP на UI; HDR-003 CORS `*` + credential-заголовки | L1 | DEF-019, DEF-020 (xfail) |
| `test_robustness.py` | ROB-001 malformed JSON на каждой пишущей операции; ROB-002 JSON с чужим Content-Type; ROB-003 `null`-тело; ROB-004 массив 1000 элементов; ROB-005 8 КБ path/query | L2 | DEF-012 (xfail для `null` на user/order) |

### 3.6 Isolated — `tests/isolated/` (`@poison` / `@destructive_to_seed`, отдельный контейнер)

| ID | Сценарий | Дефект |
|----|----------|--------|
| TC-PSN-001 | `createUser` без `username` → 4xx; TC-PSN-002 после этого другие пользователи читаются (нет каскада) | DEF-001 |
| TC-PSN-003 | `createWithList` с элементом без `username` → 4xx | DEF-001 |
| TC-PSN-004 | `updateUser` с телом без `username` → 4xx | DEF-001 |
| TC-PSN-005 | `username: null` → 4xx | DEF-001 |
| TC-PSN-006 | Заказ без `status` → inventory остаётся 200 (cleanup восстанавливает) | DEF-004 |
| TC-PSN-007 | Заказ с не-enum `status` → inventory без мусорных ключей | DEF-007 |
| TC-PSN-008/009 | `POST /pet` без `name` / без `photoUrls` → 405 | DEF-005 |
| TC-PSN-010 | `POST /pet` со статусом вне enum → 405 | DEF-006 |
| TC-PSN-011/012/013 | `PUT /pet` без `name`; `PUT /pet` и form-update со статусом вне enum → отклонено | DEF-005 / DEF-006 |
| TC-PSN-014 | Заказ со статусом вне enum → 405 | DEF-007 |
| TC-PSN-015 | Ключи inventory ⊆ enum на чистом контейнере | — (проходит) |
| TC-SED-001/002 | `id: 1.5` / `id: "1"` → не перезаписывают сид-питомца 1 | DEF-009 |
| TC-SED-003 | Удаление сид-заказа отражается на inventory (I-1) | — (проходит) |
| TC-SED-004 | Обновление сид-питомца через PUT сохраняется | — (проходит) |
| TC-SED-005 | findByTags на seed: `tag1` → {1, 4, 7} | — (проходит) |

### 3.7 Nightly — `tests/nightly/` + `load/`

| ID | Содержание | Оракул |
|----|-----------|--------|
| TC-FZZ-001 | Schemathesis по замороженному контракту против живого сервиса; проверки 5xx / схема / статус / content-type; diff с `fuzz/baseline.json` | Новых находок нет |
| LOAD | Locust: профиль 70 % `getPetById`, 15 % `findByStatus`, 10 % `placeOrder`, 5 % `addPet`, 20 пользователей, 2 мин | p95 < 500 мс, ошибки < 1 %, rps ≥ 50 (нативный amd64 CI) |

## 4. Техники тест-дизайна

| Техника | Где применена | Пример |
|---------|---------------|--------|
| Эквивалентное разбиение | Входы каждой операции: валидный / невалидный тип / отсутствующий / пустой | `petId`: целое ✓, `abc` ✗, overflow ✗, отсутствует (путь) |
| Граничные значения | int64 (0, −1, max, max+1), int32 (`quantity` max/max+1), длины строк (0, 1, 300) | GET-004 `9223372036854775808` → 400 |
| Таблица решений | `login`: пользователь существует × пароль верен | LOG-001…004 |
| Переходы состояний | pet: created → updated → form-updated → deleted → 404; order: placed → deleted | TC-INT-002, DEL-001 |
| Попарное комбинирование | form-update: `name` × `status` (есть/нет) → 4 комбинации | FRM-001…004 |
| Data-driven по контракту | happy-path рецепты × media types × заголовки | `test_response_conformance.py` |
| Property-based / фаззинг | Schemathesis генерирует входы из схем | TC-FZZ-001 |
| Предугадывание ошибок (error guessing) | «Отравляющие» входы: без `username`, без `status`, `id: 1.5`, `null`-тела | `tests/isolated/` |

## 5. Соответствие рисков и наборов

| Риск | Набор | ID кейсов |
|------|-------|-----------|
| R-01 user-store poison | Isolated | PSN-001…005 |
| R-02 inventory poison | Isolated + L2 | PSN-006/007/014, INV-006/007 |
| R-03 auth bypass | L2 + Security | LOG-002…004, AUTHN-001/002 |
| R-04 no authorization | Security | AUTHZ-001…007 |
| R-05 data loss on update | L2 | FRM-002, PSN-011, UPD-005 |
| R-06 invalid data persisted | L1 + L2 + Isolated | CON (schema), PSN-008…013 |
| R-07 5xx on valid input | L1 + L2 + fuzz | ADD-009, PLC-010/011, CRT-007, LST-005, UUPD-007, UPL-005 |
| R-08 id coercion | Isolated | SED-001/002 |
| R-09 DELETE semantics | L2 | DEL-002, ODEL-002, UDEL-002 |
| R-10 contract drift | L1 | CON-003 |
| R-11 contract defects | L1 | CON (response schema), DEF-028…033 |
| R-12 disclosure | Security | DISC-001…003, UGET-004, UPL-002 |
| R-13 CORS / headers | Security | HDR-001…003 |
| R-14 wrong search results | L2 | FBS-002/008, FBT-003, FBS-004 |
| R-15 numeric boundaries | L2 + L3 | PLC-006/007, INV-…, INT-007 |
| R-16 media types | L1 | CON request/response, xml well-formed |
| R-17 HTTP semantics | L1 | 405+Allow |
| R-18 size limits | nightly (fuzz/load) | наблюдение |
| R-19 injections | Security | INJ-001…006 |
| R-20 id collision | L2 | PLC-013/014 |
| R-21 login headers | L1 + L2 | CON login headers, LOG-001 |
| R-22 uploadImage schema | L1 + L2 | CON uploadImage, UPL-002 |
| R-23 form shipDate | L2 | PLC-012 |
| R-24 default status | L2 | FBS-004 |

## 6. Каденс запусков и окружения

| Набор | Триггер | Окружение | Лимит времени |
|-------|---------|-----------|---------------|
| L0 + L1 + L2 + L3 + Security (гейт) | push / PR в `main`, ручной | `ci-gate` — свежий service container | ≤ 5 мин |
| Isolated | тот же запуск, отдельный job | `ci-isolated` — свой контейнер | ≤ 3 мин |
| Fuzz + Load | nightly 03:00 UTC, ручной | `ci-nightly` — отдельные контейнеры | ≤ 20 мин |
| Локально | `make test`, `make isolated`, `make nightly` | `docker compose` | — |

Allure: корень сайта — последний прогон, `runs/<n>` — копия каждого прогона, `nightly/` — ночной.

## 7. Критерии

**Вход**: `make status` — сервис вверх, sha256 совпадают; `make lint typecheck docs-check` зелёные.

**Выход (гейт PR)**:
1. L0 — 100 % pass.
2. Новые падения (не `xfail`) отсутствуют.
3. `XPASS` отсутствует (иначе — снять `known_bug`).
4. Изолированный job: известные дефекты воспроизводятся (xfail), новых падений нет.
5. Статические проверки и `docs-check` зелёные.

**Выход (релизный, для сервиса)**: нет открытых `blocker`/`critical` без `accepted-risk`; фаззинг и нагрузка в порогах.

**Приостановка**: drift контракта, недоступность образа, > 20 % падений по окружению.

## 8. Риски плана и митигации

| Риск | Митигация |
|------|-----------|
| Гейт «привыкает» к ~70 xfail | Отчёт отделяет xfail от failed; `XPASS` ломает прогон; счётчик xfail виден в истории Allure |
| Дефекты контракта мешают судить реализацию | Тип `contract` в карточках; в L1 такие кейсы помечены `known_bug` и указывают на карточку контракта |
| Схемы XML не валидируются структурно | Well-formedness + корень; структурная проверка XML — в baseline фаззера (content_type/schema) |
| Нагрузка на shared runner шумит | Пороги мягкие (p95 500 мс), профиль фиксирован, выводы — по тренду в истории |
