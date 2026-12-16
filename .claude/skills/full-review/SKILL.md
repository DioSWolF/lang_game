---
name: full-review
description: Полное ревью проекта или diff — архитектура, качество, баги, безопасность — по правилам docs/rules. Находки — в docs/BUGS.md и docs/REFACTORING.md.
disable-model-invocation: true
argument-hint: "[diff | путь | пусто = весь проект]"
---

# Полное ревью

Область: `$ARGUMENTS` (пусто — весь проект; `diff` — изменения относительно рабочей ветки). Код не правь.

1. Сканеры, вывод — до сути: `ruff check . --output-format concise | head -100`, `mypy | tail -40`,
   `python -m pytest -q -x 2>&1 | tail -20`, `python scripts/check_docs.py`; если установлены — `radon cc -s -n C .`,
   `vulture . --min-confidence 80`.
2. Пройди правила `docs/rules/` по списку целиком: ARCH, FACT, CODE, NAME, ERR, DATA, TASK, SEC, SET, LANG, UI, TEST,
   OPS, LLM. Большие куски — агентом `reviewer` (AI-18).
3. Отсей ложные срабатывания: в отчёт — только то, что стоит чинить.
4. Баги — разделом сверху в `docs/BUGS.md` (номера `Р<круг>-N`); архитектура, качество, тесты, документация —
   `docs/REFACTORING.md`; полный текст — `docs/archive/REVIEW-ГГГГ-ММ-ДД.md`. Коммит `Ревью: …` (AI-13).
5. В чат — оценка, число находок по важности и топ-5. Предложи `/fix-findings`.
