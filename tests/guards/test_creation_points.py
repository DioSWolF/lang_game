"""Сущность рождается только в своей фабрике; таблица фабрик в CLAUDE.md совпадает со стражем (FACT-1, FACT-3)."""

import ast
import re

import pytest

from tests.guards.guard_config import (
    FACTORY_FILE_BY_CLASS,
    MODEL_FILE_STEM_SET,
    NON_ENTITY_CLASS_SUFFIX_TUPLE,
    PROJECT_ROOT,
    SINGLE_WRITER_BY_CLASS,
)
from tests.guards.project_files import SourceFile, get_call_name, iter_production_files

CLAUDE_FILE = PROJECT_ROOT / "CLAUDE.md"
FACTORY_PATH_RE = re.compile(r"`([\w./-]+\.py)(?:::\w+)?`")
CLASS_NAME_RE = re.compile(r"`([A-Z]\w+)`")


def collect_created_names(tree: ast.AST) -> list[tuple[ast.Call, str]]:
    """Что создаёт код: ``Note(…)``, ``models.Note(…)``, ``Note.objects.create(…)``, ``insert(NoteRow)``."""
    created_list = []
    for node in ast.walk(tree):
        name = get_call_name(node)
        if not isinstance(node, ast.Call) or not name:
            continue
        if name in {"insert", "create", "bulk_create", "get_or_create", "update_or_create"}:
            owner = node.args[0] if name == "insert" and node.args else node.func
            created_list += [(node, part.id) for part in ast.walk(owner) if isinstance(part, ast.Name)]
        else:
            created_list.append((node, name))
    return created_list


def is_model_file(source: SourceFile) -> bool:
    return bool(MODEL_FILE_STEM_SET & {source.path.stem, source.path.parent.name})


def collect_model_names() -> set[str]:
    return {
        node.name
        for source in iter_production_files()
        if is_model_file(source)
        for node in source.tree.body
        if isinstance(node, ast.ClassDef)
        and not node.name.startswith("_")
        and not node.name.endswith(NON_ENTITY_CLASS_SUFFIX_TUPLE)
    }


def collect_creation_errors() -> list[str]:
    home_by_name = FACTORY_FILE_BY_CLASS | SINGLE_WRITER_BY_CLASS
    return [
        f"{source.format_place(node)}: {name} создаёт только {home_by_name[name]}"
        for source in iter_production_files()
        for node, name in collect_created_names(source.tree)
        if name in home_by_name and source.relative != home_by_name[name]
    ]


def collect_rules_factory_table() -> dict[str, str]:
    """Класс → файл фабрики из таблицы «Сущность | Фабрика» в CLAUDE.md."""
    file_by_class = {}
    for line in CLAUDE_FILE.read_text(encoding="utf-8").splitlines():
        cell_list = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if (
            not line.lstrip().startswith("|")
            or len(cell_list) != 2
            or not (path_match := FACTORY_PATH_RE.search(cell_list[1]))
        ):
            continue
        file_by_class |= dict.fromkeys(CLASS_NAME_RE.findall(cell_list[0]), path_match.group(1))
    return file_by_class


def test_entities_are_created_only_by_their_factories():
    assert collect_creation_errors() == []


def test_every_model_has_creation_point():
    assert collect_model_names() - set(FACTORY_FILE_BY_CLASS) - set(SINGLE_WRITER_BY_CLASS) == set()


def test_factories_exist_and_create_their_entity():
    missing_list = [
        f"{relative} не создаёт {class_name}"
        for class_name, relative in FACTORY_FILE_BY_CLASS.items()
        if class_name
        not in {
            name
            for source in iter_production_files()
            if source.relative == relative
            for _node, name in collect_created_names(source.tree)
        }
    ]
    assert missing_list == []


def test_rules_factory_table_matches_guard():
    assert collect_rules_factory_table() == FACTORY_FILE_BY_CLASS


@pytest.mark.parametrize(
    ("sample", "expected_name"),
    [
        ("Note(note_id=1)", "Note"),
        ("models.Note(title='x')", "Note"),
        ("Note.objects.create(title='x')", "Note"),
        ("session.execute(insert(NoteRow))", "NoteRow"),
    ],
)
def test_creation_probe(sample, expected_name):
    assert expected_name in {name for _node, name in collect_created_names(ast.parse(sample))}
