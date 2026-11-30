---
id: DEF-027
title: "Orders created without id all get id 0 and overwrite each other"
severity: minor
priority: P3
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-PLC]
found_by: [TC-ORD-PLC-012]
issue: 33
---

# DEF-027 · Orders created without id all get id 0 and overwrite each other

**Severity:** `minor` · **Priority:** `P3` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/store/order` с `{"petId":1,"quantity":1}` (без `id`).
2. Ещё раз с `{"petId":2,"quantity":5}`.
3. `GET /api/v3/store/order/0`.

## Ожидаемое поведение
Каждому заказу назначается уникальный id (`id` не обязателен по контракту); либо 400 `Invalid input`.

## Фактическое поведение
Оба заказа получают `id: 0`; второй перезаписывает первый (`GET /store/order/0` → `petId: 2, quantity: 5`).

## Влияние
Тихая потеря заказов.

## Рекомендация
Генерировать id (например `max+1`); не использовать 0.
