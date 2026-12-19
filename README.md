# RobloxMall · Meridian 0.5

Кооперативный survival-horror в огромном заброшенном ТЦ (1–4 игрока, 15 сюжетных ночей + бесконечный режим, без телепорта обратно — вся добыча несётся пешком).

- **Релиз с архивом и полным 1080p эдитом:** [v0.5.0-aviapark](https://github.com/FtChekerNew/RobloxMall/releases/tag/v0.5.0-aviapark)
- **Инструкция для следующего AI-агента / разработчика:** [HANDOFF.md](HANDOFF.md) (начинать отсюда + [AGENTS.md](AGENTS.md))

## Что уже внутри
- **Roblox / Luau (`src/`, `default.project.json`):**
  - 20-комнатный неоднородный граф крыльев под флагом `Workspace.GridPreview=true` (`src/server/Wings.luau`, `WingWorld.luau`, `41` стык, `64/64` seed, без телепортов).
  - Графика v2 по реальным HD-референсам `3008`, `99 Nights in the Forest`, `A Dusty Trip` (`World.luau`, `WingWorld.luau`, `Atrium.luau`, `Threats.luau`, личный фонарик `Flashlight.client.luau`, HUD из Figma `Hud.client.luau`).
  - Детерминированные аномалии после 15-й ночи (`Events.luau`), адаптер сохранений (`Discoveries.luau`), лимит 4 игроков, фикс сброса персонажа, фикс `inBase(pos)`, адаптивный pathfinding NPC, новый магазин `Optics` (`lens` / `focus`).
- **Реальный ТРЦ «Авиапарк» в Blender 4.5 (`models/`, `tools/`):**
  - 158-точечный GPS-контур OpenStreetMap (`651.2×320.3 м`, масштаб `0.35x` → `228×112 м`): `docs/references/aviapark_osm_footprint.json`.
  - Полный многозальный комплекс `models/source/AviaparkMall/AviaparkFull_RealOSM.blend` + `.glb` (`Shell`, `Interiors`, `Aquarium`, `Props`): 4-этажный атриум с 21м полупустым аквариумом, «Ашан», «Мега Айс», «КАРО Sky 17», «Trend Island», фуд-корт, «Кидзания».
  - Отдельная заброшенная версия атриума `AviaparkMall_Abandoned.blend` (лужи, лианы, выбитый потолок, мёртвые LED-ленты).
  - **25+** пропов `MallKit` / `AbandonedPack V1–V2` + **14 запечённых PBR `.glb`** (`56` карт `512px` `albedo/metallic/roughness/normal` в `models/export/AbandonedBaked/`).
- **Граф знаний Obsidian (`obsidian/`):** `57` заметок, `198` `[[wikilinks]]`, `Meridian-Map.canvas` (`0` битых ссылок).
- **Motion-эдит (`tools/make_edit.py`):** `renders/meridian_edit_139bpm_preview.mp4` (`23.4 MB`; полное `1080p` видео — в Release).

## Быстрая проверка локально
Требуются инструменты в `tools/bin/` (не входят в Git): Rojo 7.8.1, StyLua, Selene, Luau LSP, Blender 4.5.18 LTS.
```powershell
powershell -ExecutionPolicy Bypass -File ./tools/Check-Code.ps1
./tools/bin/rojo.exe build default.project.json -o work/Stage05QA.rbxlx
```
Подробный порядок работы, границы и следующие задачи — в [HANDOFF.md](HANDOFF.md).
