"""У каждой задачи Celery — константа имени, маршрут и без своего ``name=``; маршрут и тик ведут к задаче (TASK-3)."""

import ast

import pytest

from tests.guards.project_files import SourceFile, iter_production_files

try:
    from config.task_routes import BEAT_SCHEDULE, TASK_ROUTE_BY_NAME
except ModuleNotFoundError:  # проект без Celery (FastAPI, сам шаблон): маршрутов нет, задачи без маршрута поймает тест
    BEAT_SCHEDULE, TASK_ROUTE_BY_NAME = {}, {}

TASK_DECORATOR_NAME = "shared_task"


def is_task_decorator(node: ast.expr) -> bool:
    decorator = node.func if isinstance(node, ast.Call) else node
    return isinstance(decorator, ast.Name) and decorator.id == TASK_DECORATOR_NAME


def collect_task_functions(tree: ast.Module) -> list[ast.FunctionDef]:
    return [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and any(is_task_decorator(item) for item in node.decorator_list)
    ]


def has_own_task_name(function_node: ast.FunctionDef) -> bool:
    return any(
        isinstance(item, ast.Call) and any(keyword.arg == "name" for keyword in item.keywords)
        for item in function_node.decorator_list
    )


def build_task_name(source: SourceFile, function_node: ast.FunctionDef) -> str:
    return f"{source.relative.removesuffix('.py').replace('/', '.')}.{function_node.name}"


def collect_task_name_constants() -> set[str]:
    return {
        node.value.value
        for source in iter_production_files()
        if source.relative.endswith("/task_names.py")
        for node in source.tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    }


def collect_task_places() -> dict[str, str]:
    return {
        build_task_name(source, function_node): source.format_place(function_node)
        for source in iter_production_files()
        if source.relative.endswith("tasks.py")
        for function_node in collect_task_functions(source.tree)
    }


def test_every_task_has_name_constant_and_route():
    name_constant_set = collect_task_name_constants()
    error_list = [
        f"{place}: {task_name} — {problem}"
        for task_name, place in collect_task_places().items()
        for problem, is_broken in [
            ("нет константы в task_names.py", task_name not in name_constant_set),
            ("нет маршрута в config/task_routes.py", task_name not in TASK_ROUTE_BY_NAME),
        ]
        if is_broken
    ]
    assert error_list == []


def test_routes_and_beat_lead_to_existing_tasks():
    task_name_set = set(collect_task_places())
    beat_task_name_set = {entry["task"] for entry in BEAT_SCHEDULE.values()}
    assert sorted((set(TASK_ROUTE_BY_NAME) | beat_task_name_set) - task_name_set) == []


def test_tasks_have_no_own_name():
    own_name_list = [
        source.format_place(function_node)
        for source in iter_production_files()
        if source.relative.endswith("tasks.py")
        for function_node in collect_task_functions(source.tree)
        if has_own_task_name(function_node)
    ]
    assert own_name_list == []


@pytest.mark.parametrize(
    ("sample", "task_count", "own_name_count"),
    [
        ("@shared_task\ndef run(): ...", 1, 0),
        ("@shared_task(acks_late=True)\ndef run(): ...", 1, 0),
        ("@shared_task(name='x')\ndef run(): ...", 1, 1),
        ("def helper(): ...", 0, 0),
    ],
)
def test_task_rule_probe(sample, task_count, own_name_count):
    function_list = collect_task_functions(ast.parse(sample))
    assert len(function_list) == task_count
    assert sum(has_own_task_name(function_node) for function_node in function_list) == own_name_count
