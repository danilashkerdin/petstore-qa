---
id: DEF-035
title: "placeOrder under concurrent writes: race in the order store → sporadic 500"
severity: major
priority: P1
type: implementation
status: open
zone: Z1
requirements: [RQ-ORD-PLC, RQ-ROB-5XX]
found_by: [TC-PRF-001]
issue: 55
---

# DEF-035 · placeOrder under concurrent writes: race in the order store → sporadic 500

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. 20 параллельных `POST /api/v3/store/order` с уникальными `id`; тело
   `{"id":N,"petId":1,"quantity":1,"status":"placed","complete":false}`.
2. Повторить 10–50 раз. Автоматически: `npx playwright test --project=nightly-poison` (TC-PRF-001,
   50 раундов × 20 запросов) или профиль нагрузки `npm run load` (10 % запросов — заказы).

## Ожидаемое поведение
Все ответы `200`: тела валидны, `id` уникальны, зависимости между параллельными запросами нет.
5xx недопустим ни при какой конкурентности клиента.

## Фактическое поведение
Спорадические `500 {"code":500,"message":"There was an error processing your request…"}`; в логе
сервера при этом `java.util.ConcurrentModificationException`. Замеры на свежем контейнере:
3, 29 и 18 отказов на 200 запросов (три прогона); 20, 24 и 8 на 1000 (TC-PRF-001, три прогона); в 2-минутном профиле k6 (20 VU) —
0,03–0,1 % всех запросов. Контроль: тот же залп по `POST /pet` — 0/1000; последовательные
записи, в том числе с повторяющимся `id`, — всегда `200`.

**Наблюдение (один раз, не изолировано).** После ~1000 таких запросов на одном контейнере все
операции `/store/*` (`inventory`, `GET /store/order/{id}`, `POST /store/order`) отвечали
`500` до перезапуска (`NullPointerException` на каждом обращении, в логе —
`Null key for a Map not allowed in JSON`). В шести контрольных прогонах (3 × 200 и 3 × 1000
запросов) магазин после залпа оставался работоспособным. Требует отдельной проверки; при подтверждении severity → `critical`.

## Влияние
Клиент получает 5xx на валидный запрос при обычной параллельной записи и не знает, создан ли заказ.
Подтверждённая часть — спорадические отказы; полная неработоспособность магазина до рестарта —
пока не подтверждена.

## Рекомендация
Потокобезопасная структура для хранилища заказов (`ConcurrentHashMap`) либо синхронизация записи.
Запись питомцев тем же залпом устойчива (0/1000), но чтение списков при записи падает —
[DEF-036](DEF-036-pet-list-race-under-writes.md). Проверить тем же залпом `deleteOrder`.

## Найдено
Впервые — профильом нагрузки `load/petstore.ts` (2 отказа на 1919 запросов). Воспроизводится
в nightly: TC-PRF-001 (`known`, ожидаемо падает до исправления).
