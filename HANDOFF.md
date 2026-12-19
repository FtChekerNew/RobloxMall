# Инструкция для следующего агента · Meridian 0.5 (актуально на 2026-12-19)

**GitHub:** https://github.com/FtChekerNew/RobloxMall · **Release:** `v0.5.0-aviapark`
**Источник истины:** `src/` и `default.project.json`. Проект **НЕ опубликован** в Roblox.

## 1. С чего начать (первые 2 минуты)
1. Прочитай `AGENTS.md`, затем этот файл. `MASTER_PROMPT.txt` приоритетнее `message.txt`. Свежие решения автора ниже приоритетнее старых документов.
2. Загляни в `work/stage05_notes.md` (если работаешь на локальной машине — папка `work/` в `.gitignore`) и в `obsidian/00 - Meridian Index.md`.
3. Проверь код:
   ```powershell
   powershell -ExecutionPolicy Bypass -File ./tools/Check-Code.ps1
   ```
   Ожидаемо: `0 errors, 0 warnings, 0 parse errors`.
4. Сборка тестовой сцены (НЕ перезаписывай `models/studio/Meridian-05.rbxlx`!):
   ```powershell
   ./tools/bin/rojo.exe build default.project.json -o work/Stage05QA.rbxlx
   ```
5. В Windows PowerShell 5.1 **не используй `&&` или `||`** — только `;` и проверку `$LASTEXITCODE`. Для многострочного Python используй `@' ... '@ | python -`.

> [!NOTE]
> Бинарники (`Rojo 7.8.1`, `StyLua`, `Selene`, `Luau LSP`, `Blender 4.5.18 LTS`) лежат в `tools/bin/` на локальной машине и **не входят** в Git/ZIP. `git` и `gh` установлены в `C:\Program Files\Git\cmd` и `C:\Program Files\GitHub CLI`.

## 2. Жёсткие решения автора и границы (НЕ НАРУШАТЬ!)
- **ЗАПРЕЩЁН телепорт обратно**, в том числе за предмет, деньги или через Reset Character. Игрок всегда несёт добычу пешком.
- **НЕ снимать флаг `Workspace.GridPreview`** до прямого согласования планировки крыла с автором.
- **НЕ перезаписывать `models/studio/Meridian-05.rbxlx`** — собирать QA в `work/Stage05QA.rbxlx`.
- **НЕ открывать лишние окна Studio** — переиспользуй существующее (`list_roblox_studios`), очищай временные атрибуты (`GridPreview`, `TestSeed`, `TestSpeed`), закрывай сцену после проверки.
- **НЕ публиковать игру и НЕ загружать ассеты в облако Roblox** (включая `.glb` и текстуры) без явного разрешения автора. Никаких платных API (Tripo/Meshy).
- **НЕ менять существующие ключи предметов** и схему `MallDiscoveries_v1`.
- **НЕ выдавать две записи в `Run` за реальный 2-клиентский кооперативный тест.**
- **НЕ обходить CAPTCHA / Cloudflare** (например, `scp3008-roblox.fandom.com` закрыт bot-check — не лезть туда).
- **Обязательно сохранять ход работы** в `work/stage05_notes.md`, `PROGRESS.md`, `TESTING.md` и `obsidian/`.
- **Формат:** 1–4 игрока, 45–60 мин истории (15 ночей), личный выбор эвакуации или бесконечного продолжения, нокаут и помощь, ~55% хоррора.

