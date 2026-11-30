# 03. Оценка рисков, зоны критичности, реестр требований

| | |
|---|---|
| **Статус** | действующая, v1.0 |
| **Метод** | risk-based: критичность зоны = влияние × вероятность; глубина тестирования пропорциональна рейтингу риска |
| **Связанные** | [Стратегия](01-test-strategy.md) · [Тест-план](04-test-plan.md) · [Дефекты](defects/) · [Матрица (ген.)](05-traceability-matrix.md) |

---

## 1. Карта сервиса

```mermaid
flowchart LR
    C[Клиент / Swagger UI / SDK]
    subgraph API[Petstore v3]
        PET[pet: каталог<br/>8 операций]
        STORE[store: заказы, инвентарь<br/>4 операции]
        USER[user: пользователи, сессия<br/>7 операций]
    end
    C --> PET & STORE & USER
    PET -. "POST заказ на petId" .-> STORE
    STORE -. "inventory = Σ quantity по status" .-> STORE
    USER -. "login/logout (сессия)" .-> USER
    MEM[(in-memory Map<br/>общий, сброс = restart)]
    PET & STORE & USER --- MEM
```

Все три ресурса живут в **одном** in-memory хранилище — поэтому «отравление» одного ресурса
касается всех клиентов, а не только автора запроса.

## 2. Зоны критичности

| Зона | Ресурсы / операции | Критичность | Обоснование | Глубина |
|------|--------------------|-------------|-------------|---------|
| **Z1 Store & inventory** | `POST /store/order`, `GET/DELETE /store/order/{id}`, `GET /store/inventory` | **Critical** | Прямой бизнес-путь (заказ = выручка). Inventory считается агрегацией по всем заказам — одно «плохое» значение ломает его для всех ([DEF-004](defects/DEF-004-inventory-poison-statusless-order.md), [DEF-014](defects/DEF-014-order-quantity-not-validated.md)) | Позитив, негатив, границы int32/int64, жизненный цикл, агрегация, изолированные poison-сценарии, нагрузка |
| **Z2 Users & session** | `POST /user`, `createWithList`, `GET/PUT/DELETE /user/{username}`, `login`, `logout` | **Critical** | Безопасность (аутентификация/авторизация) и blocker-уязвимость к состоянию ([DEF-001](defects/DEF-001-user-store-poison.md), [DEF-002](defects/DEF-002-login-no-credential-check.md), [DEF-015](defects/DEF-015-password-returned-in-responses.md)) | Позитив, негатив, спецсимволы в username, security-набор, изолированные poison-сценарии |
| **Z3 Pet catalog** | `POST/PUT /pet`, `findByStatus`, `findByTags`, `GET/POST/DELETE /pet/{id}`, `uploadImage` | **High** | Основные данные продукта; вход для магазина; валидация отсутствует почти полностью ([DEF-005](defects/DEF-005-pet-required-fields-not-validated.md)–[DEF-010](defects/DEF-010-form-update-name-only-clears-status.md), [DEF-013](defects/DEF-013-find-by-status-ignores-additional-values.md)) | Позитив, негатив, границы, enum, идентификаторы, media types, деструктивные сценарии в изоляции |
| **Z4 Contract & transport** | Спецификация, media types (JSON/XML/form), content negotiation, заголовки, HTTP-семантика, CORS | **Medium** | Влияет на всех клиентов сразу (генерация SDK, парсинг). Дефекты здесь не роняют сервис, но ломают клиентские библиотеки ([DEF-017](defects/DEF-017-405-without-allow-header.md)–[DEF-021](defects/DEF-021-cors-wildcard-with-credential-headers.md), [DEF-029](defects/DEF-029-contract-create-with-list-response-schema.md)–[DEF-034](defects/DEF-034-contract-stale-order-id-constraints.md)) | Полное L1: все операции × все объявленные media types, заголовки ответов, drift |
| **Z5 Robustness / целостность состояния** | Любой вход, способный дать 5xx или сделать сервис неработоспособным | **High** | Клиент не должен уметь ронять сервер ([DEF-012](defects/DEF-012-unhandled-500-missing-body.md)); отказ общего хранилища — потеря сервиса для всех | Негативные тела/заголовки/пути, отсутствующие тела, фаззинг nightly |

