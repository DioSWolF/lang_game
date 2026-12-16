---
name: perf-audit
description: Аудит производительности — запрос на строку, медленные запросы, память, горячие места. Находки — в docs/REFACTORING.md.
disable-model-invocation: true
argument-hint: "[модуль | адрес | команда]"
---

# Аудит производительности

Фокус: `$ARGUMENTS`. Код не правь.

1. ORM: связь в цикле без `select_related`/`prefetch_related`, `.count()` в цикле, `save()` в цикле вместо `bulk_*`,
   индексы под частые `filter`/`order_by`, `annotate(Count)` по всем колонкам (DATA-5…DATA-8, DATA-18). Тестом —
   `CaptureQueriesContext` на двух размерах выборки.
2. Объёмы: чтение без предела, большой файл целиком вместо потока, повторный разбор, синхронные HTTP в цикле.
3. Память: растущие кэши и списки, незакрытые ресурсы; `python -X tracemalloc` на типичном сценарии.
4. Горячие места: `python -m cProfile -s cumtime … | head -40` или `py-spy`.
5. Находки — в `docs/REFACTORING.md` (`# | Импакт | Файл:строка | Проблема | Фикс | Выигрыш`), коммит. В чат — топ-5.
