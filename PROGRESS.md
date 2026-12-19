# Результаты настройки

- **Studio MCP.** Проверены дерево ReplicatedStorage, временный Part и его свойства, Luau, намеренная ошибка и предупреждение в Output. Проверены Play → Edit и захват кадра.
- **Rojo.** Изменение Probe.luau с `sync-A` на `sync-B` пришло в Studio через loopback. Площадка Workspace сохранилась после сохранения и повторного открытия тестового места.
- **Blender.** bpy отработал в фоне, созданы исходник, FBX, GLB, палитра и PNG. У 96 мешей GLB присутствуют POSITION, NORMAL и TEXCOORD_0.
- **Studio GLB.** Импорт в локальное место с выключенным Upload to Roblox. 96 MeshPart, фасад по −Z, pivot в основании (0, 0, 0). Высота 6,4 studs после ScaleTo(3.2), аватар около 4,93 studs. Модель отрисовалась после повторного открытия файла с рабочего стола.
- **Материалы и UV.** Серый импорт вручную восстановлен по палитре GLB. Через EditableMesh в Studio прочитаны UV и нормали трёх деталей (314/314, 144/144, 327/327). FBX в Studio не проверялся.
- **Коллизия.** Raycast попал в CabinetCollider на Z ≈ −1,328. Аватар, шедший с Z = −5 к противоположной стороне, остановился на Z ≈ −1,816. Дневной и ночной кадры получены в Client. Ночью добавлен временный свет в Play.
- **Код и навыки.** StyLua, Selene и Luau LSP прошли на тестовом Luau. Все 17 навыков прошли валидацию и обнаружение локальным Codex.
- **Источники.** Creator Store и Assistant видны в интерфейсе. Изучены официальные условия источников, ассеты из них не импортировались.

## 01 · До интервью
Проверены Git, карта Rojo и дерево тестовой сцены через MCP. Сохранены оба задания, краткое исследование и гипотеза маршрута в GDD.md. Игрового кода ещё нет.

## 0.1 · Этапы 01–04
Ответы в GDD.md. Собрана models/studio/Meridian-01.rbxlx. Исправлены свет, аптечные вывески и маркировка добычи. Киоск сдвинут к перилам после 21 отказа маршрута. Повторно пройдено 440/440. Сводка в TESTING.md. До расширения нужна оценка зоны. Готово к этапу 05.

## 0.2
Один процесс Studio, work/Inspection.rbxlx. На seed 17 проверены HUD и вывеска, рецепты, события 5/10/15, личная эвакуация и рестарт, Specs. E на пятой ночи повторно проверено после сброса симулятора. В портрете все три TextFits=true. Снимки renders/base02*.jpg.

## 0.3
Служебное кольцо и аварийный импульс. Шесть длинных маршрутов исправлены расстановкой палет. 600/600. В Play проверен обмен сейфа и расход ночного реле на остановку преследователя.

## 0.4
Приоритет карты и механик. Мост, часы, витрины, командный сбор, датчик и приманка. 640 проверок путей. Звук остановлен в черновике, в сборке нет собственного аудиоскрипта. Studio остановлена и закрыта, одно тестовое окно. Готово к этапу 05.

## 0.5 · Передача
Разделены доменные модули, тестовая сетка изолирована, быстрый возврат удалён. Проверен Play, окно закрыто. Готово к этапу 05. Начни с HANDOFF.md.

