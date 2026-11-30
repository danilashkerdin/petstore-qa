---
id: DEF-025
title: "login X-Expires-After is not an RFC 3339 date-time"
severity: minor
priority: P2
type: implementation
status: open
zone: Z2
requirements: [RQ-USR-LOG]
found_by: [TC-CON-011]
issue: 31
---

# DEF-025 · login X-Expires-After is not an RFC 3339 date-time

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z2` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/user/login?username=a&password=b` → заголовок `X-Expires-After`.

## Ожидаемое поведение
`date-time` RFC 3339, например `Mon, 30 Nov 2026 08:14:38 GMT 2026` → `2026-11-30T08:14:38Z` (контракт: `format: date-time`).

## Фактическое поведение
`X-Expires-After: Mon Nov 30 08:14:38 GMT 2026` (формат `Date.toString()`), не парсится как ISO 8601/RFC 3339.

## Влияние
Клиенты, полагающиеся на формат из контракта, не могут спарсить дату.

## Рекомендация
Форматировать как ISO 8601 (`DateTimeFormatter.ISO_OFFSET_DATE_TIME`).