## 3. Что уже сделано и проверено
### Код Roblox / Luau (`src/`)
- **`src/server/Wings.luau` + `WingWorld.luau`:** 20-комнатный неоднородный граф крыльев под `Workspace.GridPreview=true` (`41` внутренний проём, `2-edge-connected`, `0` пересечений, все ворота открыты к ночи 10). В `Specs.luau`: `64/64` core + `64/64` wings (`20` форм), `20/20` комнат и `41/41` проём пройдены `PathfindingService` без прыжка.
- **`src/server/Loot.luau`:** слоты крыла используют `wingRoom` и `Wings.canEnter`.
- **`src/server/Discoveries.luau`:** выделен адаптер `create(opts)` и `close()` с сериализацией перекрывающихся записей, защитой старых полей и флагов (`MallDiscoveries_v1` только вне Studio).
- **`src/server/Run.luau` + `Main.server.luau`:** лимит `C.maxPlayers = 4` (перезаход существующих участников разрешён), фикс эксплойта сброса персонажа (`current.restoring = ch` + `task.wait()`, `drift = 0`), атрибуты `Halls` / `HallsTotal`.
- **`src/server/Threats.luau`:** фикс `inBase(pos)` (`pos.Z > 40 and pos.Y < 14 and math.abs(pos.X) < 38`), адаптивный repath NPC, приглушённые силуэты врагов (тонкий визор `0.2`, `Range = 9`, `Shadows = true` вместо неоновых плеч).
- **`src/server/Catalog.luau` + `Atrium.luau`:** добавлен магазин `Optics` (`lens` / `focus`). Исправлен разворот знаков `М Е Р И Д И А Н` / `1986` на циферблате часов (`-s * 0.61`).
- **`src/server/Events.luau`:** 4 детерминированные аномалии строго для ночей `16+` (`blackout`, `surge`, `lockdown`, `quiet_fog`).
- **Графика v2 (`World.luau`, `WingWorld.luau`, `Flashlight.client.luau`, `Hud.client.luau`):**
  - Светлый воздушный день (`Exposure=-0.18`, `Brightness=2.4`) и тёмная ночь (`Ambient=18/24/38`, `Exposure=-0.28`, `Atmo Density=0.48`, `Haze=2.0`, `Shadows=true`).
  - Разные приглушённые палитры для всех ролей (`anchor`, `food_court`, `cinema`, `hypermarket`, `grand_hall`, `service`), пилястры, карнизы, коробки в гипермаркете, подиумы/маркеры в кинозале, столы/подвесы в фуд-корте, труба и ящики в служебке.
  - Ночью в крыльях горит **1 из 3** ламп (`0.58`, `Range=26`, `Shadows=true`), **2 из 3** выключены; очаг Базы `BaseHearth` у проёма (`z=44.5`).
  - Личный фонарик `[F]` (`Range=48`, `Shadows=true`). HUD перенесён из Figma (`file_key: tXOgiPU7BJczfxPkeD5m3g`).
  - Скрины проверки: `renders/v2_*.jpg`, `renders/v3_*.jpg`.

### Blender 4.5.18 LTS (`models/`, `tools/`)
- **`MallKit` + `AbandonedPack V1/V2`:** 25 пропов + оригинальный `OrbiSips.blend` (манекен пересобран гладким `loft_profile`).
- **`AbandonedBaked` (`tools/blender_bake_abandoned.py`):** 14 `.glb` + **56 запечённых PBR PNG** (`512px`: `albedo`, `metallic`, `roughness`, `normal`) для `SurfaceAppearance` (`renders/abandoned_baked_sheet.jpg`).
- **ТРЦ «Авиапарк» (`models/source/AviaparkMall/`, `models/export/AviaparkMall/`):**
  - `AviaparkMall.blend` (`tools/blender_aviapark_mall.py`): чистый 4-этажный атриум с 22.5м аквариумом, X-эскалаторами и 21 пропом.
  - `AviaparkMall_Abandoned.blend` (`tools/blender_aviapark_abandoned.py`): заброшенная версия (полупустой болотный аквариум, лужи, лианы, выбитый потолок, мёртвые ленты, 22 пропа).
  - **`AviaparkFull_RealOSM.blend`** (`tools/blender_aviapark_full.py`): **реальный 158-точечный GPS-контур OpenStreetMap** (`docs/references/aviapark_osm_footprint.json`, `651.2×320.3 м` → `0.35x` `228×112 м`): «Ашан», «Мега Айс», центральный атриум с аквариумом, «КАРО Sky 17», «Trend Island», фуд-корт, «Кидзания» + 17 приземлённых пропов (`renders/aviapark_full_*.png`, `renders/aviapark_real_plan.png`).

