# Команды

## Проверки

```
pip install -r requirements-dev.txt -c constraints.txt
python -m pytest -q                      # тесты и стражи
python -m pytest -q tests/guards         # только общие стражи
ruff check . && ruff format --check .    # линтер и формат
mypy                                     # типы
python scripts/check_docs.py             # документы
```

Без экрана (CI, облачная сессия) — `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.

## Прототип

```
cd legacy && python main_menu.py         # меню; нужны Windows-шрифт MSGOTHIC и фон из main_menu.py (B-1)
cd legacy && python -c "from game_lang import GameApp; GameApp().run()"   # игра без меню
```

## Репозиторий

```
git config core.hooksPath scripts/git-hooks    # гейт коммита и проверка документов
git config project.verifyGate observe          # гейт только пишет в журнал (enforce — по умолчанию)
```

## Правила

```
python ../project-template/scripts/sync_template.py . --check   # что изменится после правки шаблона
python ../project-template/scripts/sync_template.py .           # подтянуть общие правила, стражи и хуки
```
