#!/usr/bin/env bash
# PostToolUse: `ruff format` и `ruff check --fix` только для файла, который правил Claude.
# Чисто — молчит; ошибки — код 2, и Claude видит только их. Работает в Git Bash и на Linux.
set -u

root="${CLAUDE_PROJECT_DIR:-.}"
payload="$(cat)"

find_tool() {
    for candidate in "$root/.venv/Scripts/$1.exe" "$root/.venv/bin/$1"; do
        [ -x "$candidate" ] && { echo "$candidate"; return; }
    done
    command -v "$1" 2>/dev/null
}

py="$(find_tool python || find_tool python3)"
[ -z "$py" ] && exit 0
file="$(printf '%s' "$payload" | "$py" -c 'import sys, json; print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))' 2>/dev/null | tr -d '\r')"
{ [ -z "$file" ] || [ ! -f "$file" ]; } && exit 0

case "$file" in
    *.py)
        ruff="$(find_tool ruff)"
        [ -z "$ruff" ] && exit 0
        "$ruff" format --quiet "$file" >/dev/null 2>&1 || true
        out="$("$ruff" check --fix --quiet --output-format concise "$file" 2>&1)"
        if [ -n "$out" ]; then
            echo "ruff: исправь в $file:" >&2
            echo "$out" | head -n 30 >&2
            exit 2
        fi
        ;;
esac
exit 0
