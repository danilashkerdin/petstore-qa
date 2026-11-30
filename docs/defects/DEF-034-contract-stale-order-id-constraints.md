---
id: DEF-034
title: "Contract: order descriptions contain stale constraints on ids that the implementation does not have"
severity: minor
priority: P3
type: contract
status: open
zone: Z1
requirements: [RQ-ORD-GET, RQ-ORD-DEL]
found_by: [TC-ORD-GET-002, TC-ORD-DEL-001]
issue: 40
---

# DEF-034 · Contract: order descriptions contain stale constraints on ids that the implementation does not have

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/store/order/11` (описание: «For valid response try integer IDs with value <= 5 or > 10. Other values will generate exceptions»).
2. `DELETE /api/v3/store/order/<id > 1000>` (описание: «Anything above 1000 … will generate API errors»).

## Ожидаемое поведение
Описания соответствуют поведению.

## Фактическое поведение
`GET /store/order/11` → обычный 404 `Order not found`; заказы с id > 1000 удаляются с 200 (TC-ORD-DEL-001 использует id ~10¹²). Никаких «exceptions»/«API errors» нет.

## Влияние
Вводит в заблуждение тестировщиков и клиентов.

## Рекомендация
Удалить устаревшие ограничения из описаний.
