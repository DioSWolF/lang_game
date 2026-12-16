#!/usr/bin/env bash
# SessionStart: в облачной сессии ставит зависимости проекта; везде — ветка и изменённые файлы коротко.
set -u
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ] && [ ! -f .venv/.installed ]; then
    if [ -f requirements-dev.txt ]; then
        python -m venv .venv >/dev/null 2>&1 && .venv/bin/pip install -q -r requirements-dev.txt >/dev/null 2>&1 \
            && touch .venv/.installed
    elif [ -f poetry.lock ] && command -v poetry >/dev/null 2>&1; then
        poetry config virtualenvs.in-project true >/dev/null 2>&1
        poetry install --no-interaction -q >/dev/null 2>&1 && touch .venv/.installed
    fi
fi

echo "ветка: $(git branch --show-current 2>/dev/null)"
git status --short 2>/dev/null | head -n 10
exit 0
