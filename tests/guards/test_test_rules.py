"""Тесты не пропускаются, не спят и не крутят свой цикл событий (TEST-5, TEST-6)."""

import ast

import pytest

from tests.guards.guard_config import SKIP_REASON_BY_PATH
from tests.guards.project_files import collect_source_files


def collect_test_rule_errors(tree: ast.AST) -> list[str]:
    """``skip``/``skipif``, ``time.sleep``, ``asyncio.run`` в тестах."""
    error_list = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in {"skip", "skipif"}:
            error_list.append(f"{node.lineno}: {node.attr} — тест не пропускается, чтобы не мешал")
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            pair = (node.value.id, node.attr)
            if pair == ("time", "sleep"):
                error_list.append(f"{node.lineno}: time.sleep — подменить часы")
            elif pair == ("asyncio", "run"):
                error_list.append(f"{node.lineno}: asyncio.run — через pytest-asyncio")
    return error_list


def test_tests_follow_test_rules():
    error_by_file = {
        source.relative: found
        for source in collect_source_files()
        if source.is_test
        and source.relative not in SKIP_REASON_BY_PATH
        and source.relative != "tests/guards/test_test_rules.py"
        if (found := collect_test_rule_errors(source.tree))
    }
    assert error_by_file == {}


@pytest.mark.parametrize(
    ("sample", "is_violation"),
    [
        ("@pytest.mark.skip\ndef test_x(): pass", True),
        ("pytest.skip('мешает')", True),
        ("time.sleep(1)", True),
        ("asyncio.run(main())", True),
        ("clock.advance(1)", False),
    ],
)
def test_test_rule_probe(sample, is_violation):
    assert bool(collect_test_rule_errors(ast.parse(sample))) == is_violation
