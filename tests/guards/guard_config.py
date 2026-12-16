"""Проектные настройки стражей — единственный файл стражей, который правит проект (GUARD-7).

Остальные файлы ``tests/guards/`` общие и приходят из шаблона ``scripts/sync_template.py``.
Пути — от корня проекта, через ``/``. Исключение из правила — строка с причиной, не пустой список.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Где лежат модули приложения: «app» — пакет с модулями; Django с приложениями в корне — «.».
SOURCE_DIR = "game"
# Префикс импорта модулей: «app» для ``app.notes``; Django — «» (импорт по имени приложения).
IMPORT_ROOT = "game"
# Что ещё своё и проверяется на имена, размер и тексты (скрипты, стражи).
EXTRA_CHECKED_DIR_LIST = ["scripts", "tests"]
EXCLUDED_DIR_NAME_SET = frozenset({
    "__pycache__", "migrations", ".venv", "venv", "node_modules", "staticfiles", "media", "static", ".git",
    "legacy",  # прототип 2023 года заморожен и не правится, новый код пишется заново (ADR-001)
})  # fmt: skip
# Каталоги внутри SOURCE_DIR, которые не модули (актуально, когда SOURCE_DIR — корень).
NON_MODULE_NAME_SET = frozenset({"scripts", "tests", "deploy", "docs", "e2e", "templates", "locale", "conftest"})

# Слои снизу вверх (ARCH-1): чем больше число, тем выше. Новый модуль — строка здесь и в CLAUDE.md.
# Целевая раскладка — CLAUDE.md «Слои»; строка появляется вместе с пакетом модуля.
LAYER_BY_MODULE: dict[str, int] = {}
# Точки сборки: им можно импортировать всё.
ENTRY_MODULE_SET = frozenset({"main"})
# Соседи по слою не импортируют друг друга (ARCH-2).
IS_SIBLING_IMPORT_ALLOWED = False
# Фасад модуля (ARCH-8): «facade» — FastAPI/чистый Python, «api» — Django; None — без проверки фасадов.
FACADE_NAME: str | None = "facade"
# Модули без фасада — общие для всех.
FACADE_FREE_MODULE_SET = frozenset({"core"})

# Точка сборки (ARCH-12): только здесь вызываются конструкторы классов с этими окончаниями.
COMPOSITION_ROOT_PATH_SET = frozenset({"game/main.py"})
ROOT_BUILT_SUFFIX_TUPLE = ("Service", "Repository", "Client", "Bus", "Clock", "Bridge", "Registry")

# Фабрики сущностей (FACT-3): класс → файл фабрики; сверяется с таблицей «Сущность | Фабрика» в CLAUDE.md.
FACTORY_FILE_BY_CLASS: dict[str, str] = {}
# Модели без фабрики: класс → единственный модуль-писатель (FACT-5).
SINGLE_WRITER_BY_CLASS: dict[str, str] = {}
# Где искать модели: файлы и пакеты с этим именем.
MODEL_FILE_STEM_SET = frozenset({"models"})
# Классы в файлах моделей, которые не сущности.
# «Model» — абстрактные основы ядра (``SoftDeleteModel``, профиль Django DJ-13).
NON_ENTITY_CLASS_SUFFIX_TUPLE = ("Mixin", "Manager", "QuerySet", "Choices", "Protocol", "Base", "Model")

# Корень ошибок (ERR-1).
BASE_ERROR_NAME = "LangGameError"

# Размеры (CODE-1, CODE-2).
MAX_MODULE_LINES = 400
MAX_FUNCTION_LINES = 50
MAX_TEST_FUNCTION_LINES = 50
MAX_ENTRY_FUNCTION_LINES = 15
# Тонкие точки входа: каталоги и файлы view, роутеров, админки.
ENTRY_DIR_NAME_SET = frozenset({"api", "views", "routers"})
ENTRY_FILE_NAME_SET = frozenset({"views.py", "admin.py", "routers.py"})
SIZE_FREE_PATH_SET: frozenset[str] = frozenset()

# Исключения структурных правил: путь → почему.
REFLECTION_REASON_BY_PATH: dict[str, str] = {}
PRINT_REASON_BY_PATH: dict[str, str] = {}
NETWORK_REASON_BY_PATH: dict[str, str] = {}
ENVIRONMENT_REASON_BY_PATH: dict[str, str] = {}
SAFE_XML_PATH_SET: frozenset[str] = frozenset()
LOOP_HOME_PATH_SET: frozenset[str] = frozenset()
SKIP_REASON_BY_PATH: dict[str, str] = {}
# Где обёртка из одного вызова уместна: репозиторий прячет сессию, фасад и фабрика дают имя.
PASS_THROUGH_FREE_SUFFIX_TUPLE = ("repositories.py", "factories.py", "facade.py", "api.py")
# Импорт внутри функции разрешён только здесь; у игры таких мест нет.
FUNCTION_IMPORT_FILE_NAME_SET: frozenset[str] = frozenset()

# Проектные правила (CLAUDE.md «Проектные правила»): где можно импортировать pygame.
PYGAME_MODULE_SET = frozenset({"pygame", "pygame_menu"})
PYGAME_ALLOWED_PREFIX_TUPLE = ("game/ui/", "game/main.py")
