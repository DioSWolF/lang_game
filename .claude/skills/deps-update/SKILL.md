---
name: deps-update
description: Обновить зависимости по одной с тестами после каждой; мажорные версии — оценкой (FLOW-12).
disable-model-invocation: true
argument-hint: "[patch | minor | all]"
---

# Обновление зависимостей

Уровень: `$ARGUMENTS` (по умолчанию minor — без мажорных версий).

1. Устаревшие: `pip list --outdated --format=json`; сначала уязвимые (`pip-audit`).
2. По одной: обнови точную версию в `requirements*.txt` (и `constraints.txt`) → `python -m pytest -q` → зелёное —
   коммит `Зависимости: X a → b`, красное — откат и пункт в `docs/PLAN.md`.
3. Мажорные не трогай: опиши, что ломается по changelog, и объём работы — пункт в `docs/PLAN.md`.
4. Итог — таблица `пакет | было | стало | итог`.
