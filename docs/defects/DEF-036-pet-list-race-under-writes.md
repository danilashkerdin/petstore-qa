---
id: DEF-036
title: "Pet list operations under concurrent writes: ConcurrentModificationException → sporadic 500 on reads"
severity: major
priority: P1
type: implementation
status: open
zone: Z3
requirements: [RQ-PET-FBS, RQ-PET-FBT, RQ-ROB-5XX]
found_by: [TC-PRF-002]
issue: 56
---

# DEF-036 · Pet list operations under concurrent writes: ConcurrentModificationException → sporadic 500 on reads

**Severity:** `major` · **Priority:** `P1` · **Type:** `implementation` · **Zone:** `Z3` · **Status:** `open`

## Шаги воспроизведения
1. В одном раунде — 15 параллельных `GET /api/v3/pet/findByStatus?status=available` (или
   `GET /api/v3/pet/findByTags?tags=tag1`) и 5 параллельных `POST /api/v3/pet` с уникальными `id`.
2. Повторить 50–100 раз. Автоматически: `npx playwright test --project=nightly-poison` (TC-PRF-002,
   100 раундов, читатели распределены между обеими операциями).

## Ожидаемое поведение
Все ответы `200`: чтение списка не зависит от того, какие записи выполняются в этот момент.
5xx недопустим ни при какой конкурентности клиента.

## Фактическое поведение
Чтение списка спорадически отвечает `500 {"code":500,"message":"There was an error processing your request…"}`;
в логе сервера на каждый отказ — `java.util.ConcurrentModificationException` (итерация по хранилищу
питомцев во время записи). Замеры на свежем контейнере:

| Сценарий | Отказы чтения | Отказы записи |
|----------|---------------|---------------|
| `findByStatus` + `addPet`, 15 + 5 в раунде, 100 раундов | 9 / 1500 | 0 / 500 |
| `findByTags` + `addPet`, 15 + 5 в раунде, 50 раундов | 34 / 750 | 0 / 250 |
| контроль: `findByTags` без записей, 15 читателей, 50 раундов | 0 / 750 | — |

Сам тест TC-PRF-002 (100 раундов, читатели поровну между операциями, три прогона на свежем контейнере):
`findByStatus` — 14–15 отказов на 800, `findByTags` — 11–19 на 700, запись — 0 на 500.
В 2-минутном профиле k6 (20 VU, микс 70/15/10/5) — 3 отказа `GET /pet/findByStatus` на ~1170 вызовов.
Хранилище питомцев после залпов работоспособно. Записи отказывают редко и только при параллельном
чтении: 0/500 и 0/1500 в большинстве прогонов, 3/1500 — в одном прогоне с 300 раундами; без читателей —
0/1000 (контроль DEF-035).

## Влияние
Каталог (`findByStatus`) и поиск по тегам — основные операции чтения — отвечают 5xx всякий раз, когда
совпадают с чужой записью: у клиента нет способа получить список, не повторив запрос.

## Рекомендация
Потокобезопасное хранилище (`ConcurrentHashMap`) либо итерация по снимку (копии) коллекции.
Тот же класс проблемы, что DEF-035 в магазине заказов; проверить `updatePet`/`deletePet` при чтении.

## Найдено
Впервые — профильом нагрузки `load/petstore.ts` (3 отказа `findByStatus` за ночной прогон).
Воспроизводится в nightly: TC-PRF-002 (`known`, ожидаемо падает до исправления).
