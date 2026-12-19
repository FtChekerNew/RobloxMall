# Реестр источников

| Ассет | Источник | Лицензия / разрешение | Использование |
|---|---|---|---|
| Orbi Sips | Оригинальная модель, `tools/vending.py` | Выполнено для RobloxMall, без сторонних ассетов | Локальный тест пайплайна |

Для стороннего ассета добавь название, автора, прямой URL, лицензию, дату получения и место использования. Сохрани условия использования и проверь встроенные Script, LocalScript и ModuleScript перед добавлением в рабочую сцену.

| Каталог | Что проверено |
|---|---|
| [Creator Store](https://create.roblox.com/docs/production/creator-store) | Toolbox показывает модели, плагины и аудио. Проверяй права и содержимое каждого выбранного ассета. |
| [Poly Haven](https://polyhaven.com/license) | HDRI, материалы и модели, ассеты CC0. |
| [ambientCG](https://docs.ambientcg.com/license/) | PBR-материалы и другие ассеты, CC0 1.0. |
| [Studio Assistant](https://create.roblox.com/docs/assistant/guide) | Панель доступна. Возможности изучены по документации, запросы генерации не отправлялись. |

Меридиан 0.1 — собственные геометрические модули World.luau и Threats.luau, встроенные материалы и шрифты Studio. Кадры before/after и phone сняты в Studio Play. Внешние модели не загружались.

Meridian 0.4. Atrium, ServiceLane и предметы выполнены средствами Roblox, материалы встроенные. Кадры из собственной тестовой сцены. Черновики sounds/*.wav синтезированы tools/foley.py без внешних семплов, не используются в сборке.

## MallKit (Stage 05 · Blender 4.5.18 LTS headless)
- Собственные процедурные модели, сгенерированы скриптом `tools/blender_mall_kit.py` (`tools/Build-Kit.ps1`), исходник `models/source/MallKit/MallKit.blend`, экспорт `models/export/MallKit/*.glb` + `*-palette.json`, превью `renders/blender_mall_kit.png`: `MallBench`, `MallPlanter`, `DisplayPlinth`, `CargoRack`, `CinemaSeat`, `FoodTable`. Внешние ассеты и платные API не использовались. В Roblox Studio пока не импортировались.

## MallKit V2 (Stage 05 · Blender 4.5.18 LTS headless)
- Собственные процедурные модели, сгенерированы скриптом `tools/blender_mall_kit_v2.py`, исходник `models/source/MallKit/MallKitV2.blend`, экспорт `models/export/MallKit/*.glb`, превью `renders/blender_mall_kit_v2.png`: `WatcherEntity`, `ListenerEntity`, `EscalatorUnit`, `KioskBooth`, `LootPack`. Внешние ассеты и платные API не использовались. В Roblox Studio пока не импортировались.

## AbandonedPack (Stage 05 · Blender 4.5.18 LTS headless)
- Собственные процедурные модели с эффектом заброшки (ржавчина, пыль, потёртости через `NoiseTexture` + `Bump` + `ColorRamp`), скрипт `tools/blender_abandoned_pack.py`, исходник `models/source/Abandoned/AbandonedPack.blend`, экспорт `models/export/Abandoned/*.glb`, кадры `renders/abandoned_pack_hero.png` и `renders/abandoned_pack_close.png`: `AbandonedCart`, `CollapsedShelf`, `BrokenVending`, `DecayedBench`, `DeadPlanter`, `CeilingLampRig`. Внешние ассеты и платные API не использовались. В Roblox Studio пока не импортировались.

## AbandonedPackV2 (Stage 05 · Blender 4.5.18 LTS headless)
- Собственные процедурные модели с `AmbientOcclusion`, `Voronoi + Noise` ржавчиной и пылью, скрипт `tools/blender_abandoned_v2.py`, исходник `models/source/Abandoned/AbandonedPackV2.blend`, экспорт `models/export/Abandoned/*.glb`, кадры `renders/abandoned_v2_hero.png` и `renders/abandoned_v2_close.png`: `RustedATM`, `FallenMannequin`, `BrokenPayphone`, `TrashBinOverflow`, `WetFloorCone`, `CrackedTVStack`, `BarricadePallet`, `SecurityCameraRig`. Внешние ассеты и платные API не использовались. В Roblox Studio пока не импортировались.

## AbandonedBaked (PBR 512px, glTF-ready для Roblox SurfaceAppearance)
- Скрипт: `tools/blender_bake_abandoned.py`
- Папка: `models/export/AbandonedBaked/` (14 `.glb`, 56 PNG-карт в `textures/`: `albedo`, `metallic`, `roughness`, `normal`).
- Оригинальные `.blend` не изменялись. В облако Roblox ничего не загружалось.

## AviaparkMall (4-этажный атриум в Blender 4.5.18)
- Скрипт: `tools/blender_aviapark_mall.py`
- Исходник: `models/source/AviaparkMall/AviaparkMall.blend` (21/21 пропов из `AbandonedPack V1/V2`).
- Экспорт: `models/export/AviaparkMall/` (`AviaparkShell.glb` 1724 KB, `AviaparkAquarium.glb` 277 KB, `AviaparkProps.glb` 2504 KB).
- Рендеры: `renders/aviapark_atrium_day.png`, `aviapark_atrium_night.png`, `aviapark_balcony_pov.png`, `aviapark_cutaway.png`.
- Импорт в Roblox Studio: вручную через *Asset Manager → Import 3D* (при желании локального теста с выключенным *Upload to Roblox*). В облако ничего не загружалось.

## AviaparkFull_RealOSM (158-pt OpenStreetMap многозальный комплекс)
- Скрипт: `tools/blender_aviapark_full.py`
- Контур: `docs/references/aviapark_osm_footprint.json` (ODbL, OpenStreetMap Nominatim, `651.2×320.3 м`, `0.35x`).
- Исходник: `models/source/AviaparkMall/AviaparkFull_RealOSM.blend`.
- Экспорт: `models/export/AviaparkMall/AviaparkFull_{Shell,Interiors,Aquarium,Props}.glb`.
- Рендеры: `renders/aviapark_full_{aerial,hypermarket,icerink,atrium}.png`, `renders/aviapark_real_plan.png`.
- В облако Roblox ничего не загружалось.
