---
id: DEF-006
title: "Pet.status accepts values outside the enum on add, update and form update"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-ADD, RQ-PET-UPD, RQ-PET-FRM]
found_by: [TC-PSN-010, TC-PSN-012, TC-PSN-013]
issue: 12
---

# DEF-006 · Pet.status accepts values outside the enum on add, update and form update

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet` с `"status":"bogus"`.
2. `PUT /api/v3/pet` существующего питомца с `"status":"bogus"`.
3. `POST /api/v3/pet/{id}?name=x&status=bogus`.

## Ожидаемое поведение
405 `Invalid input` / 400: `enum: [available, pending, sold]`.

## Фактическое поведение
Во всех трёх случаях `200`, значение сохраняется и возвращается в ответах (`{"status":"bogus"}`), которые не проходят по схеме. Такой питомец недоступен ни одному фильтру `findByStatus`.

## Влияние
Каталог засоряется записями вне доменной модели; ответы вне схемы.

## Рекомендация
Валидировать enum `Pet.status` на всех путях записи.
