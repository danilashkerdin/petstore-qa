---
id: DEF-011
title: "DELETE of a non-existent pet/order/user returns 200"
severity: major
priority: P1
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-DEL, RQ-USR-DEL, RQ-PET-DEL]
found_by: [TC-PET-DEL-002, TC-ORD-DEL-002, TC-USR-DEL-002]
issue: 17
---

# DEF-011 · DELETE of a non-existent pet/order/user returns 200

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. `DELETE /api/v3/store/order/990000000001` (несуществующий id).
2. `DELETE /api/v3/user/no_such_user_zzz`.
3. `DELETE /api/v3/pet/990000000001`.

## Ожидаемое поведение
404 (контракт для order/user: `404 Order not found` / `404 User not found`; для pet — по аналогии и RFC 9110 §15.5.5).

## Фактическое поведение
`200` с пустым телом (order, user) или `Pet deleted` (pet) — как при реальном удалении.

## Влияние
Клиент не может отличить «удалено» от «не существовало»; ломается идемпотентная логика и аудит.

## Рекомендация
Возвращать 404, когда запись отсутствовала.