```mermaid
quadrantChart
    title Зоны: вероятность дефекта × влияние
    x-axis Низкая вероятность --> Высокая вероятность
    y-axis Низкое влияние --> Высокое влияние
    quadrant-1 Тестировать глубоко
    quadrant-2 Тестировать глубоко
    quadrant-3 Мониторить
    quadrant-4 L1 достаточно
    "Z1 Store": [0.8, 0.95]
    "Z2 Users": [0.9, 0.95]
    "Z3 Pet": [0.85, 0.6]
    "Z5 Robustness": [0.7, 0.7]
    "Z4 Contract": [0.75, 0.4]
```

## 3. Реестр требований (`RQ-…`)

По одному требованию на операцию (ID и ссылка берутся из контракта автоматически) + атрибуты качества.

| ID | Требование | Зона | Источник |
|----|------------|------|----------|
| RQ-PET-ADD | `POST /pet` — добавить питомца; тело `Pet` (required `name`, `photoUrls`); 200 / 405 | Z3 | Контракт `addPet` |
| RQ-PET-UPD | `PUT /pet` — обновить существующего; 200 / 400 / 404 / 405 | Z3 | `updatePet` |
| RQ-PET-FBS | `GET /pet/findByStatus` — фильтр по нескольким `status`, default `available`; 200 / 400 | Z3 | `findPetsByStatus` |
| RQ-PET-FBT | `GET /pet/findByTags` — фильтр по тегам; 200 / 400 | Z3 | `findPetsByTags` |
| RQ-PET-GET | `GET /pet/{petId}` — получить; 200 / 400 / 404 | Z3 | `getPetById` |
| RQ-PET-FRM | `POST /pet/{petId}` — обновить через query `name`/`status` (оба опциональны) | Z3 | `updatePetWithForm` |
| RQ-PET-DEL | `DELETE /pet/{petId}` — удалить; 400 | Z3 | `deletePet` |
| RQ-PET-UPL | `POST /pet/{petId}/uploadImage` — `octet-stream` → 200 `ApiResponse` | Z3 | `uploadFile` |
| RQ-INV-GET | `GET /store/inventory` — map статус → количество; `api_key` | Z1 | `getInventory` |
| RQ-ORD-PLC | `POST /store/order` — создать заказ; 200 / 405 | Z1 | `placeOrder` |
| RQ-ORD-GET | `GET /store/order/{orderId}` — 200 / 400 / 404 | Z1 | `getOrderById` |
| RQ-ORD-DEL | `DELETE /store/order/{orderId}` — 400 / 404 | Z1 | `deleteOrder` |
| RQ-USR-CRT | `POST /user` — создать пользователя | Z2 | `createUser` |
| RQ-USR-LST | `POST /user/createWithList` — создать список | Z2 | `createUsersWithListInput` |
| RQ-USR-LOG | `GET /user/login` — вход; 200 (+`X-Rate-Limit`, `X-Expires-After`) / 400 | Z2 | `loginUser` |
| RQ-USR-LGO | `GET /user/logout` — выход | Z2 | `logoutUser` |
| RQ-USR-GET | `GET /user/{username}` — 200 / 400 / 404 | Z2 | `getUserByName` |
| RQ-USR-UPD | `PUT /user/{username}` — обновить | Z2 | `updateUser` |
| RQ-USR-DEL | `DELETE /user/{username}` — 400 / 404 | Z2 | `deleteUser` |
| RQ-SPEC-VALID | Замороженный контракт — валидный документ OpenAPI 3.0 | Z4 | [ADR-001](adr/ADR-001-contract-as-oracle.md) |
| RQ-SPEC-DRIFT | Развёрнутый контракт байт-в-байт равен замороженному | Z4 | ADR-001 |
| RQ-HTTP-SEM | HTTP-семантика RFC 9110: `405`+`Allow`, `415`, тело соответствует `Content-Type`, XML well-formed | Z4 | RFC 9110 §15.4.6, §15.5.16, §8.3 |
| RQ-SEC-AUTHN | `login` отклоняет неверные учётные данные (400) | Z2 | Контракт `loginUser`, OWASP ASVS V2 |
| RQ-SEC-AUTHZ | Объявленные security-схемы enforcing: без кредов / с мусорным токеном — 401/403 | Z2, Z4 | Контракт `security` операций |
| RQ-SEC-DATA | В ответах нет секретов и внутренностей (пароли, классы Java, temp-пути, версии) | Z2, Z4 | OWASP ASVS V13/V14 |
| RQ-SEC-HDR | Security-заголовки (`X-Content-Type-Options`, `X-Frame-Options`, CSP) и ограничительный CORS | Z4 | OWASP Secure Headers |
| RQ-SEC-INJ | Устойчивость к XXE, SQLi, хранимым XSS-строкам | Z3, Z5 | OWASP ASVS V5 |
| RQ-ROB-5XX | Ни один клиентский вход не вызывает 5xx | Z5 | RFC 9110 §15.6.1 |
| RQ-STATE-INT | Ни один вход не делает сервис неработоспособным для других клиентов | Z1, Z2, Z5 | ADR-003 |

