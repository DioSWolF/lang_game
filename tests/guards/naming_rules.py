"""Правила «Именования» (NAME-1…NAME-6) для стража: разбор по AST, без импорта модулей."""

import ast
import re
from collections.abc import Iterator
from pathlib import Path

HOOK_PREFIX_SET = frozenset({"on", "before", "after"})
# Превращение самого объекта (``to_dict``, ``from_row``, ``as_text``) — только у метода.
CONVERSION_PREFIX_SET = frozenset({"to", "from", "as"})
# Имена задаёт фреймворк: переопределение по-другому не назвать. Проект дописывает свои с причиной.
FRAMEWORK_NAME_SET = frozenset({
    "main", "lifespan", "ready", "setUp", "tearDown", "setUpTestData", "setUpClass", "tearDownClass",
    "form_valid", "form_invalid", "dispatch", "handle", "add_arguments", "save_model", "delete_model",
    "has_permission", "has_object_permission", "perform_create", "perform_update", "perform_destroy",
    "to_representation", "to_internal_value", "process_request", "process_response", "process_view",
    "emit", "deconstruct", "forwards", "backwards", "event", "exec", "paintEvent",
    "has_add_permission", "has_change_permission", "has_delete_permission", "has_view_permission",
    "get_readonly_fields", "get_queryset", "get_form", "get_fieldsets", "formfield_for_foreignkey",
})  # fmt: skip
# Имена переменных и атрибутов, которые задаёт фреймворк: Django ищет их по имени.
FRAMEWORK_VARIABLE_NAME_SET = frozenset({
    "urlpatterns", "fields", "exclude", "ordering", "list_display", "list_filter", "search_fields", "readonly_fields",
    "list_select_related", "raw_id_fields", "fieldsets", "inlines", "actions", "widgets", "labels", "help_texts",
    "error_messages", "indexes", "constraints", "permissions", "REQUIRED_FIELDS", "operations", "dependencies",
    "default_permissions", "unique_together", "autocomplete_fields", "filter_horizontal", "extra_context",
    "initial", "http_method_names", "list_display_links", "date_hierarchy", "prepopulated_fields",
})  # fmt: skip
VERB_PREFIX_SET = frozenset(
    line.strip()
    for line in Path(__file__).with_name("naming_verbs.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
)
COLLECTION_SUFFIX_TUPLE = ("_list", "_set", "_dict", "_tuple", "_ids", "_names", "_queue", "_map", "_qs", "_rows")
COUNTER_SUFFIX_TUPLE = ("_count", "_total", "_size", "_len")
FLAG_PREFIX_TUPLE = ("is_", "has_", "can_", "should_", "was_")
FORBIDDEN_NAME_SET = frozenset({"r", "f", "m", "p", "data", "obj", "res", "tmp", "info", "result", "qs"})
NON_ASCII_RE = re.compile(r"[^\x00-\x7f]")


def is_exempt_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Имя задаёт не глагол: тест, фикстура, хук фабрики (имя поля), дандер, имя фреймворка."""
    decorator_text = " ".join(ast.unparse(decorator) for decorator in node.decorator_list)
    is_named_by_decorator = "fixture" in decorator_text or "post_generation" in decorator_text
    return node.name.startswith(("test_", "__")) or is_named_by_decorator or node.name in FRAMEWORK_NAME_SET


def get_value_kind(value: ast.expr | None) -> str:
    """Вид значения по выражению: list / set / dict / count / bool или пусто."""
    called_name = value.func.id if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) else ""
    if isinstance(value, ast.List | ast.ListComp) or called_name in {"list", "sorted"}:
        return "list"
    if isinstance(value, ast.Set | ast.SetComp) or called_name in {"set", "frozenset"}:
        return "set"
    if isinstance(value, ast.Dict | ast.DictComp) or called_name in {"dict", "defaultdict"}:
        return "dict"
    if called_name == "len":
        return "count"
    is_negation = isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not)
    if isinstance(value, ast.Compare) or is_negation or called_name in {"any", "all", "isinstance"}:
        return "bool"
    return ""


def get_assignment_issue(name: str, kind: str) -> str:
    """Что не так с именем при таком значении; пусто — всё в порядке."""
    bare_name = name.lstrip("_").lower()
    if (
        not bare_name
        or (name.startswith("_") and name.endswith("_"))
        or name.isupper()
        or name in FRAMEWORK_VARIABLE_NAME_SET
    ):
        return ""
    if kind in {"list", "set", "dict"} and not (bare_name.endswith(COLLECTION_SUFFIX_TUPLE) or "_by_" in bare_name):
        return f"collection-{kind}"
    if kind == "count" and not bare_name.endswith(COUNTER_SUFFIX_TUPLE):
        return "counter"
    if kind == "bool" and not bare_name.startswith(FLAG_PREFIX_TUPLE):
        return "flag"
    return ""


def iter_assignment_targets(node: ast.AST) -> Iterator[tuple[str, ast.expr | None]]:
    """(имя, значение) для ``x = …``, ``self.x = …``, ``x: T = …``; распаковку не беру."""
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target, value = node.targets[0], node.value
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        target, value = node.target, node.value
    else:
        return
    if isinstance(target, ast.Name):
        yield target.id, value
    elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
        yield target.attr, value


def iter_bound_names(node: ast.AST) -> Iterator[str]:
    """Имена, которые узел даёт: функции, классы, аргументы, переменные, ``as``-имена."""
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        yield node.name
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name not in FRAMEWORK_NAME_SET:
        arguments = node.args
        yield from (argument.arg for argument in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs])
    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        yield node.id
    elif isinstance(node, ast.alias) and node.asname:
        yield node.asname


def get_function_issue(node: ast.FunctionDef | ast.AsyncFunctionDef, is_method: bool) -> str:
    if is_exempt_function(node) or NON_ASCII_RE.search(node.name):
        return ""
    first_word = node.name.lstrip("_").split("_")[0]
    allowed_set = VERB_PREFIX_SET | HOOK_PREFIX_SET | (CONVERSION_PREFIX_SET if is_method else frozenset())
    return "" if first_word in allowed_set else "function"


def iter_naming_issues(source_text: str) -> Iterator[tuple[str, str]]:
    """(вид нарушения, имя) — без номеров строк, чтобы базовый список не плыл от правок."""
    tree = ast.parse(source_text)
    method_id_set = {id(item) for node in ast.walk(tree) if isinstance(node, ast.ClassDef) for item in node.body}
    for node in ast.walk(tree):
        for name in iter_bound_names(node):
            if NON_ASCII_RE.search(name):
                yield "non-english", name
            elif name in FORBIDDEN_NAME_SET and not isinstance(node, ast.ClassDef):
                yield "forbidden", name
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and (
            issue := get_function_issue(node, id(node) in method_id_set)
        ):
            yield issue, node.name
        for name, value in iter_assignment_targets(node):
            if issue := get_assignment_issue(name, get_value_kind(value)):
                yield issue, name
