---
id: DEF-014
title: "Order.quantity accepts negative values; inventory sums overflow int32"
severity: major
priority: P2
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-PLC, RQ-INV-GET]
found_by: [TC-ORD-PLC-007]
issue: 20
---

# DEF-014 · Order.quantity accepts negative values; inventory sums overflow int32

**Severity:** `major` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/store/order` с `quantity: -5, status: placed`.
2. `GET /api/v3/store/inventory`.
3. `POST /api/v3/store/order` с `quantity: 2147483647, status: approved`, затем `GET /store/inventory`.

## Ожидаемое поведение
Шаг 1 — 4xx (`quantity` ≥ 1 — доменное правило магазина). Шаг 2 — неотрицательные значения. Шаг 3 — сумма не переполняется.

## Фактическое поведение
Шаг 1 → 200, заказ сохранён с `quantity: -5`. Шаг 2 → `placed: 95` (было 100). Шаг 3 → `approved: -2147483599` — целочисленное переполнение int32 при суммировании.

## Влияние
Отрицательный инвентарь и переполнение ломают отчётность.

## Рекомендация
Валидация `quantity >= 1`; агрегация в `long`.
