"""Проектные правила игры: pygame — только в слое `ui`, абсолютных путей в коде нет."""

import ast
import re

import pytest

from tests.guards.guard_config import PYGAME_ALLOWED_PREFIX_TUPLE, PYGAME_MODULE_SET
from tests.guards.project_files import (
    SourceFile,
    collect_source_files,
    iter_production_files,
)

# Диск Windows, корень Unix-профиля или системные шрифты: путь вычисляет загрузчик пака.
ABSOLUTE_PATH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/(?:home|Users|usr|opt|Library)/)")


def collect_root_module_names(tree: ast.AST) -> set[str]:
    name_set: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            name_set |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            name_set.add(node.module.split(".")[0])
    return name_set


def is_pygame_allowed(relative: str) -> bool:
    return relative.startswith(PYGAME_ALLOWED_PREFIX_TUPLE)


def collect_absolute_paths(source: SourceFile) -> list[str]:
    return [
        source.format_place(node)
        for node in ast.walk(source.tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and ABSOLUTE_PATH_RE.match(node.value)
    ]


def test_pygame_only_in_ui_layer():
    error_list = [
        f"{source.relative}: {sorted(collect_root_module_names(source.tree) & PYGAME_MODULE_SET)}"
        for source in iter_production_files()
        if not is_pygame_allowed(source.relative) and collect_root_module_names(source.tree) & PYGAME_MODULE_SET
    ]
    assert error_list == [], "правила игры, паки и повторение — без pygame; окно и ввод — game/ui/"


def test_code_has_no_absolute_paths():
    error_list = [
        place for source in collect_source_files() if not source.is_test for place in collect_absolute_paths(source)
    ]
    assert error_list == [], "путь к шрифту, картинке или паку вычисляет загрузчик паков, не литерал"


@pytest.mark.parametrize(
    ("sample", "is_error"),
    [
        ("import pygame", True),
        ("from pygame.sprite import Sprite", True),
        ("import pygame_menu", True),
        ("from game.core import clock", False),
    ],
)
def test_pygame_import_probe(sample, is_error):
    assert bool(collect_root_module_names(ast.parse(sample)) & PYGAME_MODULE_SET) is is_error


@pytest.mark.parametrize(
    ("relative", "is_allowed"),
    [
        ("game/ui/scene.py", True),
        ("game/main.py", True),
        ("game/modes/falling.py", False),
        ("game/packs/loader.py", False),
    ],
)
def test_pygame_place_probe(relative, is_allowed):
    assert is_pygame_allowed(relative) is is_allowed


@pytest.mark.parametrize(
    ("text", "is_error"),
    [
        (r"C:\WINDOWS\FONTS\MSGOTHIC.TTC", True),
        (r"C:\Users\someone\Desktop\background.jpg", True),
        ("/home/someone/fonts/a.ttf", True),
        ("/usr/share/fonts/noto.ttf", True),
        ("packs/kanji-n5/pack.toml", False),
        ("ui.menu.start", False),
    ],
)
def test_absolute_path_probe(text, is_error):
    assert bool(ABSOLUTE_PATH_RE.match(text)) is is_error
