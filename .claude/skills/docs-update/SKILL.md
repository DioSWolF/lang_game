---
name: docs-update
description: Привести документацию к коду — карта, PLAN, ARCHITECTURE, PROJECT_OVERVIEW, COMMANDS, worklog, архив закрытого.
disable-model-invocation: true
argument-hint: "[all | overview | architecture | commands | archive]"
---

# Документация

Режим: `$ARGUMENTS` (пусто — all). Правила — `docs/rules/15_TEXTS.md`, `docs/rules/16_DOCS.md`.

1. Сверь с кодом, не выдумывай: что система умеет — `PROJECT_OVERVIEW.md`, устройство и слои — `ARCHITECTURE.md` и
   таблицы `CLAUDE.md`, команды — `COMMANDS.md`, переменные окружения — `.env.example` (имена без значений).
2. Закрытое из `PLAN.md`, `BUGS.md`, `REFACTORING.md`, `QUESTIONS.md` — в `docs/archive/` с прежним номером (DOC-4);
   worklog прошлых недель — в `archive/worklog-ГГГГ-ММ.md` (DOC-9).
3. `python scripts/check_docs.py` — без ошибок. Коммит `Документы: …`.
