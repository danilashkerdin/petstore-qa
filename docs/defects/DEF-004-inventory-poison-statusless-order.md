---
id: DEF-004
title: "An order without status makes GET /store/inventory return 500 for everyone"
severity: critical
priority: P0
type: implementation
status: accepted-risk
zone: Z1
requirements: [RQ-INV-GET, RQ-ORD-PLC, RQ-STATE-INT]
found_by: [TC-PSN-006]
issue: 10
---

# DEF-004 · An order without status makes GET /store/inventory return 500 for everyone

**Severity:** `critical` · **Priority:** `P0` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `accepted-risk`

## Шаги воспроизведения
1. `POST /api/v3/store/order` с телом `{"petId":1,"quantity":1}` (без `status`; поле опционально по контракту).
2. `GET /api/v3/store/inventory`.

## Ожидаемое поведение
Шаг 1 — 200 (поле опционально) либо 4xx с понятной ошибкой. Шаг 2 — 200 с картой статус → количество.

## Фактическое поведение
Шаг 1 → `200 {"id":0,"petId":1,"quantity":1,"complete":false}`. Шаг 2 → `500` для всех клиентов, пока заказ не удалён. Восстановление: `DELETE /store/order/0` → inventory снова 200 (заказ с явным `id` — по этому `id`).

## Влияние
Ключевая операция магазина (инвентарь) отказывает всем после одного валидного по контракту запроса.

## Рекомендация
Либо требовать `status` (400 при отсутствии), либо обрабатывать `null`-ключ при агрегации `Σ quantity по status`.

## Решение о риске
**Принят** (2026-11-30) для релизного вердикта ([01, §10](../01-test-strategy.md)): сервис — стороннее
демо-приложение, его код проекту не принадлежит. Дефект не исправлен: он воспроизводится автоматически
(кейсы с `known` остаются expected-to-fail) и отслеживается в Issue #10.
Обход — клиенты всегда передают `status`; восстановление — перезапуск контейнера.
Решение снимается, когда в образе появится исправление: кейсы перестанут падать, «неожиданный проход»
потребует снять `known`, карточка переводится в `fixed`/`closed`.
