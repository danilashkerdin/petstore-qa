---
id: DEF-021
title: "CORS allows any origin with api_key/Authorization headers"
severity: minor
priority: P2
type: implementation
status: open
zone: Z4
requirements: [RQ-SEC-HDR]
found_by: [TC-SEC-HDR-003]
issue: 27
---

# DEF-021 · CORS allows any origin with api_key/Authorization headers

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `OPTIONS /api/v3/pet/1` с `Origin: https://evil.example`, `Access-Control-Request-Method: DELETE`, `Access-Control-Request-Headers: api_key`.
2. `GET /api/v3/pet/1` с `Origin: null`.

## Ожидаемое поведение
`Access-Control-Allow-Origin` — белый список доверенных origins (без `*` при разрешённых credential-заголовках).

## Фактическое поведение
`Access-Control-Allow-Origin: *` для любого origin (включая `null`), `Access-Control-Allow-Methods: GET, POST, DELETE, PUT`, `Access-Control-Allow-Headers: Content-Type, api_key, Authorization` — предзапрос проходит успешно.

## Влияние
Любой сайт в браузере жертвы может выполнять пишущие запросы с её `api_key`.

## Рекомендация
Ограничить origins; не разрешать `Authorization`/`api_key` для `*`.
