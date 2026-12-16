"""Запрещённые приёмы (CODE-5…CODE-10, SEC-4…SEC-6, SET-2, ASYNC-2): каждый — одним способом в одном месте."""

import ast

import pytest

from tests.guards.guard_config import (
    ENVIRONMENT_REASON_BY_PATH,
    FUNCTION_IMPORT_FILE_NAME_SET,
    LOOP_HOME_PATH_SET,
    NETWORK_REASON_BY_PATH,
    PASS_THROUGH_FREE_SUFFIX_TUPLE,
    PRINT_REASON_BY_PATH,
    REFLECTION_REASON_BY_PATH,
    SAFE_XML_PATH_SET,
)
from tests.guards.project_files import (
    SourceFile,
    collect_source_files,
    get_call_name,
    iter_functions,
    iter_production_files,
)

REFLECTION_NAME_SET = frozenset({"getattr", "setattr", "hasattr", "delattr", "vars"})
DYNAMIC_IMPORT_NAME_SET = frozenset({"TYPE_CHECKING", "import_module", "__import__"})
TASK_START_NAME_SET = frozenset({"create_task", "ensure_future"})
NETWORK_MODULE_SET = frozenset(
    {"httpx", "requests", "aiohttp", "websockets", "socket", "urllib.request", "http.client", "paramiko"}
)
XML_MODULE_SET = frozenset({"xml", "lxml", "defusedxml"})
# Метод, который кладёт в свою коллекцию или берёт из неё, прячет её, а не передаёт дальше.
CONTAINER_METHOD_NAME_SET = frozenset({"append", "add", "discard", "remove", "update", "get", "pop", "setdefault"})


def collect_imported_module_names(tree: ast.AST) -> set[str]:
    name_set: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            name_set |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            name_set.add(node.module)
    return name_set


def collect_name_calls(source: SourceFile, name_set: frozenset[str]) -> list[str]:
    return [source.format_place(node) for node in ast.walk(source.tree) if get_call_name(node) in name_set]


def test_private_names_are_not_imported():
    error_list = [
        f"{source.format_place(node)}: {alias.name}"
        for source in collect_source_files()
        for node in ast.walk(source.tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if alias.name.startswith("_") and not alias.name.startswith("__")
    ]
    assert error_list == []


def collect_function_import_errors(source: SourceFile) -> list[str]:
    """Импорт внутри функции или класса, ``TYPE_CHECKING``, загрузка модуля строкой."""
    if source.path.name in FUNCTION_IMPORT_FILE_NAME_SET:
        return []
    error_list = [
        f"{source.format_place(inner)}: импорт внутри {scope.name}"
        for scope in ast.walk(source.tree)
        if isinstance(scope, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
        for inner in ast.walk(scope)
        if isinstance(inner, ast.Import | ast.ImportFrom)
    ]
    return error_list + [
        f"{source.format_place(node)}: {node.id}"
        for node in ast.walk(source.tree)
        if isinstance(node, ast.Name) and node.id in DYNAMIC_IMPORT_NAME_SET
    ]


def test_imports_are_at_module_top():
    assert [error for source in collect_source_files() for error in collect_function_import_errors(source)] == []


def test_no_reflection():
    error_list = [
        place
        for source in iter_production_files()
        if source.relative not in REFLECTION_REASON_BY_PATH
        for place in collect_name_calls(source, REFLECTION_NAME_SET)
    ]
    assert error_list == []


def test_print_only_in_cli():
    error_list = [
        place
        for source in iter_production_files()
        if source.relative not in PRINT_REASON_BY_PATH
        for place in collect_name_calls(source, frozenset({"print"}))
    ]
    assert error_list == [], "вместо print — logging"


def test_no_shell_true():
    error_list = [
        source.format_place(node)
        for source in collect_source_files()
        for node in ast.walk(source.tree)
        if isinstance(node, ast.keyword)
        and node.arg == "shell"
        and not (isinstance(node.value, ast.Constant) and node.value.value is False)
    ]
    assert error_list == []


def test_background_tasks_start_only_in_loop_home():
    error_list = [
        place
        for source in iter_production_files()
        if source.relative not in LOOP_HOME_PATH_SET
        for place in collect_name_calls(source, TASK_START_NAME_SET)
    ]
    assert error_list == []


def test_environment_is_read_only_by_settings():
    error_list = [
        source.format_place(node)
        for source in iter_production_files()
        if source.relative not in ENVIRONMENT_REASON_BY_PATH
        for node in ast.walk(source.tree)
        if isinstance(node, ast.Attribute) and node.attr in {"environ", "getenv"}
    ]
    assert error_list == []


def is_listed_import(module_name: str, root_name_set: frozenset[str]) -> bool:
    """Импорт пакета из набора или его подмодуля: ``urllib.request``, ``lxml.etree``."""
    return any(module_name == root or module_name.startswith(f"{root}.") for root in root_name_set)


def collect_files_importing(root_name_set: frozenset[str]) -> set[str]:
    return {
        source.relative
        for source in iter_production_files()
        if any(is_listed_import(name, root_name_set) for name in collect_imported_module_names(source.tree))
    }


def test_network_clients_are_listed_with_reason():
    assert collect_files_importing(NETWORK_MODULE_SET) == set(NETWORK_REASON_BY_PATH)


def test_foreign_xml_is_parsed_only_by_safe_parser():
    assert collect_files_importing(XML_MODULE_SET) - SAFE_XML_PATH_SET == set()


def is_pass_through(function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Тело — один вызов ровно с теми же аргументами в том же порядке: обёртка ничего не добавляет."""
    body_list = [
        node for node in function.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
    ]
    if (
        len(body_list) != 1
        or function.decorator_list
        or not isinstance(body_list[0], ast.Return | ast.Expr)
        or body_list[0].value is None
    ):
        return False
    call = body_list[0].value.value if isinstance(body_list[0].value, ast.Await) else body_list[0].value
    if not isinstance(call, ast.Call) or call.keywords or get_call_name(call) in CONTAINER_METHOD_NAME_SET:
        return False
    own_name_list = [
        argument.arg
        for argument in (*function.args.args, *function.args.kwonlyargs)
        if argument.arg not in {"self", "cls"}
    ]
    passed_name_list = [argument.id if isinstance(argument, ast.Name) else "" for argument in call.args]
    return bool(own_name_list) and own_name_list == passed_name_list


def test_no_pass_through_functions():
    error_list = [
        f"{source.format_place(node)}: {node.name}"
        for source in iter_production_files()
        if not source.relative.endswith(PASS_THROUGH_FREE_SUFFIX_TUPLE)
        for node in iter_functions(source.tree)
        if not node.name.startswith("__") and is_pass_through(node)
    ]
    assert error_list == []


@pytest.mark.parametrize(
    ("sample", "is_violation"),
    [
        ("def send_note(note):\n    return deliver(note)", True),
        ("async def send_note(note):\n    return await deliver(note)", True),
        ("def send_note(note):\n    return deliver(note, retry=True)", False),
        ("def send_note(note):\n    return deliver(note.title)", False),
        ("def add_note(self, note):\n    self._note_list.append(note)", False),
    ],
)
def test_pass_through_probe(sample, is_violation):
    function = ast.parse(sample).body[0]
    assert isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef)
    assert is_pass_through(function) == is_violation
