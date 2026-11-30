---
id: DEF-009
title: "Pet id is coerced leniently (1.5 → 1, \"7\" → 7) and silently overwrites existing pets"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-ADD, RQ-STATE-INT]
found_by: [TC-SED-001, TC-SED-002]
issue: 15
---

# DEF-009 · Pet id is coerced leniently (1.5 → 1, \"7\" → 7) and silently overwrites existing pets

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/1` → сид-питомец `Cat 1`.
2. `POST /api/v3/pet` с `{"id":1.5,"name":"FLOAT","photoUrls":[]}`.
3. `GET /api/v3/pet/1`.
4. Повторить с `"id":"7"` (строка).

## Ожидаемое поведение
`id` — `integer/int64`: нецелое или строковое значение — 400 `Input error`; существующие записи не изменяются.

## Фактическое поведение
`POST` → `200 {"id":1,"name":"FLOAT",…}`: дробная часть отброшена, **питомец 1 перезаписан**. Строка `"7"` приведена к `7` и перезаписывает питомца 7.

## Влияние
Тихая потеря данных: один запрос с «почти правильным» id уничтожает чужую запись.

## Рекомендация
Строгая десериализация (`FAIL_ON_UNKNOWN/COERCION`), 400 при потере точности.
