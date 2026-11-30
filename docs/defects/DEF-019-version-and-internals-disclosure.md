---
id: DEF-019
title: "Server/framework versions and Java class names are disclosed"
severity: minor
priority: P2
type: implementation
status: open
zone: Z4
requirements: [RQ-SEC-DATA]
found_by: [TC-SEC-DISC-001, TC-SEC-DISC-002, TC-SEC-DISC-003]
issue: 25
---

# DEF-019 · Server/framework versions and Java class names are disclosed

**Severity:** `minor` · **Priority:** `P2` · **Type:** `implementation` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `GET /api/v3/pet/1` → заголовок `Server`.
2. `OPTIONS /api/v3/pet/1` → WADL.
3. `GET /api/v3/pet/abc` → текст ошибки.
4. `POST /api/v3/pet` без `Content-Type`.

## Ожидаемое поведение
Нет версий сервера/фреймворка и внутренних имён классов в ответах.

## Фактическое поведение
`Server: Jetty(9.4.9.v20180320)` в каждом ответе; WADL содержит `jersey:generatedBy="Jersey: 2.26 2017-09-05 11:50:34"`; ошибки: `couldn't convert \`abc\` to type \`class java.lang.Long\``, `unable to convert input to io.swagger.petstore.model.Pet`, `The input body \`class RequestBody { description: …` (полный дамп объекта).

## Влияние
Упрощает подбор эксплойтов для известных EOL-версий (Jetty 2018, Jersey 2017).

## Рекомендация
Убрать `Server` (`jetty.httpConfig.sendServerVersion=false`), отключить WADL/`OPTIONS` для внешних, вернуть пользовательские сообщения об ошибках.
