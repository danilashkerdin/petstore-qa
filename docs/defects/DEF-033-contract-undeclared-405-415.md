---
id: DEF-033
title: "Contract: no operation declares 405 for unsupported methods or 415 for unsupported media types"
severity: minor
priority: P3
type: contract
status: open
zone: Z4
requirements: [RQ-HTTP-SEM]
found_by: [TC-CON-015, TC-CON-016]
issue: 39
---

# DEF-033 · Contract: no operation declares 405 for unsupported methods or 415 for unsupported media types

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `PATCH /api/v3/pet/1`.
2. `POST /api/v3/pet` с `Content-Type: text/plain`.

## Ожидаемое поведение
Статусы 405/415 объявлены для операций (SDK знают, как их обрабатывать).

## Фактическое поведение
Сервис корректно отдаёт 405/415 (RFC 9110), но в контракте этих кодов нет ни у одной операции.

## Влияние
Клиенты обрабатывают 405/415 как неожиданные ошибки.

## Рекомендация
Добавить глобально документированные ответы 405 и 415 (через `components/responses`).