## 4. Реестр рисков (`R-…`)

Вероятность и влияние 1–5; рейтинг = произведение. «Тесты» — уровни, закрывающие риск (детально в
[04-test-plan.md](04-test-plan.md) и [матрице](05-traceability-matrix.md)).

| ID | Риск | Зона | P | I | Рейтинг | Тесты | Дефекты |
|----|------|------|---|---|---------|-------|---------|
| R-01 | Пользователь без `username` ломает все `/user/*` до перезапуска | Z2 | 4 | 5 | **20** | L2 isolated (poison), nightly fuzz | DEF-001 |
| R-02 | Заказ без `status` / с не-enum `status` ломает/засоряет inventory | Z1 | 4 | 5 | **20** | L2 store, L2 isolated, L3 | DEF-004, DEF-007 |
| R-03 | `login` принимает любые креды → обход аутентификации | Z2 | 5 | 5 | **25** | security | DEF-002 |
| R-04 | Security-схемы не enforcing: запись/удаление без авторизации | Z2, Z4 | 5 | 5 | **25** | security | DEF-003 |
| R-05 | Потеря данных при обновлении (form только `name` стирает `status`; PUT без required полей) | Z3 | 4 | 4 | **16** | L2 pet, L3 | DEF-005, DEF-010 |
| R-06 | Невалидные данные сохраняются (required/enum) → «сломанный» каталог и ответы вне схемы | Z1, Z3 | 5 | 4 | **20** | L1, L2 pet/store | DEF-005, DEF-006, DEF-007 |
| R-07 | 5xx на валидных по контракту входах (нет `id`, нет тела, form без `complete`) | Z5 | 4 | 4 | **16** | L1, L2, nightly fuzz | DEF-008, DEF-012 |
| R-08 | Молчаливое приведение идентификаторов (`1.5`→1, `"7"`→7) перезаписывает чужие записи | Z3 | 3 | 5 | **15** | L2 isolated | DEF-009 |
| R-09 | `DELETE` несуществующего → 200: клиент не отличает удаление от «не было» | Z1, Z2, Z3 | 5 | 3 | **15** | L2 | DEF-011 |
| R-10 | Дрейф контракта при re-deploy | Z4 | 2 | 5 | **10** | L1 (drift) | — |
| R-11 | Дефекты контракта (нет 200/404/415, противоречия) ломают SDK | Z4 | 4 | 3 | **12** | L1 | DEF-029…DEF-034, DEF-023 |
| R-12 | Раскрытие информации: версии, Java-классы, temp-пути, пароли в ответах | Z2, Z4 | 5 | 3 | **15** | security | DEF-015, DEF-019, DEF-022 |
| R-13 | CORS `*` + credential-заголовки; UI без CSP/XFO | Z4 | 3 | 3 | **9** | security | DEF-020, DEF-021 |
| R-14 | Фильтры возвращают неверный результат (только первый `status`, дубликаты по тегам) | Z3 | 4 | 3 | **12** | L2 pet | DEF-013, DEF-024, DEF-026 |
| R-15 | Числовые границы: переполнение int32 в агрегатах, отрицательный `quantity` | Z1 | 3 | 4 | **12** | L2 store, L3 | DEF-014 |
| R-16 | Media types: XML-тела невалидны, form → 500 на user-эндпоинтах | Z4, Z5 | 4 | 3 | **12** | L1 | DEF-012, DEF-018 |
| R-17 | HTTP-семантика: 405 без `Allow` | Z4 | 5 | 2 | **10** | L1 | DEF-017 |
| R-18 | Нет ограничений на размер запроса (5 МБ принято) | Z5 | 3 | 3 | **9** | L2 robustness, load | наблюдение §6 |
| R-19 | Инъекции: XXE заблокирован, SQLi-строки не интерпретируются, XSS-строки хранятся как данные (JSON) | Z3, Z5 | 2 | 4 | **8** | security | — |
| R-20 | Заказы без `id` сталкиваются в `id = 0` и перезаписывают друг друга | Z1 | 3 | 3 | **9** | L2 store | DEF-027 |
| R-21 | Заголовки ответа `login` не соответствуют объявленному формату (`X-Expires-After`) | Z2 | 5 | 2 | **10** | L1, L2 user | DEF-025 |
| R-22 | `uploadImage` возвращает не `ApiResponse`, а `Pet` с путём к temp-файлу | Z3 | 5 | 2 | **10** | L1, L2 pet | DEF-022 |
| R-23 | Форма заказа игнорирует `shipDate` | Z1 | 3 | 2 | **6** | L2 store | DEF-028 |
| R-24 | `findByStatus` без параметра не использует `default: available` | Z3 | 3 | 2 | **6** | L2 pet | DEF-026 |
| R-25 | Параллельные `POST /store/order`: гонка в хранилище заказов (`ConcurrentModificationException`) → спорадические 500; при большом объёме — риск полной неработоспособности магазина | Z1 | 4 | 4 | **16** | Nightly | DEF-035 |
| R-26 | Списки питомцев (`findByStatus`, `findByTags`) при параллельной записи: `ConcurrentModificationException` на итерации → спорадические 500 на чтении | Z3 | 4 | 3 | **12** | Nightly | DEF-036 |

