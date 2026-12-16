"""Сервисы, хранилища, клиентов и часы создаёт только точка сборки (ARCH-12, FACT-6)."""

import ast

import pytest

from tests.guards.guard_config import COMPOSITION_ROOT_PATH_SET, ROOT_BUILT_SUFFIX_TUPLE
from tests.guards.project_files import get_call_name, iter_production_files


def collect_root_built_calls(tree: ast.AST) -> list[ast.Call]:
    """Вызовы конструкторов ``…Service(…)``, ``…Repository(…)`` и других из ROOT_BUILT_SUFFIX_TUPLE."""
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and get_call_name(node)[:1].isupper()
        and get_call_name(node).endswith(ROOT_BUILT_SUFFIX_TUPLE)
    ]


def test_services_are_constructed_only_in_composition_root():
    error_list = [
        f"{source.format_place(node)}: {get_call_name(node)}(…) — создавать в точке сборки"
        for source in iter_production_files()
        if source.relative not in COMPOSITION_ROOT_PATH_SET
        for node in collect_root_built_calls(source.tree)
    ]
    assert error_list == []


@pytest.mark.parametrize(
    ("sample", "call_count"),
    [
        ("NoteService(repo)", 1),
        ("services.SqlNoteRepository()", 1),
        ("build_service()", 0),
        ("note_service.create_note()", 0),
    ],
)
def test_root_built_probe(sample, call_count):
    assert len(collect_root_built_calls(ast.parse(sample))) == call_count
