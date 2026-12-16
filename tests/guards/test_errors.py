"""Свои ошибки — классы ``…Error`` от корня проекта, а не от встроенных исключений (ERR-1)."""

import ast
import builtins

import pytest

from tests.guards.guard_config import BASE_ERROR_NAME
from tests.guards.project_files import iter_non_test_files

BUILTIN_ERROR_NAME_SET = frozenset(
    name for name, value in builtins.__dict__.items() if isinstance(value, type) and issubclass(value, BaseException)
)


def collect_base_names(node: ast.ClassDef) -> list[str]:
    return [
        base.id if isinstance(base, ast.Name) else base.attr if isinstance(base, ast.Attribute) else ""
        for base in node.bases
    ]


def collect_error_violations(tree: ast.AST) -> list[str]:
    """Ошибки без суффикса ``Error`` и ошибки только от встроенных исключений."""
    violation_list = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef) or node.name == BASE_ERROR_NAME:
            continue
        base_name_list = collect_base_names(node)
        own_base_list = [
            name for name in base_name_list if name.endswith("Error") and name not in BUILTIN_ERROR_NAME_SET
        ]
        is_error = own_base_list or set(base_name_list) & BUILTIN_ERROR_NAME_SET
        if is_error and not node.name.endswith("Error"):
            violation_list.append(f"{node.lineno} {node.name}: имя без «Error»")
        if is_error and not own_base_list:
            violation_list.append(f"{node.lineno} {node.name}: не от {BASE_ERROR_NAME}")
    return violation_list


def test_project_errors_derive_from_base_error():
    violation_by_file = {
        source.relative: found for source in iter_non_test_files() if (found := collect_error_violations(source.tree))
    }
    assert violation_by_file == {}


@pytest.mark.parametrize(
    ("sample", "is_violation"),
    [
        ("class ShopError(Exception): pass", True),
        ("class GuardViolation(ProjectError): pass", True),
        ("class ShopError(ProjectError): pass", False),
        ("class ManifestError(ProjectError, ValueError): pass", False),
        ("class NotEnoughMoneyError(ShopError): pass", False),
        ("class Section: pass", False),
    ],
)
def test_error_probe(sample, is_violation):
    assert bool(collect_error_violations(ast.parse(sample))) == is_violation
