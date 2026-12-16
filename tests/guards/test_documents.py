"""Документы (DOC-1, DOC-4, DOC-6): карта, ссылки, номера ADR, закрытое — в архиве."""

import pytest

from scripts.check_docs import collect_closed_items, collect_errors


def test_documents_are_consistent():
    assert collect_errors() == []


@pytest.mark.parametrize(
    ("text", "is_closed"),
    [
        ("## 1.2 Импорт — ✅", True),
        ("- ✅ Радио", True),
        ("- [x] Радио", True),
        ("## 2. Журнал — ◐", False),
        ("- ⬜ Фид", False),
        ("```\n- ✅ пример\n```", False),
    ],
)
def test_closed_item_probe(text, is_closed):
    assert bool(collect_closed_items(text)) == is_closed
