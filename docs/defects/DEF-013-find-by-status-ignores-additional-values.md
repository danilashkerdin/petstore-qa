---
id: DEF-013
title: "findByStatus uses only the first status value; validation also checks only the first"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FBS]
found_by: [TC-PET-FBS-002, TC-PET-FBS-005]
issue: 19
---

# DEF-013 · findByStatus uses only the first status value; validation also checks only the first

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/findByStatus?status=pending&status=sold`.
2. `GET /api/v3/pet/findByStatus?status=available&status=zzz`.

## Ожидаемое поведение
Шаг 1 — 200 и питомцы обоих статусов (описание: «Multiple status values can be provided»). Шаг 2 — 400 (`zzz` вне enum).

## Фактическое поведение
Шаг 1 → 200, но только питомцы со статусом `pending` (первое значение); при обратном порядке — только `sold`. Шаг 2 → 200 (невалидное второе значение игнорируется), тогда как `status=zzz&status=available` → 400.

## Влияние
Задокументированная функция фильтра по нескольким статусам не работает; валидация непоследовательна.

## Рекомендация
Читать все значения `status` (`explode: true`), валидировать каждое.
