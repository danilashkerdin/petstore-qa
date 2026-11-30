---
id: DEF-020
title: "No security headers on API responses and Swagger UI"
severity: minor
priority: P2
type: implementation
status: open
zone: Z4
requirements: [RQ-SEC-HDR]
found_by: [TC-SEC-HDR-001, TC-SEC-HDR-002]
issue: 26
---

# DEF-020 · No security headers on API responses and Swagger UI

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/1` → посмотреть заголовки.
2. `GET /` (Swagger UI) → посмотреть заголовки.

## Ожидаемое поведение
`X-Content-Type-Options: nosniff`; для HTML — `X-Frame-Options: DENY` (или CSP `frame-ancestors`), `Content-Security-Policy`.

## Фактическое поведение
Ни одного из перечисленных заголовков ни на API, ни на Swagger UI (`text/html`).

## Влияние
MIME-sniffing и clickjacking UI (где вводят `api_key`).

## Рекомендация
Добавить заголовки на уровне Jetty/фильтра.
