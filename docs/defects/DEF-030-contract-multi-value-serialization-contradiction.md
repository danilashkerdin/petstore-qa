---
id: DEF-030
title: "Contract: descriptions promise comma-separated values, parameter serialization forbids them"
severity: minor
priority: P3
type: contract
status: open
zone: Z3
requirements: [RQ-PET-FBS, RQ-PET-FBT]
found_by: [TC-PET-FBT-007, TC-PET-FBS-006]
issue: 36
---

# DEF-030 · Contract: descriptions promise comma-separated values, parameter serialization forbids them

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/findByStatus?status=available,pending`.
2. `GET /api/v3/pet/findByTags?tags=tag1,tag2`.

## Ожидаемое поведение
Описание («Multiple status values can be provided with comma separated strings») согласовано с сериализацией.

## Фактическое поведение
Параметры объявлены `explode: true` (повторённые параметры): запятая — часть значения. `status=available,pending` → 400; `tags=tag1,tag2` → `[]`. Реализация соответствует сериализации, описание вводит в заблуждение.

## Влияние
Клиенты, следующие описанию, получают ошибки.

## Рекомендация
Поправить описание (repeated params) или `style: form, explode: false`.