## 5. Зафиксированные трактовки (контракт неполон или противоречив)

Эти решения — оракул там, где контракт молчит; попадают в тесты как есть.

| # | Вопрос | Трактовка | Основание |
|---|--------|-----------|-----------|
| I-1 | Что считает `GET /store/inventory`? | **Σ `quantity` заказов по `status`**; на свежем контейнере `placed:100, approved:50, delivered:50` (quantities сид-заказов). Проверяем дельтами: заказ `quantity=3, status=placed` → `placed` +3 | Проверено экспериментально; «pet inventories» в описании — ошибка контракта ([DEF-031](defects/DEF-031-contract-inventory-semantics.md)) |
| I-2 | `PUT /user/{username}` с другим `username` в теле | Переименование: старое имя → 404, новое → 200 | Наблюдаемое поведение непротиворечиво; контракт не определяет |
| I-3 | `GET /pet/findByTags` без `tags` | 400 — принято (у параметра нет `default`) | Контракт |
| I-4 | `Accept` с неприемлемым типом (`text/html`, `application/x-unknown`) | 200 `application/json` — наблюдение, не дефект (распространённая мягкая стратегия) | RFC 9110 §12.5.1 допускает, но не требует 406 |
| I-5 | Неизвестные поля тела, числа вместо строк в `photoUrls`/`name` | Игнорируются / приводятся к строке — наблюдение, не дефект | Контракт не задаёт `additionalProperties: false` |
| I-6 | `DELETE` успешен | 200 с пустым телом (order, user) или текстом `Pet deleted` (pet) | Контракт не объявляет успех ([DEF-032](defects/DEF-032-contract-missing-success-and-error-responses.md)) |
| I-7 | Массив в `findByStatus`/`findByTags` | Повторённые параметры (`explode: true`): `status=a&status=b`; запятая — не разделитель | Сериализация по контракту; описание «comma separated» противоречит — [DEF-030](defects/DEF-030-contract-multi-value-serialization-contradiction.md) |
| I-8 | Seed-данные | Тесты их не читают и не меняют (кроме `destructive_to_seed` в изоляции); форма seed зафиксирована в [01, §1](01-test-strategy.md) | ADR-003 |
| I-9 | `POST /user/createWithList` с пустым массивом `[]` | 400 `No User provided` — принято (бизнес-валидация); контракт не объявляет ни `minItems: 1`, ни ответ 400 | Наблюдение ([TC-USR-LST-002](06-test-catalog.md)); фаззер помечает это как ST202 и держит в baseline с этой трактовкой |

