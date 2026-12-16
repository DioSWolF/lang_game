"""Раздача общих правил и стражей из шаблона в проект (FMT-7, GUARD-7).

Общее (правила, профили, стражи, хуки) перезаписывается; проектное (``CLAUDE.md``, ``guard_config.py``,
базовые списки, ``REVIEW.md``, документы) создаётся только если его нет. Словарь глаголов объединяется.
Запуск: ``python scripts/sync_template.py <путь к проекту> [--check]``; ``--check`` только показывает разницу.
"""

import argparse
import shutil
import sys
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
SHARED_GLOB_LIST = [
    "docs/rules/*.md",
    "docs/profiles/*.md",
    "tests/guards/*.py",
    "scripts/check_docs.py",
    "scripts/sync_template.py",
    "scripts/git-hooks/*",
    ".claude/hooks/*",
    ".claude/agents/*.md",
    ".claude/skills/*/SKILL.md",
]
# Проектное: из шаблона — только заготовка, если файла ещё нет.
SEED_PATH_LIST = [
    "CLAUDE.md",
    "AGENTS.md",
    "REVIEW.md",
    ".claude/settings.json",
    ".editorconfig",
    "tests/__init__.py",
    "tests/guards/guard_config.py",
    "tests/guards/naming_baseline.txt",
    "tests/guards/code_size_baseline.txt",
    "scripts/__init__.py",
    "docs/README.md",
    "docs/spec.md",
    "docs/ARCHITECTURE.md",
    "docs/PLAN.md",
    "docs/GUARDS.md",
    "docs/COMMANDS.md",
    "docs/worklog.md",
    "docs/decisions/ADR-000-template.md",
]
PROJECT_OWNED_PATH_SET = frozenset({"tests/guards/guard_config.py"})
VERBS_PATH = "tests/guards/naming_verbs.txt"


def collect_shared_paths() -> list[str]:
    path_set = {
        path.relative_to(TEMPLATE_ROOT).as_posix()
        for pattern in SHARED_GLOB_LIST
        for path in TEMPLATE_ROOT.glob(pattern)
        if path.is_file() and "__pycache__" not in path.parts
    }
    return sorted(path_set - PROJECT_OWNED_PATH_SET)


def is_same_file(source: Path, target: Path) -> bool:
    return target.exists() and source.read_bytes() == target.read_bytes()


def copy_template_file(relative: str, project_root: Path, is_check: bool) -> str:
    """Копирует файл шаблона в проект; возвращает строку отчёта или пусто, если файл уже такой же."""
    source, target = TEMPLATE_ROOT / relative, project_root / relative
    if is_same_file(source, target):
        return ""
    action_text = "обновить" if target.exists() else "создать"
    if not is_check:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return f"{action_text}: {relative}"


def merge_verb_files(project_root: Path, is_check: bool) -> str:
    """Глаголы шаблона и проекта вместе: проект мог дописать свои (NAME-4)."""
    template_text = (TEMPLATE_ROOT / VERBS_PATH).read_text(encoding="utf-8")
    target = project_root / VERBS_PATH
    project_text = target.read_text(encoding="utf-8") if target.exists() else ""
    header_line, *template_verb_list = template_text.splitlines()
    verb_set = {line for line in [*template_verb_list, *project_text.splitlines()] if line and not line.startswith("#")}
    merged_text = "\n".join([header_line, *sorted(verb_set)]) + "\n"
    if merged_text == project_text:
        return ""
    if not is_check:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(merged_text, encoding="utf-8")
    return f"объединить: {VERBS_PATH}"


def run_sync(project_root: Path, is_check: bool) -> list[str]:
    report_list = [copy_template_file(relative, project_root, is_check) for relative in collect_shared_paths()]
    report_list += [
        copy_template_file(relative, project_root, is_check)
        for relative in SEED_PATH_LIST
        if not (project_root / relative).exists()
    ]
    report_list.append(merge_verb_files(project_root, is_check))
    return [line for line in report_list if line]


def parse_arguments(argument_list: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Раздать общие правила и стражи шаблона в проект.")
    parser.add_argument("project_root", type=Path, help="корень проекта")
    parser.add_argument("--check", action="store_true", help="только показать, что изменится")
    return parser.parse_args(argument_list)


def run_command(argument_list: list[str]) -> int:
    arguments = parse_arguments(argument_list)
    project_root = arguments.project_root.resolve()
    if project_root == TEMPLATE_ROOT:
        print("Это сам шаблон: синхронизировать нечего.")
        return 1
    report_list = run_sync(project_root, arguments.check)
    print("\n".join(report_list) if report_list else "Проект совпадает с шаблоном.")
    return 1 if arguments.check and report_list else 0


if __name__ == "__main__":
    sys.exit(run_command(sys.argv[1:]))
