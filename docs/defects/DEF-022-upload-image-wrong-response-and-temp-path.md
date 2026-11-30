---
id: DEF-022
title: "uploadImage returns Pet instead of ApiResponse and leaks a server temp path"
severity: minor
priority: P2
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-UPL, RQ-SEC-DATA]
found_by: [TC-PET-UPL-002]
issue: 28
---

# DEF-022 · uploadImage returns Pet instead of ApiResponse and leaks a server temp path

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. `POST /api/v3/pet/{id}/uploadImage` с телом `application/octet-stream`.
2. `GET /api/v3/pet/{id}`.

## Ожидаемое поведение
200 с телом `ApiResponse {code, type, message}` (контракт).

## Фактическое поведение
`200` с телом **питомца** (`Pet`), в `photoUrls` добавлен `/tmp/inflector<random>.tmp` — внутренний путь сервера; файл нигде не доступен.

## Влияние
Несоответствие схеме ломает SDK; раскрытие структуры ФС. Схема `ApiResponse` в контракте допускает любой объект, поэтому L1-валидация по схеме это не ловит — кейс TC-PET-UPL-002 проверяет форму ответа явно.

## Рекомендация
Вернуть `ApiResponse`; хранить/отдавать публичный URL, а не temp-путь.
