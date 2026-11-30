---
id: DEF-029
title: "Contract: createWithList declares a single User as response, implementation returns an array"
severity: minor
priority: P3
type: contract
status: open
zone: Z2
requirements: [RQ-USR-LST]
found_by: [TC-CON-010]
issue: 35
---

# DEF-029 · Contract: createWithList declares a single User as response, implementation returns an array

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z2` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/user/createWithList` со списком из двух пользователей.

## Ожидаемое поведение
Тело соответствует объявленной схеме `User` (объект).

## Фактическое поведение
Возвращается **массив** `User` (JSON) / `<users><User>…</User></users>` (XML). Поведение разумное, контракт — нет.

## Влияние
SDK из контракта ожидает объект и падает на массив.

## Рекомендация
В контракте: `schema: {type: array, items: $ref User}`.
