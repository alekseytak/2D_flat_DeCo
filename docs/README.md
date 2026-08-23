# Документация проекта

Документы разделены по назначению, чтобы `raw/` не был свалкой:

- `contracts/` — публичные API и data contracts.
- `reports/` — результаты проверок, audits и preflight.
- `plans/` — архитектурные и исследовательские планы.
- `operations/` — runbooks, swarm и эксплуатационные инструкции.
- `project/` — исторические implementation trackers, metrics и карта проекта.
- `backend_api.md`, `cli_reference.md` — быстрый вход для разработчика.

`raw/` оставлен только для исходных datasets, legacy notebooks/scripts, промежуточных результатов и материалов экспериментов. Новый основной документ туда не добавляем.

## Основные точки входа

- `README.md` — запуск проекта.
- `docs/api_contracts.md` — API contract overview.
- `docs/reports/api_preflight_report.md` — последний acceptance verdict.
- `docs/operations/swarm_kilo_runbook.md` — проверенная схема Kilo/lazy swarm.
- `docs/project/REPO_STRUCTURE_FOR_LLM.md` — карта структуры для агентов.
