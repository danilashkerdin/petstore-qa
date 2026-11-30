---
id: DEF-031
title: "Contract: getInventory promises pet inventories, implementation counts order quantities"
severity: minor
priority: P3
type: contract
status: open
zone: Z1
requirements: [RQ-INV-GET]
found_by: [TC-INV-003, TC-INT-001]
issue: 37
---

# DEF-031 · Contract: getInventory promises pet inventories, implementation counts order quantities

**Severity:** `minor` · **Priority:** `P3` · **Type:** `contract` · **Zone:** `Z1` · **Status:** `open`

## Шаги воспроизведения
1. Свежий контейнер: `GET /api/v3/store/inventory` → `{placed:100, approved:50, delivered:50}` при 7 available / 2 pending / 1 sold питомцах.
2. `POST /store/order` с `quantity: 3, status: placed`, затем inventory.

## Ожидаемое поведение
Описание и поведение совпадают («Returns pet inventories by status»).

## Фактическое поведение
Inventory = `Σ quantity` **заказов** по `status` (сид 100/50/50 — quantities заказов 1–3); питомцы на него не влияют; заказ `quantity 3` → `placed: 103`. Зафиксированная трактовка I-1.

## Влияние
Потребители неверно интерпретируют цифры.

## Рекомендация
Переименовать/переописать операцию («order quantities by status») в контракте.
