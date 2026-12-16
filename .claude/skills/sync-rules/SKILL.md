---
name: sync-rules
description: Сверить и раздать общие правила, стражи, агентов и навыки из project-template в проект (FMT-7).
disable-model-invocation: true
argument-hint: "[путь к проекту]"
---

# Синхронизация с шаблоном

Проект: `$ARGUMENTS` (пусто — текущий). Шаблон — `C:\MyFiles\Python_work\work_python_pipenv\project_template`
(GitHub — `project-template`).

1. `python <шаблон>/scripts/sync_template.py <проект> --check` — покажи, что изменится.
2. Правка правила, которой нет в шаблоне, — сначала перенести в шаблон (AI-20), иначе она пропадёт.
3. `python <шаблон>/scripts/sync_template.py <проект>`; новые файлы правил — строкой `@docs/rules/…` в `CLAUDE.md`.
4. Стражи, `ruff`, `check_docs` в проекте. Новые нарушения — исправить или в список долга `*_baseline.txt` с пунктом
   в `docs/PLAN.md`.
5. Коммит в проекте `Правила: синхронизировал с шаблоном` со строкой `Проверено: …`.
