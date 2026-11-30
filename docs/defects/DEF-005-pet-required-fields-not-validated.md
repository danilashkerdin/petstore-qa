---
id: DEF-005
title: "Pet required fields (name, photoUrls) are not validated on add/update"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-ADD, RQ-PET-UPD]
found_by: [TC-PSN-008, TC-PSN-009, TC-PSN-011]
issue: 11
---

# DEF-005 · Pet required fields (name, photoUrls) are not validated on add/update

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet` с `{"id":<id>,"photoUrls":[]}` (без `name`).
2. `POST /api/v3/pet` с `{"id":<id>,"name":"x"}` (без `photoUrls`).
3. `PUT /api/v3/pet` существующего питомца с телом без `name`.

## Ожидаемое поведение
405 `Invalid input` (контракт): `Pet.required = [name, photoUrls]`.

## Фактическое поведение
`200` и запись сохраняется: `{"id":…,"photoUrls":[],"tags":[]}` (без `name`); ответ не проходит по схеме (`'name' is a required property`). `PUT` без `name` **стирает** имя у существующего питомца. То же через `application/x-www-form-urlencoded` (форма без `photoUrls` → питомец без `photoUrls`).

## Влияние
В каталоге появляются «сломанные» записи; ответы вне схемы ломают типизированные клиенты; обновление теряет данные.

## Рекомендация
Включить валидацию по схеме `Pet` (required) в `addPet`/`updatePet`/`updatePetWithForm`.
