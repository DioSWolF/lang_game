#!/usr/bin/env bash
# Stop-хук: ход агента не заканчивается, пока изменённые Python-файлы — и незакоммиченные, и в ещё не отправленных
# коммитах ветки — не проходят `ruff check`. Дёшево: только изменённое, без тестов (тесты — по FLOW-5).
# Повтор после блокировки (stop_hook_active) пропускается: агент уже получил ошибки, второй раз не зацикливаем.
set -uo pipefail

payload="$(cat)"
case "$payload" in
    *'"stop_hook_active":true'* | *'"stop_hook_active": true'*) exit 0 ;;
esac

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
command -v ruff >/dev/null 2>&1 || exit 0

# Закоммиченное за ход тоже: от ветки на сервере, у ветки без неё — от точки ответвления от dev.
base_commit="$(git rev-parse -q --verify '@{upstream}' 2>/dev/null \
    || git merge-base HEAD "$(git rev-parse -q --verify dev || echo HEAD)" 2>/dev/null || git rev-parse HEAD)"
mapfile -t changed_files < <(
    { git diff --name-only --diff-filter=ACMR "$base_commit" -- '*.py' 2>/dev/null; git ls-files --others --exclude-standard -- '*.py'; } \
        | sort -u | while IFS= read -r path; do [ -f "$path" ] && printf '%s\n' "$path"; done
)
[ "${#changed_files[@]}" -eq 0 ] && exit 0

if ! ruff_output="$(ruff check --quiet "${changed_files[@]}" 2>&1)"; then
    printf 'ruff check не прошёл по изменённым файлам — исправь до конца хода:\n%s\n' "$ruff_output" >&2
    exit 2
fi
exit 0
