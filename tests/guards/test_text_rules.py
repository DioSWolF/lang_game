"""Тексты в коде (TEXT-4…TEXT-6, CODE-12): короткие докстринги и комментарии, без истории и невидимых знаков."""

import ast
import io
import re
import tokenize

import pytest

from tests.guards.project_files import collect_source_files, read_source_text

HISTORY_RE = re.compile(r"\b(?:20\d\d-\d\d-\d\d|Р\d+-\d+|BUGS\.md\s*№|№\s?\d+|этап [А-ЯA-Z]?\d+)")
INVISIBLE_CHAR_RE = re.compile(r"[\u00ad\u200b\u200c\u200d\u2060\ufeff]")
MAX_DOC_LINES = 4
MAX_MODULE_DOC_LINES = 8
MAX_COMMENT_LINES = 4


def collect_docstring_errors(tree: ast.Module) -> list[str]:
    error_list = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        text = ast.get_docstring(node) or ""
        limit = MAX_MODULE_DOC_LINES if isinstance(node, ast.Module) else MAX_DOC_LINES
        if len(text.splitlines()) > limit:
            error_list.append(f"докстринг длиннее {limit} строк: {text[:50]!r}")
        if HISTORY_RE.search(text):
            error_list.append(f"история в докстринге: {text[:50]!r}")
    return error_list


def collect_comment_errors(source_text: str) -> list[str]:
    error_list = []
    run_line_list: list[int] = []
    for token in tokenize.generate_tokens(io.StringIO(source_text).readline):
        if token.type != tokenize.COMMENT:
            continue
        is_next_line = bool(run_line_list) and token.start[0] == run_line_list[-1] + 1
        run_line_list = [*run_line_list, token.start[0]] if is_next_line else [token.start[0]]
        if len(run_line_list) == MAX_COMMENT_LINES + 1:
            error_list.append(f"{token.start[0]}: комментарий длиннее {MAX_COMMENT_LINES} строк")
        if HISTORY_RE.search(token.string):
            error_list.append(f"{token.start[0]}: история в комментарии: {token.string[:50]}")
    return error_list


def test_docstrings_are_short_and_without_history():
    error_by_file = {
        source.relative: found for source in collect_source_files() if (found := collect_docstring_errors(source.tree))
    }
    assert error_by_file == {}


def test_comments_are_short_and_without_history():
    error_by_file = {
        source.relative: found
        for source in collect_source_files()
        if (found := collect_comment_errors(read_source_text(source.path)))
    }
    assert error_by_file == {}


def test_no_invisible_characters():
    error_list = [
        source.relative for source in collect_source_files() if INVISIBLE_CHAR_RE.search(read_source_text(source.path))
    ]
    assert error_list == [], "невидимый знак — только экраном \\u00ad"


@pytest.mark.parametrize(
    ("sample", "is_violation"),
    [
        ('"""Считает цену."""', False),
        ('"""Исправил по ревью Р13-2."""', True),
        ('"""Добавил 2026-01-05."""', True),
        ('"""Раз.\n\nДва.\nТри.\nЧетыре.\nПять.\nШесть.\nСемь.\nВосемь."""', True),
    ],
)
def test_docstring_probe(sample, is_violation):
    assert bool(collect_docstring_errors(ast.parse(sample))) == is_violation


@pytest.mark.parametrize(
    ("sample", "is_violation"),
    [
        ("# почему: брокер выдаёт дважды\nx = 1\n", False),
        ("# 1\n# 2\n# 3\n# 4\n# 5\nx = 1\n", True),
        ("x = 1  # см. BUGS.md №25\n", True),
    ],
)
def test_comment_probe(sample, is_violation):
    assert bool(collect_comment_errors(sample)) == is_violation