### Референсы, Obsidian и Эдит
- **`docs/references/` + `obsidian/References/media/`:** `10` новых HD YouTube-кадров (`3008`, `99 Nights`, `A Dusty Trip`, без вебки и промо) + `5` ранних реальных + `3` фото Авиапарка с Wikimedia Commons. Промо-арты удалены. См. `docs/REFERENCES.md` и `docs/AVIAPARK_REFERENCE.md`.
- **`obsidian/`:** `57` заметок, `198` реальных `[[wikilinks]]`, `Meridian-Map.canvas`, `0` битых ссылок.
- **`tools/make_edit.py`:** лёгкий Python motion-движок (`OpenCV+NumPy+Pillow+FFmpeg`), рендер `1920×1080` на `139 BPM` (темп *LOVV66 — «Воскресну снова»*) с настоящими нейронами Obsidian и SFX из `sounds/*.wav`. Превью в репо: `renders/meridian_edit_139bpm_preview.mp4` (`23.4 MB`), оригинал (`97.5 MB`) в GitHub Release. Подстановка MP3: `python tools/make_edit.py --audio path.mp3`.

## 4. Что делать дальше (приоритетный бэклог)
1. **Перенести планировку Авиапарка (аквариум + 4 цветовые зоны + каток + кино + «Ашан») в живой Luau-генератор** (`src/server/Wings.luau` / `WingWorld.luau` или отдельный флаг `AviaparkPreview`), сохранив 0 телепортов, пеший возврат и `2-edge-connected` граф.
2. **Локальная примерка Blender `.glb` в тестовой копии Studio** (*Asset Manager → Import 3D*, **выключить *Upload to Roblox***!): `models/export/AbandonedBaked/*.glb` + `models/export/AviaparkMall/AviaparkFull_*.glb`. Для `SurfaceAppearance` использовать PNG из `AbandonedBaked/textures/`.
3. **Настоящий 2-клиентский тест в Studio** (*Test → Local Server → 2 Players*): оживление (revive), общий вклад (`donate`), конкурентные расходы, лимит 1 покупка/ремонт за деньги до рассвета, изоляция сейфа, сброс персонажа при нокауте. (Studio MCP умеет только 1 клиент!)
4. **Доводка заброшенного Авиапарка в Blender (по желанию автора):**
   - Исправить 1 перевёрнутую тележку в `blender_aviapark_abandoned.py` (`(5.2, -11.5)` повернулась вокруг Y и висит у правого балкона).
   - Поднять детализацию внутренних переходов/лестниц/вывесок в `AviaparkFull_RealOSM.blend`, добавить крышу с проломами и ночной рендер `aviapark_full_night.png`.
   - Обновить `tools/make_edit.py` свежими кадрами `aviapark_full_*` и `aviapark_abandoned_*` (при желании — вертикальную версию `9:16`).
5. **Оптимизация и потоковая загрузка:** проверить `StreamingEnabled = true`, замерить FPS/память и поведение `Watcher`/`Listener` на дальних маршрутах (>200 studs).
6. **Облачная проверка `MallDiscoveries_v1`:** ТОЛЬКО если автор явно разрешит публикацию тестового плейса.

## 5. Известные грабли
- **Studio `screen_capture` отдаёт сплошной `#16171A`**, если окно Studio свёрнуто или перекрыто (например, Obsidian). Перед съёмкой подними окно Studio на передний план (`SetForegroundWindow`).
- **`blender_aviapark_abandoned.py`:** в цикле `Cycles CPU` без встроенного денойзера остаётся зерно — используем пост-обработку `cv2.fastNlMeansDenoisingColored`.
- **Figma `createAutoLayout()`** по умолчанию ставит белый фон (`fills = []` нужно задавать явно).
- **PowerShell 5.1:** `Check-Code.ps1` запускать с `-ExecutionPolicy Bypass`.
- **GitHub:** лимит `100 MB` на файл в обычном коммите — тяжёлые `.mp4`/`.zip` крепить в **GitHub Releases**.
