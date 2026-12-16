"""Слои и фасады (ARCH-1, ARCH-2, ARCH-8): модуль знает только нижние слои и только их фасады."""

import ast
import sys

import pytest

from tests.guards.guard_config import (
    ENTRY_MODULE_SET,
    FACADE_FREE_MODULE_SET,
    FACADE_NAME,
    IMPORT_ROOT,
    IS_SIBLING_IMPORT_ALLOWED,
    LAYER_BY_MODULE,
)
from tests.guards.project_files import SOURCE_ROOT, SourceFile, iter_module_files


def collect_project_module_names() -> set[str]:
    return {source.module_name for source in iter_module_files()}


def convert_to_module_path(dotted: str, module_set: set[str]) -> list[str]:
    """Путь импорта от корня модулей: ``app.notes.facade`` → ``[notes, facade]``; чужой пакет — пусто."""
    part_list = dotted.split(".")
    if IMPORT_ROOT:
        return part_list[1:] if part_list[0] == IMPORT_ROOT and len(part_list) > 1 else []
    return part_list if part_list[0] in module_set else []


def collect_imported_paths(source: SourceFile, module_set: set[str]) -> list[tuple[ast.stmt, list[str]]]:
    """(узел, путь от корня модулей) для абсолютных и относительных импортов файла."""
    package_list = list(source.path.relative_to(SOURCE_ROOT).parent.parts)
    found_list: list[tuple[ast.stmt, list[str]]] = []
    for node in ast.walk(source.tree):
        if isinstance(node, ast.Import):
            found_list += [(node, convert_to_module_path(alias.name, module_set)) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found_list.append((node, convert_to_module_path(node.module, module_set)))
        elif isinstance(node, ast.ImportFrom):
            base_list = package_list[: len(package_list) - node.level + 1]
            tail_list = node.module.split(".") if node.module else [node.names[0].name]
            found_list.append((node, base_list + tail_list))
    return [(node, path) for node, path in found_list if path]


def get_import_error(source: SourceFile, target_path: list[str]) -> str:
    """Что не так с импортом; пусто — можно."""
    own_name, target_name = source.module_name, target_path[0]
    if target_name == own_name or own_name in ENTRY_MODULE_SET:
        return ""
    if target_name not in LAYER_BY_MODULE or own_name not in LAYER_BY_MODULE:
        return f"модуля нет в LAYER_BY_MODULE: {own_name} или {target_name}"
    if source.is_test and (target_name in ENTRY_MODULE_SET or target_path[1:2] == ["tests"]):
        return ""
    own_layer, target_layer = LAYER_BY_MODULE[own_name], LAYER_BY_MODULE[target_name]
    if target_layer > own_layer:
        return f"{own_name} импортирует верхний слой {target_name}"
    if target_layer == own_layer and not IS_SIBLING_IMPORT_ALLOWED:
        return f"{own_name} импортирует соседа по слою {target_name}"
    if FACADE_NAME and target_name not in FACADE_FREE_MODULE_SET and target_path[1:2] != [FACADE_NAME]:
        return f"{'.'.join(target_path)} — мимо фасада {target_name}.{FACADE_NAME}"
    return ""


def collect_layer_errors() -> list[str]:
    module_set = collect_project_module_names()
    return [
        f"{source.format_place(node)}: {error}"
        for source in iter_module_files()
        for node, target_path in collect_imported_paths(source, module_set)
        if (error := get_import_error(source, target_path))
    ]


def test_modules_import_only_lower_layers_through_facades():
    assert collect_layer_errors() == []


def test_every_module_has_layer():
    assert collect_project_module_names() - set(LAYER_BY_MODULE) == set()


def test_layer_table_has_no_stale_modules():
    assert set(LAYER_BY_MODULE) - collect_project_module_names() == set()


@pytest.mark.parametrize(
    ("own_name", "target_path", "is_error"),
    [
        ("notes", ["core", "clock"], False),
        ("core", ["notes", "facade"], True),
        ("notes", ["notes", "services", "notes"], False),
        ("main", ["notes", "repositories"], False),
    ],
)
def test_import_rule_probe(own_name, target_path, is_error, monkeypatch):
    """Проба на своей таблице слоёв: не зависит от модулей проекта."""
    probe_module = sys.modules[__name__]
    monkeypatch.setattr(probe_module, "LAYER_BY_MODULE", {"core": 0, "notes": 1, "main": 99})
    monkeypatch.setattr(probe_module, "ENTRY_MODULE_SET", frozenset({"main"}))
    monkeypatch.setattr(probe_module, "FACADE_NAME", "facade")
    monkeypatch.setattr(probe_module, "FACADE_FREE_MODULE_SET", frozenset({"core"}))
    source = SourceFile(
        relative="probe.py",
        path=SOURCE_ROOT / "probe.py",
        tree=ast.Module(body=[], type_ignores=[]),
        is_test=False,
        module_name=own_name,
    )
    assert bool(get_import_error(source, target_path)) == is_error
