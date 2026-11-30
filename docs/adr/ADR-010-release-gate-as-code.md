# ADR-010: Release gate как код

**Статус:** принято · **Дата:** 2026-11-30

## Контекст
Критерии выхода из стратегии (нет открытых P0, гейт зелёный, покрытие 19/19, docs-check, mutation score)
существовали только как текст. Текст не блокирует и не сообщает.

## Решение
`scripts/release-gate.ts` считает критерии из артефактов (JSON-отчёт Playwright для гейта, `api-coverage.json`, `mutation.json`,
карточки дефектов; опционально сводка нагрузки k6) и выдаёт вердикт PASS/FAIL с таблицей.
Job `release-gate` в CI пишет таблицу в Step Summary и публикует shields-endpoint `release-gate.json` на
GitHub Pages — README показывает живой бейдж. `--strict` (локально, `make release-gate`) возвращает exit 1 на FAIL.

```mermaid
flowchart LR
    A["gate.json<br/>гейт"] --> G["release-gate.ts"]
    B["api-coverage.json"] --> G
    C["mutation.json"] --> G
    D["карточки DEF-…<br/>P0: риск принят?"] --> G
    E["docs:check"] --> G
    F["load-summary.json<br/>nightly, опционально"] -.-> G
    G --> R["release-gate.md<br/>таблица в Step Summary"]
    G --> BD["badge.json → Pages<br/>живой бейдж в README"]
```

## Последствия
+ Вердикт нельзя «забыть обновить»: он пересчитывается на каждый прогон.
+ Бейдж красный, пока есть непринятые P0, — это утверждение о сервисе, а не о тестах. `accepted-risk`
  в карточке (с записью решения) делает его зелёным осознанно: так сделано для DEF-001…004 — сервис
  сторонний, риск принят 2026-11-30, тесты и Issues остаются.
− CI остаётся зелёным при FAIL-вердикте (job без `--strict`): иначе каждый PR был бы красным из-за чужих дефектов.
