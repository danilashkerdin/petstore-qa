---
id: DEF-026
title: "findByStatus without the status parameter returns 400 instead of using the declared default"
severity: minor
priority: P2
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FBS]
found_by: [TC-PET-FBS-004]
issue: 32
---

# DEF-026 · findByStatus without the status parameter returns 400 instead of using the declared default

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/findByStatus` (без `status`).

## Ожидаемое поведение
200 и питомцы со статусом `available` (контракт: `default: available`).

## Фактическое поведение
`400 'No status provided. Try again?'` (plain text).

## Влияние
Поведение расходится с задекларированным default; Swagger UI и SDK показывают параметр необязательным.

## Рекомендация
Применять default; либо убрать `default` из контракта и пометить параметр `required: true`.