## 6. Наблюдения вне статуса дефекта

Фиксируются, чтобы не потерять, но не заводятся как дефекты объекта тестирования (вне скоупа или
требуют продуктового решения).

| Наблюдение | Комментарий |
|------------|-------------|
| Образ: Alpine, собран 2023-03-30, процесс от **root**, Jetty 9.4.9 (2018, EOL), Jersey 2.26 (2017) | Устаревшие компоненты с потенциальными CVE; запуск от root — нарушение best practice. Рекомендация DevOps: пересборка на актуальных версиях, non-root user |
| Нет ограничений на размер тела/длину строк (имя 100 КБ, тело 5 МБ приняты) | Риск resource exhaustion (R-18); нужен лимит на уровне Jetty/прокси |
| 414 и прочие ошибки контейнера отдаются HTML-страницей Jetty, а не JSON | Неединообразная форма ошибок; minor hardening |
| HTTP/1.1, без сжатия ответов | Производительность/совместимость — вне скоупа |
| `TRACE` отключён (403), `HEAD` работает, `OPTIONS` отдаёт WADL с версией Jersey | TRACE ✓; WADL — часть DEF-019 |
| `JSON` `shipDate` парсится мягко (дата без времени, epoch, без таймзоны) | Не дефект; xml/json тело дают одинаковую нормализацию в UTC |
| `GET /pet/+1`, `/pet/0001` → питомец 1 | Мягкий парсинг `Long`; не дефект |

## 7. Глубина тестирования по зонам → наборы

| Зона | L0 | L1 | L2 | L3 | Security | Isolated | Nightly |
|------|----|----|----|----|----------|-----------|---------|
| Z1 Store | ✓ | ✓ (4 оп. × mt) | ✓ (~25) | ✓ | ✓ | ✓ poison | fuzz, load |
| Z2 Users | ✓ | ✓ (7 оп. × mt) | ✓ (~35) | ✓ | ✓ authn/authz/data | ✓ poison | fuzz |
| Z3 Pet | ✓ | ✓ (8 оп. × mt) | ✓ (~50) | ✓ | ✓ injection | ✓ destructive | fuzz, load |
| Z4 Contract | ✓ | ✓ (~25 cross-cutting) | — | — | ✓ headers/CORS | — | — |
| Z5 Robustness | — | ✓ (415/405/тела) | ✓ (~15) | — | — | ✓ | fuzz, load |
