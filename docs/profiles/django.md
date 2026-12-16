# Профиль: Django
Django, PostgreSQL, Django Templates, HTMX, Bootstrap 5, Celery + Redis, Gunicorn, Nginx, Docker Compose. Без React.
Общие правила (`docs/rules/`) действуют; здесь — как они ложатся на Django.

## Правила

### Структура
- **DJ-1.** Приложение Django = модуль (ARCH-6): `api.py` — фасад, `services/`, `models/` (пакетом, когда больше
  одного файла), `forms.py`, `views/`, `tasks.py`, `task_names.py`, `events.py`, `admin.py`, `tests/`.
  Слой каждого приложения — `LAYER_BY_MODULE` стража; ядро без домена — приложение `common`.
- **DJ-2.** Модель чужого приложения читает через ORM только ядро данных (нижние предметные слои); остальным —
  функции фасада `<app>/api.py`. Модель из фасада — только тип для аннотаций.
- **DJ-3.** Связь вверх — реестр в `ready()` (`register_…`), сигнал или шина событий. Импорт внутри функции
  разрешён только в `AppConfig.ready`.
- **DJ-4.** Настройки — пакет `config/settings/` (`base`, `dev`, `prod`, `test`); окружение читает только он
  (`django-environ`), значения — `.env`.

### Views и формы
- **DJ-5.** Только классы (CBV); метод view — до 15 строк: ввод → сервис → ответ/redirect. Повторы — миксины
  `common/views/` (`OwnedObjectActionView`, `BulkActionView`, `ArchivableListMixin`, `SavedMessageMixin`…).
- **DJ-6.** Каждая страница — `LoginRequiredMixin` (или явное `PUBLIC_VIEW` с причиной в страже) и изоляция
  по владельцу (`scope_by_owner`, `get_queryset`), не `Model.objects.all()`.
- **DJ-7.** Форма и набор форм — в `forms.py`, не в модуле view. `fields = "__all__"` — нет: поля явно.
- **DJ-8.** id из формы и URL — `parse_post_id`/`get_object_or_404` по выборке владельца: не число — 404, не 500.
- **DJ-9.** Сообщение после сохранения — `SavedMessageMixin`; ошибка — `messages.error`.

### Шаблоны
- **DJ-10.** Без `onclick=`/`style=`/`<style>`/`|safe`/`autoescape off`; inline `<script>` — только с
  `nonce="{{ csp_nonce }}"`; поведение — `data-*` из `static/js/app.js`; стиль — классы `static/css/theme.css`.
- **DJ-11.** Ссылки и формы внутри `hx-boost` — абсолютные (`{% url %}`); заголовки HTMX — только общий модуль
  `common/services/web/htmx.py`. Связь в цикле шаблона — только с `prefetch_related`.

### Админка
- **DJ-12.** Админка создаёт сущность фабрикой (`FactoryCreateAdminMixin`) или закрывает добавление
  (`NoAddAdminMixin`); сохраняет через сервис, если он есть; поле `owner` — только чтение после создания.

### Данные
- **DJ-13.** Модель с архивом — наследник `SoftDeleteModel`; выборки — `filter_alive()`/`filter_unarchived()`/
  `filter_archived()`.
- **DJ-14.** Большая таблица — `is_delete_logged = False`; служебная — `is_action_logged = False`.
- **DJ-15.** Перенос модели между приложениями — `SeparateDatabaseAndState` с прежним `db_table`.
- **DJ-16.** Миграция с `atomic = False` повторяема после обрыва (`CREATE INDEX CONCURRENTLY IF NOT EXISTS`).
- **DJ-17.** Проверка «изменения без миграции» — `makemigrations --check --dry-run` в CI.

### Celery
- **DJ-18.** `config/celery.py` — один объект приложения; расписание — Celery Beat с именами-константами;
  маршруты — `config/task_routes.py`. Задачи по имени — `get_task(TASK_NAME)` из сервиса.
- **DJ-19.** Брокер — Redis БД 0, результаты — БД 1, кэш Django — БД 2.

### После правки
- **DJ-20.** Шаблоны и `static/` — `docker compose restart web`; задачи и их сервисы — перезапуск воркеров и beat.
- **DJ-21.** Тесты — `manage.py test <app> --keepdb` по приложениям; страницы — тест числа запросов на 5 и 40 строках.
