---
id: DEF-001
title: "User store is permanently broken by a user without username"
severity: blocker
priority: P0
type: implementation
status: accepted-risk
zone: Z2
requirements: [RQ-USR-CRT, RQ-USR-LST, RQ-USR-UPD, RQ-STATE-INT]
found_by: [TC-PSN-001, TC-PSN-002, TC-PSN-003, TC-PSN-004, TC-PSN-005]
issue: 7
---

# DEF-001 · User store is permanently broken by a user without username

**Severity:** `blocker` · **Priority:** `P0` · **Type:** `implementation` · **Zone:** `Z2` · **Status:** `accepted-risk`

## Шаги воспроизведения
1. `POST /api/v3/user` с телом `{}` (без `username`).
2. `GET /api/v3/user/anyone`.

## Ожидаемое поведение
Шаг 1 — 4xx: пользователь без `username` не может быть адресован, хранилище не должно принимать запись. Шаг 2 — 404 `User not found`: подсистема пользователей продолжает работать.

## Фактическое поведение
Шаг 1 → `200 {"id":0,"userStatus":0}`. Шаг 2 → `500 {"code":500,"message":"There was an error processing your request. It has been logged (ID: …)"}` — и так **все** операции `/user/*` (`getUserByName`, `createUser`, `createUsersWithListInput`) до перезапуска контейнера; `login`/`logout` работают (не трогают хранилище). Удалить «сломанную» запись через API нельзя: `DELETE /user/` → 405.

Тот же эффект дают `createWithList` с элементом без `username`, `PUT /user/{name}` с телом без `username` и `username: null`.

## Влияние
Один запрос любого анонимного клиента выводит из строя управление пользователями для всех клиентов; восстановление — только рестарт с потерей всех данных.

## Рекомендация
Считать `username` обязательным (400 при отсутствии/null); не класть в `Map` записи с null-ключом; возвращать 404, а не 500, при отсутствии ключа.

## Решение о риске
**Принят** (2026-11-30) для релизного вердикта ([01, §10](../01-test-strategy.md)): сервис — стороннее
демо-приложение, его код проекту не принадлежит. Дефект не исправлен: он воспроизводится автоматически
(кейсы с `known` остаются expected-to-fail) и отслеживается в Issue #7.
Обход для эксплуатирующих — перезапуск контейнера (единственное восстановление хранилища).
Решение снимается, когда в образе появится исправление: кейсы перестанут падать, «неожиданный проход»
потребует снять `known`, карточка переводится в `fixed`/`closed`.
