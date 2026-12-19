# Код, сцены и модели

| Источник | Место в Studio |
|---|---|
| `src/server` | `ServerScriptService.MallServer` |
| `src/client` | `StarterPlayer.StarterPlayerScripts.MallClient` |
| `src/shared` | `ReplicatedStorage.MallShared` |
| `tests/Probe.luau` через `setup.project.json` | `ReplicatedStorage.SetupProbe` |

Правь код в файлах. Rojo управляет содержимым папок с `$path`, включая удаление неизвестных объектов при настройках по умолчанию. Сцены, Terrain и Lighting сохраняй через Studio в локальном файле места. Ручные модели храни в `Workspace` вне управляемых веток и экспортируй выбранные экземпляры в `models/studio`. Перед подключением сверяй файл места и предварительный список изменений. [Формат проекта Rojo](https://rojo.space/docs/v7/project-format/)

## Тест Blender → Studio

1. Запусти `./tools/Build-Prop.ps1`. Исходник в `models/source`, экспорты и палитра в `models/export`, рендер в `renders`. Исходник в метрах, фасад Blender направлен по −Y, origin стоит на уровне пола.
2. В новой копии тестовой сцены с плоскостью `Workspace.SetupFloor` и `SpawnLocation` открой Home → Import. Выбери GLB, включи Import Only as a Model, Add to Workspace, Set Pivot to Scene Origin и Anchored, отключи Upload to Roblox. [Studio Importer](https://create.roblox.com/docs/studio/importer)
3. Для исходного тестового экспорта выполни в Edit `tests/Prepare-Imported-Prop.luau`. Он применяет палитру к локальному импорту, задаёт коллайдер, размер и pivot. Штатный импорт без загрузки дал серые материалы. Для изменения исходных материалов обнови палитру в тестовом скрипте из `OrbiSips-palette.json`.
4. Сохрани место локально. В Play сравни с аватаром, проверь столкновение и сними кадры с одинаковой камерой. Перед использованием нового ассета проверь реестр происхождения.
5. `textures`, `sounds` и `animations` предназначены для исходников соответствующих ассетов.
