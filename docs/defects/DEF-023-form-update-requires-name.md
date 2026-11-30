---
id: DEF-023
title: "updatePetWithForm requires name although both parameters are optional; 200 is not declared"
severity: minor
priority: P2
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FRM]
found_by: [TC-PET-FRM-003, TC-CON-010]
issue: 29
---

# DEF-023 · updatePetWithForm requires name although both parameters are optional; 200 is not declared

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet/{id}?status=available` (только `status`).
2. `POST /api/v3/pet/{id}?name=x&status=sold`.

## Ожидаемое поведение
Шаг 1 — 200, статус обновлён (обе параметры `required: false`). Шаг 2 — 200 объявлен в контракте (сейчас объявлен только 405).

## Фактическое поведение
Шаг 1 → `400 'No Name provided. Try again?'` (plain text). Шаг 2 → `200 Pet` — статус 200 не объявлен в контракте (дефект контракта), как и 400.

## Влияние
Частичное обновление статуса через форму невозможно; сгенерированные SDK не знают об ответе 200.

## Рекомендация
Убрать требование `name`; дополнить контракт ответами 200 (Pet) и 400.
