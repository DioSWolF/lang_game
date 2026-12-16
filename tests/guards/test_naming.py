"""Имена (NAME-1…NAME-9): новое — по правилам, старый долг из ``naming_baseline.txt`` только уменьшается."""

from functools import cache
from pathlib import Path

import pytest

from tests.guards.naming_rules import iter_naming_issues
from tests.guards.project_files import collect_source_files, read_source_text

BASELINE_PATH = Path(__file__).with_name("naming_baseline.txt")


@cache
def collect_issue_lines() -> frozenset[str]:
    """Нарушения строками ``путь | вид | имя``."""
    return frozenset(
        f"{source.relative} | {kind} | {name}"
        for source in collect_source_files()
        for kind, name in iter_naming_issues(read_source_text(source.path))
    )


def load_baseline() -> set[str]:
    text = BASELINE_PATH.read_text(encoding="utf-8")
    return {line for line in text.splitlines() if line and not line.startswith("#")}


def test_no_new_naming_issues():
    assert sorted(collect_issue_lines() - load_baseline()) == []


def test_fixed_naming_issues_removed_from_baseline():
    assert sorted(load_baseline() - collect_issue_lines()) == [], "исправлено — убери строку из naming_baseline.txt"


@pytest.mark.parametrize(
    ("sample", "expected_kind"),
    [
        ("def summary(): pass", "function"),
        ("def build_snapshot(): pass", None),
        ("def is_ready() -> bool: return True", None),
        ("def on_click(): pass", None),
        ("class Row:\n    def to_dict(self): pass", None),
        ("def to_dict(): pass", "function"),
        ("tool_names = [1]", None),
        ("items = [1]", "collection-list"),
        ("spec_by_name = {}", None),
        ("seen = set()", "collection-set"),
        ("total = len(x)", "counter"),
        ("ready = a == b", "flag"),
        ("data = 1", "forbidden"),
        ("def get_note(obj): pass", "forbidden"),
        ("@factory.post_generation\ndef servers(self, create, extracted): pass", None),
        ("import numpy as np", None),
        ("urlpatterns = [1]", None),
        ("class Meta:\n    fields = ['name']", None),
        ("def ждёт(): pass", "non-english"),
    ],
)
def test_naming_probe(sample, expected_kind):
    kind_set = {kind for kind, _name in iter_naming_issues(sample)}
    assert kind_set == ({expected_kind} if expected_kind else set())
