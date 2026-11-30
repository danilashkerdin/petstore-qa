---
id: DEF-002
title: "login issues a session for any credentials, including none"
severity: critical
priority: P0
type: implementation
status: open
zone: Z2
requirements: [RQ-USR-LOG, RQ-SEC-AUTHN]
found_by: [TC-USR-LOG-002, TC-USR-LOG-003, TC-USR-LOG-004, TC-SEC-AUTHN-001, TC-SEC-AUTHN-002]
issue: 8
---

# DEF-002 · login issues a session for any credentials, including none

**Severity:** `critical` · **Priority:** `P0` · **Type:** `implementation` · **Zone:** `Z2` · **Status:** `open`

## Шаги воспроизведения
1. Создать пользователя `lu` с паролем `pw` (`POST /api/v3/user`).
2. `GET /api/v3/user/login?username=lu&password=WRONG`.
3. Повторить без параметров, с неизвестным пользователем, с SQLi-строкой в `username`.

## Ожидаемое поведение
400 `Invalid username/password supplied` (контракт `loginUser`); сессия не выдаётся.

## Фактическое поведение
Во всех случаях `200`, заголовки `X-Rate-Limit: 5000`, `X-Expires-After: …`, тело `Logged in user session: <uuid>` — сессия выдаётся без проверки учётных данных.

## Влияние
Полный обход аутентификации: любой клиент получает «сессию» для любого пользователя.

## Рекомендация
Сверять пару `username`/`password` с хранилищем; при несовпадении — 400 без заголовков сессии.
