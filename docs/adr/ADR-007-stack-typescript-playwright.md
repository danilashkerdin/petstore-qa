# ADR-007: Стек — TypeScript, Playwright Test, ajv, fast-check, k6

**Статус:** принято, заменяет Python/pytest · **Дата:** 2026-11-30

## Контекст
Проект начат на Python (pytest, httpx, Schemathesis, Locust). Нужен один язык для контракта, функционала,
security, фаззинга и нагрузки, знакомый фронтенд- и Node-командам, с типизацией внутри тестов и быстрой
установкой в CI. Python-версия сохранена в ветке `archive/python-implementation` (тег `python-v1.0`).

## Решение
| Слой | Выбор | Почему не альтернатива |
|------|-------|------------------------|
| Язык | TypeScript 5.9, `strict` + `noUncheckedIndexedAccess` | Типы проверяются и внутри тестов; Python оставался бы вторым языком для UI-команды |
| Тесты | Playwright Test 1.65 | Фикстуры (в т.ч. worker-scoped), параметризация, теги, свои reporter'ы; `request` без браузера |
| HTTP | Playwright `APIRequestContext`; `node:http` для запросов без `Accept` / `Content-Type` | Playwright всегда шлёт `Accept: */*` — транспортные тесты уходят на сырой http |
| Схемы | ajv 8 + ajv-draft-04 | Валидация именно JSON-Schema из OpenAPI 3.0 (draft 4 + `$ref`), без промежуточных трансформаций |
| Спека | `@apidevtools/openapi-schemas` | Проверка целостности самого оракула |
| Фаззинг | fast-check 4 | Генераторы из схем — на том же языке ([ADR-008](ADR-008-fuzz-baseline-diff.md)) |
| Нагрузка | k6 в Docker, профиль на TypeScript (бандл esbuild) | Один язык; пороги проверяет `scripts/check-load.ts` |
| Зависимости | `package-lock.json`, `npm ci` | Воспроизводимость в CI |
| Качество | eslint (type-aware), prettier, tsc | Один стиль для всего кода |

## Последствия
+ Один язык и один линтер для тестов, скриптов, фаззера и профиля нагрузки.
+ Метаданные кейса — теги Playwright; `playwright test --list --reporter=json` кормит генератор документации.
− Playwright подмешивает заголовки и всегда отправляет `Accept: */*`: часть транспортных проверок идёт
  через `node:http`.
− Теги не типизированы: опечатка в `@R-12` ловится не компилятором, а `cases()` при сборке suite —
  поэтому `cases()` валидирует каждое значение по реестрам.
