# 05. Именование
Имя говорит, что это и какого типа: код читается без прыжков к определению.

## Правила
- **NAME-1.** Идентификаторы — только по-английски, имена тестов тоже (`test_burst_spreads_around_target`).
- **NAME-2.** Коллекция — с типом: `product_list`, `slug_set`, `product_ids`, `tool_names`, `feed_by_slug`;
  QuerySet — `product_qs`. Счётчик — `_count`/`_total`. Флаг — `is_`/`has_`/`can_`/`should_`.
- **NAME-3.** Функция — глагол + объект: `get_` (взять, посчитать), `build_` (собрать структуру), `select_` (запрос),
  `collect_` (набор значений), `compute_`/`calc_`, `format_` (строка для показа), `parse_`/`convert_`,
  `is_`/`has_`/`can_`, `iter_`; глаголы действия (`send_`, `apply_`, `launch_`, `expire_`) — тоже.
  Хук — `on_`/`before_`/`after_`; превращение самого объекта — метод `to_`/`from_`/`as_`.
- **NAME-4.** Нового глагола нет в `tests/guards/naming_verbs.txt` — добавить туда, если это настоящий глагол.
- **NAME-5.** Класс — существительное + роль: `…Service`, `…Repository`, `…Client`, `…Builder`, `…Resolver`,
  `…View`, `…Form`, `…Schema`, `…Result`/`…Report`, `…Error`, `…Mixin`.
- **NAME-6.** Нельзя (переменная, аргумент, `with … as`, `:=`, `import … as`): `r`, `f`, `m`, `p`, `data`, `obj`,
  `res`, `tmp`, `info`, голый `result`/`qs`. Можно: `i`, `_`, `exc`, аргументы переопределённого метода фреймворка.
- **NAME-7.** Файл назван по главному классу или задаче (`radio_runtime.py` — `RadioRuntime`); типы файлов —
  суффиксом роли: `*_service`, `*_repository`, `*_factory`, `*_registry`, `*_adapter`, `*_builder`.
- **NAME-8.** Имена URL, полей API, событий, задач, ключей настроек — внешний контракт: при переименовании
  прежнее сохраняется (`url_path=`, `source=`, псевдоним задачи на одну выкатку).
- **NAME-9.** Старые нарушения — `tests/guards/naming_baseline.txt`: исправленное удалять, новое не добавлять.
  Страж — `tests/guards/test_naming.py`.
- **NAME-10.** Слова предметной области — по `docs/GLOSSARY.md` (ARCH-18): одно понятие — одно имя на всех языках и в
  коде; синонимов (`side`/`team`/`group` для одного) нет.
- **NAME-11.** Константа — `UPPER_CASE` в модуле-владельце понятия; набор значений — `StrEnum`/`TextChoices` с именем
  во множественном числе роли (`RunStatus`, `TaskQueue`).
