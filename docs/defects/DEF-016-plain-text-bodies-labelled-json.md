---
id: DEF-016
title: "Plain-text bodies are served with Content-Type: application/json"
severity: major
priority: P1
type: implementation
status: open
zone: Z4
requirements: [RQ-HTTP-SEM]
found_by: [TC-CON-010, TC-CON-022]
issue: 22
---

# DEF-016 · Plain-text bodies are served with Content-Type: application/json

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/0` (404).
2. `GET /api/v3/user/logout`.
3. `GET /api/v3/user/login?username=a&password=b`.
4. `DELETE /api/v3/pet/{id}`.

## Ожидаемое поведение
Тело соответствует `Content-Type` (RFC 9110 §8.3): JSON парсится — `"Pet not found"` (строка в кавычках) или объект `{"code":404,"message":…}`; либо `Content-Type: text/plain`.

## Фактическое поведение
`Content-Type: application/json`, тело — голый текст без кавычек: `Pet not found`, `Order not found`, `User not found`, `Pet deleted`, `User logged out`, `Logged in user session: …`, `No status provided. Try again?`. JSON-парсер на таком теле падает (`json.loads('Pet not found')` → ошибка).

## Влияние
Типизированные клиенты (SDK из контракта) падают при разборе ошибок/ответов.

## Рекомендация
Сериализовать строки в JSON (`"…"`) или отдавать объект ошибки; для `login` — тело по схеме (`type: string`).
