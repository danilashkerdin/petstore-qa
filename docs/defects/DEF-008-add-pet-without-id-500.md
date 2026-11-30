---
id: DEF-008
title: "addPet/updatePet with id omitted or null answers 500"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-ADD, RQ-PET-UPD, RQ-ROB-5XX]
found_by: [TC-PET-ADD-008, TC-PET-UPD-007]
issue: 14
---

# DEF-008 · addPet/updatePet with id omitted or null answers 500

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet` с `{"name":"n","photoUrls":["u"]}` (без `id`).
2. То же с `"id": null`.
3. `PUT /api/v3/pet` с телом без `id`.

## Ожидаемое поведение
`id` не входит в `Pet.required`: `POST` — 200 с назначенным id (или 400 с понятной ошибкой), `PUT` — 400; никакой валидный по контракту вход не даёт 5xx (RFC 9110 §15.6.1).

## Фактическое поведение
`500 {"code":500,"message":"There was an error processing your request. It has been logged (ID: …)"}` во всех трёх случаях (NPE на `pet.getId()`).

## Влияние
Клиент, который не передаёт id (стандартная практика для создания), получает внутреннюю ошибку.

## Рекомендация
Назначать id при отсутствии; для `PUT` возвращать 400 `Invalid ID supplied`.
