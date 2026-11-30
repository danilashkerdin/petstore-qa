---
id: DEF-015
title: "User password is returned in clear text in all user responses"
severity: major
priority: P1
type: contract
status: open
zone: Z2
requirements: [RQ-SEC-DATA, RQ-USR-GET, RQ-USR-CRT, RQ-USR-UPD, RQ-USR-LST]
found_by: [TC-USR-CRT-008, TC-USR-GET-004, TC-USR-UPD-007, TC-USR-LST-005]
issue: 21
---

# DEF-015 · User password is returned in clear text in all user responses

**Severity:** `major` · **Priority:** `P1` · **Type:** `contract` · **Zone:** `Z2` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/user` с `password`.
2. `GET /api/v3/user/{username}`.

## Ожидаемое поведение
Пароль — `writeOnly` в схеме `User` и не появляется в ответах.

## Фактическое поведение
Пароль возвращается открытым текстом в `createUser`, `updateUser`, `createUsersWithListInput` и `GET /user/{username}`: `{…"password":"…"}`. Контракт включает `password` в схему ответа без `writeOnly: true` — дефект и контракта, и реализации.

## Влияние
Раскрытие учётных данных любому читателю профиля.

## Рекомендация
В контракте пометить `password: writeOnly`; в реализации исключить поле из сериализации ответов.
