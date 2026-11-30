---
id: DEF-024
title: "findByTags with several tags returns duplicate pets"
severity: minor
priority: P2
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FBT]
found_by: [TC-PET-FBT-003]
issue: 30
---

# DEF-024 · findByTags with several tags returns duplicate pets

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/findByTags?tags=tag1&tags=tag2` на свежем контейнере.

## Ожидаемое поведение
Объединение результатов без повторов: сид даёт `{1, 2, 4, 5, 7, 8}`.

## Фактическое поведение
`[1, 1, 2, 4, 4, 5, 7, 7, 8]` — питомцы с несколькими тегами повторяются по разу на каждый тег.

## Влияние
Дубли в выдаче ломают пагинацию/подсчёт на клиенте.

## Рекомендация
Дедуплицировать по `id`.
