# Panel — HMI панели прибора ONI K800 (FStudio / ONI Visual Studio)

Проект панели оператора: `test.fsprj` (открывается в ONI Visual Studio 3.x).

- Что сделано и что осталось — [`Docs/ИЗМЕНЕНИЯ.md`](Docs/ИЗМЕНЕНИЯ.md).
- Как устроен генератор окон и макросов, правила формата FStudio — [`CLAUDE.md`](CLAUDE.md).
- Документы прибора (карта Modbus, формат протоколов, команды и коды ошибок) — `_claude_tools/docs/`.

## Сборка

Многие окна и оба макроса (`pr_main`, `pr_dev`) генерируются — правки делаются в `_claude_tools/gen/`, не в FStudio.

```
python _claude_tools/build.py      # генерирует в _claude_tools/out/, проверяет структуру, гоняет тесты макроса
python _claude_tools/install.py    # копирует в HMI/ (редактор должен быть закрыт без сохранения), бэкап — в _backup_before_protocols/
```

Затем открыть `test.fsprj` и скомпилировать. Для тестов макроса нужен gcc или `pip install ziglang`.

В репозиторий не входят: скомпилированная панель (`Bin/`), временные файлы редактора (`temp/`), бэкапы
(`_backup_*`) и результаты сборки генератора (`_claude_tools/out/`).

Не публикуются (публичный репозиторий): документы прибора (`_claude_tools/docs/`, PDF-описание), учётные записи
пользователей панели (`HMI/System/UserPermissionConfigInfo.cfg`, `UserLevelConfigInfo.cfg`) и
`HMI/System/GlobalConfigInfo.cfg` с паролями проекта. Для открытия проекта после клонирования скопируйте
`HMI/System/GlobalConfigInfo.cfg.example` в `GlobalConfigInfo.cfg` и задайте пароли и пользователей в FStudio.
