---
id: DEF-032
title: "Contract: DELETE operations and updatePetWithForm declare no success response; logout declares no body"
severity: minor
priority: P3
type: contract
status: open
zone: Z4
requirements: [RQ-ORD-DEL, RQ-USR-DEL, RQ-PET-DEL, RQ-PET-FRM, RQ-USR-LGO]
found_by: [TC-CON-010]
issue: 38
---

# DEF-032 · Contract: DELETE operations and updatePetWithForm declare no success response; logout declares no body

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z4` · **Status:** `open`

## Шаги воспроизведения
1. `DELETE /api/v3/store/order/{id}` существующего заказа.
2. `DELETE /api/v3/user/{name}`, `DELETE /api/v3/pet/{id}`, `POST /api/v3/pet/{id}?name=x`, `GET /api/v3/user/logout`.

## Ожидаемое поведение
Успешные ответы объявлены (200/204) с телом, если оно есть.

## Фактическое поведение
Реализация отвечает 200 (с пустым телом или текстом), контракт объявляет только ошибки (400/404/405). У `logout` объявлен ответ без `content`, фактически — текст.

## Влияние
Сгенерированные SDK обрабатывают успех как «неизвестный ответ».

## Рекомендация
Дополнить контракт ответами 200 (и 404 для `deletePet`).
