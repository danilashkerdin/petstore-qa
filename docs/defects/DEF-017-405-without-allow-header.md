---
id: DEF-017
title: "405 responses do not carry the Allow header"
severity: minor
priority: P2
type: implementation
status: open
zone: Z4
requirements: [RQ-HTTP-SEM]
found_by: [TC-CON-016]
issue: 23
---

# DEF-017 · 405 responses do not carry the Allow header

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `PATCH /api/v3/pet/1`.
2. `GET /api/v3/pet` (коллекция), `DELETE /api/v3/store/inventory`, `PUT /api/v3/user/login`, `POST /api/v3/user/logout`.

## Ожидаемое поведение
`405` с заголовком `Allow`, перечисляющим допустимые методы (RFC 9110 §15.4.6: MUST).

## Фактическое поведение
`405 {"code":405,"message":"HTTP 405 Method Not Allowed"}` без `Allow` на всех путях; при этом `OPTIONS` отдаёт корректный `Allow`.

## Влияние
Клиенты не могут обнаружить поддерживаемые методы; нарушение MUST RFC.

## Рекомендация
Добавлять `Allow` в ответ 405 (Jersey: `AllowFilter`/явный заголовок).
