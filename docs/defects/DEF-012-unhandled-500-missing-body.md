---
id: DEF-012
title: "Unhandled 500 on missing/null body and on form content type for user endpoints"
severity: major
priority: P1
type: implementation
status: open
zone: Z5
requirements: [RQ-ROB-5XX, RQ-USR-CRT, RQ-USR-UPD, RQ-USR-LST, RQ-ORD-PLC, RQ-PET-UPL]
found_by: [TC-CON-012, TC-CON-013, TC-CON-014, TC-ORD-PLC-011, TC-PET-UPL-005]
issue: 18
---

# DEF-012 · Unhandled 500 on missing/null body and on form content type for user endpoints

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z5` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/user` без тела (и с телом `null`).
2. `POST /api/v3/user` с `Content-Type: application/x-www-form-urlencoded` (объявлен в контракте).
3. `PUT /api/v3/user/{name}` без тела и с формой.
4. `POST /api/v3/user/createWithList` без тела.
5. `POST /api/v3/store/order` без тела; с формой **без** поля `complete`.
6. `POST /api/v3/pet/{id}/uploadImage` без тела (с `Content-Type: application/octet-stream`).

## Ожидаемое поведение
4xx с понятной ошибкой (`Invalid input` / 400); объявленные контрактом media types работают.

## Фактическое поведение
Все сценарии → `500 There was an error processing your request…` (NPE). При этом `POST /pet` с `null`-телом корректно даёт 400 — обработка непоследовательна.

## Влияние
Ошибки клиента превращаются во внутренние ошибки сервера; form-клиенты (`curl -d`) не могут пользоваться user-API.

## Рекомендация
Обрабатывать `null`-тело (400) и `application/x-www-form-urlencoded` для user-эндпоинтов; для form-заказа — `complete` по умолчанию `false`.
