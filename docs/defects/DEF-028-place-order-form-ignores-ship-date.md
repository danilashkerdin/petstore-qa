---
id: DEF-028
title: "placeOrder via form ignores the supplied shipDate"
severity: minor
priority: P3
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-PLC]
found_by: [TC-ORD-PLC-012]
issue: 34
---

# DEF-028 · placeOrder via form ignores the supplied shipDate

**Severity:** `minor` · **Priority:** `P3` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/store/order` с формой `id, petId, quantity, complete=true, shipDate=2026-05-05T10:00:00.000Z, status=placed`.
2. `GET /api/v3/store/order/{id}`.

## Ожидаемое поведение
`shipDate` — переданное значение (как для JSON/XML тела).

## Фактическое поведение
`shipDate` — текущее время сервера (`2026-11-30T07:18:55.115+00:00`); переданное значение молча отброшено.

## Влияние
Клиент теряет контроль над датой отгрузки без ошибки.

## Рекомендация
Парсить `shipDate` из формы; при ошибке парсинга — 400.
