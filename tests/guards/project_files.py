"""Исходники для стражей: читаются и разбираются один раз за прогон, деревья не меняются (GUARD-5)."""

import ast
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from tests.guards.guard_config import (
    EXCLUDED_DIR_NAME_SET,
    EXTRA_CHECKED_DIR_LIST,
    NON_MODULE_NAME_SET,
    PROJECT_ROOT,
    SOURCE_DIR,
)

SOURCE_ROOT = (PROJECT_ROOT / SOURCE_DIR).resolve()
# Узлы с номером строки — их показывает сообщение стража.
PlacedNode = ast.stmt | ast.expr | ast.arg | ast.alias | ast.keyword | ast.excepthandler


@dataclass(frozen=True)
class SourceFile:
    """Файл проекта: путь от корня, дерево, тест ли он и какому модулю принадлежит."""

    relative: str
    path: Path
    tree: ast.Module
    is_test: bool
    module_name: str

    def format_place(self, node: PlacedNode) -> str:
        return f"{self.relative}:{node.lineno}"


@cache
def read_source_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@cache
def parse_source(path: Path) -> ast.Module:
    return ast.parse(read_source_text(path), filename=str(path))


def is_excluded_path(path: Path) -> bool:
    return bool(EXCLUDED_DIR_NAME_SET & set(path.relative_to(PROJECT_ROOT).parts))


def is_test_relative(relative: str) -> bool:
    parts = relative.split("/")
    return "tests" in parts[:-1] or parts[-1].startswith("test_") or parts[-1] == "conftest.py"


def get_module_name(path: Path) -> str:
    """Модуль верхнего уровня: ``notes`` для ``app/notes/services/notes.py``; вне модулей — пусто."""
    if not path.is_relative_to(SOURCE_ROOT):
        return ""
    first_part = path.relative_to(SOURCE_ROOT).parts[0].removesuffix(".py")
    return "" if first_part in NON_MODULE_NAME_SET or first_part == "__init__" else first_part


@cache
def collect_source_files() -> tuple[SourceFile, ...]:
    """Все свои файлы Python: модули приложения, скрипты, тесты."""
    root_list = [SOURCE_ROOT, *(PROJECT_ROOT / name for name in EXTRA_CHECKED_DIR_LIST)]
    path_set = {path.resolve() for root in root_list if root.exists() for path in root.rglob("*.py")}
    return tuple(
        SourceFile(
            relative=path.relative_to(PROJECT_ROOT).as_posix(),
            path=path,
            tree=parse_source(path),
            is_test=is_test_relative(path.relative_to(PROJECT_ROOT).as_posix()),
            module_name=get_module_name(path),
        )
        for path in sorted(path_set)
        if not is_excluded_path(path)
    )


def iter_production_files() -> list[SourceFile]:
    """Код приложения без тестов — то, что работает на проде."""
    return [source for source in collect_source_files() if source.module_name and not source.is_test]


def iter_module_files() -> list[SourceFile]:
    """Код модулей вместе с их тестами."""
    return [source for source in collect_source_files() if source.module_name]


def iter_non_test_files() -> list[SourceFile]:
    """Свой код без тестов: модули и скрипты."""
    return [source for source in collect_source_files() if not source.is_test]


def get_call_name(node: ast.AST) -> str:
    """Имя вызываемого: ``select`` для ``select(…)`` и ``execute`` для ``session.execute(…)``."""
    if not isinstance(node, ast.Call):
        return ""
    if isinstance(node.func, ast.Name):
        return node.func.id
    return node.func.attr if isinstance(node.func, ast.Attribute) else ""


def iter_functions(tree: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)]