## 0.5 · Продолжение (Wings, Discoveries, Specs, Obsidian)
- `Wings.luau` переведён с сетки на неоднородный граф (12 залов с разными `(w, d, h)`, дверные порты с нормалями, доступ по `unlockNight`/предикату без номера колонки, 2-рёберная связность, две галереи разной длины вокруг якоря, фуд-корт, разгрузка, полная карта к ночи 10, без телепортов).
- `WingWorld.luau` собирает новый граф под `Workspace.GridPreview=true` (флаг сохранён); `Loot.luau` переведён на `wingRoom`.
- `Discoveries.luau` получил фабрику-адаптер `create(opts)` и `close()`; в `Specs.luau` добавлены тесты на фиктивном хранилище, 64 seed `Wings` и расширенные доменные проверки коопа/лимитов/сейфа/реле/вайпа/перезахода/капа 4 игроков.
- В `Run.luau` добавлено ограничение `maxPlayers = 4` для новых игроков с сохранением переподключения существующих.
- В `work/Stage05QA.rbxlx` пройдены Check-Code, Play без флага и Play с `GridPreview=true` (`TestSeed=17`): `12/12` залов, `25/25` портов без прыжка, `0` ворот к ночи 10, `0` ошибок Output.
- Создан Obsidian vault `obsidian/` (`47` заметок + `Meridian-Map.canvas`, `0` битых ссылок) и лог передачи `work/stage05_notes.md`.
- В `Threats.luau` исправлен баг `inBase(pos)` для крыла (`Z > 40`, `|X| < 38`), добавлен адаптивный repath (`0.85..2.2` с) и кэш пути; в `Main.server.luau` закрыт эксплойт сброса персонажа к `SpawnLocation` (телепорт на Базу). Проверено в Studio (`drift=0`, `Watcher` идёт в `service_yard`, ночь 10: `2324` descendants / `1733` parts / `54` lights, длинные маршруты 84–116 мс).
- Добавлен магазин `Optics` (`lens` + рецепт `focus`) по `CONTENT_GUIDE.md` — ротация выросла до **64/64 уникальных планировок ядра**.
- Крыло расширено до **20 неоднородных залов** и **41 порта** (`~356 × 282` студа, > `440` с атриумом: грузовое депо, кинозал, гипермаркет, большой северный зал, техно-плаза); в `World.luau` добавлены `Atmosphere`, `BloomEffect`, `ColorCorrectionEffect` и тени; в `WingWorld.luau` — дверные рамы, цоколь, фермы и силуэты ролей.
- Проверено в Studio (`work/Stage05QA.rbxlx`, `GridPreview=true`, `TestSeed=17`): `PASS 64 core/64 + 64 wings/64 (20 shapes)`, **`20/20` залов и `41/41` портов без прыжка**, `0` ворот к ночи 10, `3250` descendants / `2603` parts / `73` lights, `0` ошибок Output. Кадры сохранены в `renders/stage05_*.jpg`.
- Выявлено для следующего шага: приглушить крыловые `PointLight` ночью (`Cinema`/`GrandHall` пока светлее атриума), заменить примитивы `Planter`/`Bench` в `north_foyer` и вручную прогнать Local Server 2 Players (MCP умеет только 1 клиент).
- **Выполнено далее:** крыловые лампы и фонари в `WingWorld.luau` привязаны к `run.night` (`27` аварийных / `14` погашенных на ночи 10, `20/20` залов и `41/41` портов OK), в `north_foyer` обновлены кашпо и скамьи. Установлен Obsidian 1.15.1, `Meridian-Map.canvas` расширен до 20 залов. Собран лёгкий headless Blender-генератор `tools/blender_mall_kit.py` (`tools/Build-Kit.ps1`) — готовы 6 `.glb` (`MallBench`, `MallPlanter`, `DisplayPlinth`, `CargoRack`, `CinemaSeat`, `FoodTable`) + `MallKit.blend` + `renders/blender_mall_kit.png`, `missing_attrs=0` (в Studio пока не импортировались).
- **MallKit V2 + Figma:** собраны ещё 5 hero/entity `.glb` (`WatcherEntity`, `ListenerEntity`, `EscalatorUnit`, `KioskBooth`, `LootPack`, `renders/blender_mall_kit_v2.png`, `MallKitV2.blend`, `missing_attrs=0`). В Figma создан дизайн-файл `Meridian — HUD & Wayfinding` (`https://www.figma.com/design/tXOgiPU7BJczfxPkeD5m3g`): токены, Desktop Day/Night 10 HUD, Mobile 374×666 и 8 вывесок ТЦ (проверено скриншотом).
- **Убран лишний Neon:** `PortTrim`, `Ring`, `Guide`, `AisleStrip`, `SkylightBand`, `Sky`, `Supply`, `Item` переведены на `Metal`/`Glass`/`SmoothPlastic`; `Bloom` снижен до `0.22` ночь / `0.14` день; эмиссия в `blender_mall_kit_v2.py` оставлена только на глазах сущностей и ядре реле. `Check-Code.ps1` чист (`0/0`), `work/Stage05QA.rbxlx` пересобран.
- **Figma HUD в коде (`Hud.client.luau`):** перенесены токены и макет (`TopHUD`, `AlertPill`, `Crosshair`, `BottomBag`), убран хардкод `"/108"` → `HallsTotal` (`20`) из `Main.server.luau`. Проверено в Studio: `NeonByName` содержит только реальные источники света (`Strip`, `Canopy`, `Pilot`, `Sconce`, `Hand`), `0` ошибок Output, кадр [stage05_day_figma_hud_noneon.jpg](renders/stage05_day_figma_hud_noneon.jpg).
- **Abandoned Mall Blender Pack:** собраны 6 высокодетализированных моделей с вайбом заброшки (`AbandonedCart`, `CollapsedShelf`, `BrokenVending`, `DecayedBench`, `DeadPlanter`, `CeilingLampRig`, процедурная ржавчина/пыль/трещины, `missing_attrs=0`, исходник `AbandonedPack.blend`, кадры [abandoned_pack_hero.png](renders/abandoned_pack_hero.png) и [abandoned_pack_close.png](renders/abandoned_pack_close.png)).
- **Abandoned Mall Blender Pack V2:** ещё 8 уникальных моделей с `AmbientOcclusion` + `Voronoi/Noise` (`RustedATM`, `FallenMannequin`, `BrokenPayphone`, `TrashBinOverflow`, `WetFloorCone`, `CrackedTVStack`, `BarricadePallet`, `SecurityCameraRig`, `missing_attrs=0`, кадры [abandoned_v2_hero.png](renders/abandoned_v2_hero.png) и [abandoned_v2_close.png](renders/abandoned_v2_close.png)). Итого **25 новых Blender `.glb` + `OrbiSips`**.
- **Аномалии 16+ и графика по референсам:** добавлен `Events.luau` (`blackout`, `surge`, `lockdown`, `quiet_fog` строго с ночи 16), `BaseHearth` (тёплый очаг безопасности Базы), более плотный холодный ночной туман/десатурация, личный тактический фонарик `Flashlight.client.luau` (`[F]`, авто ночью). В `docs/references/` и `obsidian/References/media/` добавлены 9 официальных превью `3008`, `99 Nights in the Forest`, `A Dusty Trip`. `Check-Code.ps1`: 0/0; Studio Play: `PASS ... / endless-events`, Output пуст, место закрыто.
