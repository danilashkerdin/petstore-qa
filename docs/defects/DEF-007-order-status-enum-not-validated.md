---
id: DEF-007
title: "Order.status accepts values outside the enum and pollutes inventory"
severity: major
priority: P1
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-PLC, RQ-INV-GET]
found_by: [TC-PSN-007, TC-PSN-014]
issue: 13
---

# DEF-007 · Order.status accepts values outside the enum and pollutes inventory

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/store/order` с `"status":"bogus"`.
2. `GET /api/v3/store/inventory`.

## Ожидаемое поведение
Шаг 1 — 405 `Invalid input` (enum `placed|approved|delivered`). Шаг 2 — ключи inventory ⊆ enum.

## Фактическое поведение
Шаг 1 → `200`, заказ сохранён со статусом `bogus`. Шаг 2 → в inventory появляется ключ `"bogus":1`, которого нет в доменной модели; схема ответа (`additionalProperties: integer`) его допускает.

## Влияние
Отчёт инвентаря содержит бессмысленные ключи; downstream-потребители (фронты, BI) могут упасть на неизвестном статусе.

## Рекомендация
Валидировать enum `Order.status`; при агрегации игнорировать/логировать неизвестные статусы.
