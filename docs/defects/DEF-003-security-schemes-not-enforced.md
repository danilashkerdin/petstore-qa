---
id: DEF-003
title: "Declared security schemes (petstore_auth, api_key) are not enforced"
severity: critical
priority: P0
type: implementation
status: accepted-risk
zone: Z2
requirements: [RQ-SEC-AUTHZ, RQ-PET-ADD, RQ-PET-DEL, RQ-INV-GET, RQ-USR-CRT, RQ-USR-UPD, RQ-USR-DEL]
found_by: [TC-SEC-AUTHZ-001, TC-SEC-AUTHZ-002, TC-SEC-AUTHZ-003, TC-SEC-AUTHZ-004, TC-SEC-AUTHZ-005, TC-SEC-AUTHZ-006, TC-SEC-AUTHZ-007]
issue: 9
---

# DEF-003 · Declared security schemes (petstore_auth, api_key) are not enforced

**Severity:** `critical` · **Priority:** `P0` · **Type:** `implementation` · **Zone:** `Z2` · **Status:** `accepted-risk`

## Шаги воспроизведения
1. `POST /api/v3/pet` с валидным телом **без** `Authorization` (контракт требует `petstore_auth` scopes `write:pets`).
2. `GET /api/v3/store/inventory` без `api_key` и с `api_key: garbage` (контракт требует `api_key`).
3. `POST /api/v3/user` и `DELETE /api/v3/user/{name}` без сессии (описание: «This can only be done by the logged in user»).
4. Повторить `POST /pet` с `Authorization: Bearer garbage.token.here`.

## Ожидаемое поведение
401/403 для каждого запроса без действительных учётных данных.

## Фактическое поведение
Все запросы выполняются с 200 и изменяют состояние; мусорные `api_key` и Bearer-токен принимаются так же, как их отсутствие.

## Влияние
Отсутствие авторизации на всех пишущих операциях: любой клиент может создавать, изменять и удалять чужие данные.

## Рекомендация
Реализовать фильтр security по `security` операций контракта: `api_key` — проверка ключа, `petstore_auth` — проверка OAuth2 access token и scopes.

## Решение о риске
**Принят** (2026-11-30) для релизного вердикта ([01, §10](../01-test-strategy.md)): сервис — стороннее
демо-приложение, его код проекту не принадлежит. Дефект не исправлен: он воспроизводится автоматически
(кейсы с `known` остаются expected-to-fail) и отслеживается в Issue #9.
Обход — не выставлять API наружу и не считать `api_key` / `petstore_auth` защитой.
Решение снимается, когда в образе появится исправление: кейсы перестанут падать, «неожиданный проход»
потребует снять `known`, карточка переводится в `fixed`/`closed`.
