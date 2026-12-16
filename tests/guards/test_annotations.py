"""Каждая функция своего кода — с аннотациями аргументов и результата (TYPE-1)."""

import ast

import pytest

from tests.guards.project_files import iter_functions, iter_non_test_files


def collect_missing_annotations(function: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    arguments = function.args
    argument_list = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]
    argument_list += [argument for argument in (arguments.vararg, arguments.kwarg) if argument is not None]
    missing_list = [
        argument.arg
        for argument in argument_list
        if argument.annotation is None and argument.arg not in {"self", "cls"}
    ]
    return [*missing_list, "return"] if function.returns is None else missing_list


def test_functions_are_annotated():
    error_list = [
        f"{source.format_place(node)}: {node.name} без аннотаций {missing_list}"
        for source in iter_non_test_files()
        for node in iter_functions(source.tree)
        if (missing_list := collect_missing_annotations(node))
    ]
    assert error_list == []


@pytest.mark.parametrize(
    ("sample", "missing_list"),
    [
        ("def get_note(note_id: int) -> str: ...", []),
        ("def get_note(note_id) -> str: ...", ["note_id"]),
        ("def save_note(self, note: int): ...", ["return"]),
        ("def log_all(*args, **kwargs) -> None: ...", ["args", "kwargs"]),
    ],
)
def test_annotation_probe(sample, missing_list):
    function = ast.parse(sample).body[0]
    assert isinstance(function, ast.FunctionDef)
    assert collect_missing_annotations(function) == missing_list
