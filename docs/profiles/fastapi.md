# Профиль: FastAPI
Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2 + Alembic, Celery + Redis, Docker Compose.
Общие правила (`docs/rules/`) действуют; здесь — как они ложатся на FastAPI.

## Правила

### Сборка
- **API-1.** Один файл сборки — `app/main.py::build_app(settings, server_io=None) -> FastAPI`: создаёт настройки,
  ввод-вывод (БД, HTTP, хранилище, часы), репозитории, сервисы, роутеры, `lifespan`. Запуск —
  `uvicorn --factory app.main:build_app_from_env`; объекта `app` уровня модуля нет.
- **API-2.** Воркер Celery собирается тем же файлом — `build_worker_app(settings)`: второго места создания нет.
- **API-3.** Роутер модуля — `build_<модуль>_router(<сервисы>) -> APIRouter` в `<модуль>/api/`; функция маршрута —
  до 15 строк. На запрос создаётся только действующее лицо (`Actor`) через `Depends`.

### Модуль
- **API-4.** Модуль — пакет `app/<модуль>/`: `facade.py`, `api/`, `services/`, `repositories.py`, `models.py`,
  `schemas.py`, `factories.py`, `events.py`, `permissions.py`, `exceptions.py`, `tests/`.
- **API-5.** Запросы к БД — только `repositories.py` своего модуля; транзакцию открывает сервис через
  `core/db/transactions.py`, репозиторий получает сессию аргументом и сам не коммитит.
- **API-6.** Сервис зависит от протокола репозитория (`NoteRepository`), не от реализации (`SqlNoteRepository`).
- **API-7.** Схема запроса и ответа — Pydantic в `schemas.py`; модель БД наружу не отдаётся.

### Права и ошибки
- **API-8.** Публичный метод сервиса, который меняет данные, принимает `actor` и проверяет право
  `actor.require("объект.действие")`. Мост и фон действуют от системного лица с явным набором прав.
- **API-9.** Ошибка домена → обработчик ошибок в `main.py` → ответ `{code, message_key}`; HTTP-статус — по классу
  ошибки, не в сервисе.

### Типы и асинхронность
- **API-10.** `mypy --strict` на весь `app/`. Синхронное — `asyncio.to_thread`; живые циклы — `LoopSupervisor`.
