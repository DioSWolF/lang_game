"""Размеры (CODE-1, CODE-2, CODE-4): модуль, функция, точка входа; старый долг из базового списка не растёт."""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.guards.guard_config import (
    ENTRY_DIR_NAME_SET,
    ENTRY_FILE_NAME_SET,
    MAX_ENTRY_FUNCTION_LINES,
    MAX_FUNCTION_LINES,
    MAX_MODULE_LINES,
    MAX_TEST_FUNCTION_LINES,
    SIZE_FREE_PATH_SET,
)
from tests.guards.project_files import SourceFile, collect_source_files, read_source_text

BASELINE_PATH = Path(__file__).with_name("code_size_baseline.txt")


def count_function_lines(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Строки тела без докстринга."""
    body_list = node.body[1:] if ast.get_docstring(node) is not None and len(node.body) > 1 else node.body
    return (node.end_lineno or node.lineno) - body_list[0].lineno + 1


def iter_function_sizes(node: ast.AST, prefix: str = "") -> Iterator[tuple[str, int]]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
            yield prefix + child.name, count_function_lines(child)
            yield from iter_function_sizes(child, f"{prefix}{child.name}.")
        elif isinstance(child, ast.ClassDef):
            yield from iter_function_sizes(child, f"{prefix}{child.name}.")


def get_function_limit(source: SourceFile) -> int:
    if source.is_test:
        return MAX_TEST_FUNCTION_LINES
    is_entry = source.path.name in ENTRY_FILE_NAME_SET or ENTRY_DIR_NAME_SET & set(source.relative.split("/")[:-1])
    return MAX_ENTRY_FUNCTION_LINES if is_entry else MAX_FUNCTION_LINES


def collect_size_by_key() -> dict[str, tuple[int, int]]:
    """Ключ (``путь`` или ``путь::функция``) → (размер, предел)."""
    size_by_key: dict[str, tuple[int, int]] = {}
    for source in collect_source_files():
        if source.relative in SIZE_FREE_PATH_SET:
            continue
        size_by_key[source.relative] = (len(read_source_text(source.path).splitlines()), MAX_MODULE_LINES)
        limit = get_function_limit(source)
        for qualname, line_count in iter_function_sizes(source.tree):
            size_by_key[f"{source.relative}::{qualname}"] = (line_count, limit)
    return size_by_key


def load_debt_by_key() -> dict[str, int]:
    """Строка базового списка: ``ключ размер`` — размер, больше которого нарушителю расти нельзя."""
    debt_by_key = {}
    for line in BASELINE_PATH.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            key, size_text = line.rsplit(" ", 1)
            debt_by_key[key] = int(size_text)
    return debt_by_key


def test_code_fits_size_limits():
    debt_by_key = load_debt_by_key()
    error_list = [
        f"{key}: {size} строк, предел {debt_by_key.get(key, limit)}"
        for key, (size, limit) in collect_size_by_key().items()
        if size > max(limit, debt_by_key.get(key, 0))
    ]
    assert error_list == []


def test_paid_debt_removed_from_baseline():
    size_by_key = collect_size_by_key()
    paid_list = [
        key for key in load_debt_by_key() if key not in size_by_key or size_by_key[key][0] <= size_by_key[key][1]
    ]
    assert paid_list == [], "долг погашен или переехал — убери строку из code_size_baseline.txt"


@pytest.mark.parametrize(
    ("sample", "expected_size"),
    [
        ('def get_x():\n    """Док."""\n    return 1\n', 1),
        ("def get_x():\n    a = 1\n    return a\n", 2),
    ],
)
def test_function_size_probe(sample, expected_size):
    assert dict(iter_function_sizes(ast.parse(sample))) == {"get_x": expected_size}
