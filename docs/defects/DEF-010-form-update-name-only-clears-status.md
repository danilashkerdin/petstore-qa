---
id: DEF-010
title: "updatePetWithForm with only name clears the pet's status"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FRM]
found_by: [TC-PET-FRM-002]
issue: 16
---

# DEF-010 · updatePetWithForm with only name clears the pet's status

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet` с `status: sold`.
2. `POST /api/v3/pet/{id}?name=n2` (только `name`).
3. `GET /api/v3/pet/{id}`.

## Ожидаемое поведение
Частичное обновление: меняется только `name`, `status` остаётся `sold` (оба параметра опциональны по контракту).

## Фактическое поведение
`status` исчезает: `{"id":…,"name":"n2","photoUrls":[…],"tags":[…]}` без `status` — питомец выпадает из всех фильтров `findByStatus`.

## Влияние
Потеря данных при частичном обновлении.

## Рекомендация
Обновлять только переданные параметры.
