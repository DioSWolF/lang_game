"""Проверка документов: карта, ссылки, номера ADR, закрытые пункты в живых файлах (DOC-1, DOC-4, DOC-6).

Запуск — ``python scripts/check_docs.py``; хук ``pre-commit`` и страж ``tests/guards/test_documents.py``.
Общие правила (``docs/rules/``, ``docs/profiles/``) ссылаются на файлы, которые проект заводит по мере надобности,
поэтому их ссылки не проверяются.
"""

import io
import re
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
# Файлы, где остаётся только открытое; закрытое — в парном файле archive/.
OPEN_ONLY_NAME_SET = frozenset({"PLAN.md", "BUGS.md", "REFACTORING.md", "QUESTIONS.md"})
# Папки, которые карта называет целиком, а не по файлам.
FOLDER_MAPPED_NAME_SET = frozenset({"decisions", "archive", "rules", "profiles", "research", "reports"})
# История хранит прежние имена файлов, общие правила — имена будущих файлов: их ссылки не проверяются.
UNCHECKED_DIR_NAME_SET = frozenset({"archive", "decisions", "rules", "profiles"})

FILE_REF_RE = re.compile(r"`(?:[\w./-]*/)?([\w-]+\.md)`")
MARKDOWN_LINK_RE = re.compile(r"\]\((?!https?:|mailto:|#)([^)#]+)\)")
ADR_REF_RE = re.compile(r"ADR-(\d+)")
ADR_FILE_RE = re.compile(r"ADR-(\d+)-")
CLOSED_ITEM_RE = re.compile(r"^(?:#{2,4} .*✅.*|\s*[-*] (?:✅|\[x\]).*|\|.*\| ✅[^|]*\|)\s*$")


def collect_document_paths() -> list[Path]:
    return sorted([*DOCS_DIR.rglob("*.md"), *ROOT_DIR.glob("*.md")])


def collect_closed_items(text: str) -> list[str]:
    """Закрытые пункты; примеры в блоках кода не считаются."""
    closed_list = []
    is_in_code = False
    for line in text.splitlines():
        if line.startswith("```"):
            is_in_code = not is_in_code
        elif not is_in_code and CLOSED_ITEM_RE.match(line):
            closed_list.append(line.strip()[:70])
    return closed_list


def is_folder_mapped(path: Path) -> bool:
    return bool(FOLDER_MAPPED_NAME_SET & set(path.relative_to(DOCS_DIR).parts[:-1]))


def find_map_errors(path_list: list[Path]) -> list[str]:
    map_text = (DOCS_DIR / "README.md").read_text(encoding="utf-8")
    return [
        f"{path.relative_to(ROOT_DIR)}: нет в карте docs/README.md"
        for path in path_list
        if path.is_relative_to(DOCS_DIR)
        and path.name != "README.md"
        and not is_folder_mapped(path)
        and f"`{path.name}`" not in map_text
    ]


def find_reference_errors(path: Path, text: str, name_set: set[str]) -> list[str]:
    error_list = [
        f"{path.name}: ссылка на несуществующий {name}" for name in FILE_REF_RE.findall(text) if name not in name_set
    ]
    return error_list + [
        f"{path.name}: ссылка ведёт в никуда — {link}"
        for link in MARKDOWN_LINK_RE.findall(text)
        if not (path.parent / link).exists()
    ]


def find_adr_errors(text_by_path: dict[Path, str]) -> list[str]:
    number_list = [match[1] for path in text_by_path if (match := ADR_FILE_RE.match(path.name))]
    error_list = [f"ADR-{number}: номер занят дважды" for number, count in Counter(number_list).items() if count > 1]
    error_list += [f"ADR-{number}: номер не из трёх цифр" for number in number_list if len(number) != 3]
    for path, text in text_by_path.items():
        if not UNCHECKED_DIR_NAME_SET & set(path.parts) or path.parent.name == "decisions":
            missing_set = set(ADR_REF_RE.findall(text)) - set(number_list) - {"NNN"}
            error_list += [f"{path.name}: нет решения ADR-{number}" for number in sorted(missing_set)]
    return error_list


def collect_errors() -> list[str]:
    text_by_path = {path: path.read_text(encoding="utf-8") for path in collect_document_paths()}
    name_set = {path.name for path in text_by_path}
    error_list = find_map_errors(list(text_by_path)) + find_adr_errors(text_by_path)
    for path, text in text_by_path.items():
        relative_part_set = set(path.relative_to(ROOT_DIR).parts[:-1])
        if not UNCHECKED_DIR_NAME_SET & relative_part_set and path.name != "worklog.md":
            error_list += find_reference_errors(path, text, name_set)
        if path.name in OPEN_ONLY_NAME_SET:
            error_list += [f"{path.name}: закрытый пункт — в archive/: {item}" for item in collect_closed_items(text)]
    return error_list


def run_check() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows печатает в cp1251
    error_list = collect_errors()
    for error in error_list:
        print(error)
    print(f"Документы: ошибок — {len(error_list)}" if error_list else "Документы: всё в порядке")
    return 1 if error_list else 0


if __name__ == "__main__":
    sys.exit(run_check())
