---
id: DEF-018
title: "Plain-text messages served as application/xml are not well-formed XML"
severity: minor
priority: P2
type: implementation
status: open
zone: Z4
requirements: [RQ-HTTP-SEM]
found_by: [TC-CON-010, TC-CON-023]
issue: 24
---

# DEF-018 · Plain-text messages served as application/xml are not well-formed XML

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/0` с `Accept: application/xml`.
2. `GET /api/v3/user/logout` с `Accept: application/xml`.
3. `GET /api/v3/user/login?…` с `Accept: application/xml`.

## Ожидаемое поведение
Well-formed XML (корневой элемент), т.к. `Content-Type: application/xml`.

## Фактическое поведение
Тело `Pet not found` / `User logged out` / `Logged in user session: …` без корневого элемента — XML-парсер падает (`ParseError: syntax error`). Ошибки `<ApiError>` при этом корректны.

## Влияние
XML-клиенты не могут разобрать 404 и ответы `login`/`logout`.

## Рекомендация
Оборачивать текстовые сообщения в корневой элемент (например `<message>`).
