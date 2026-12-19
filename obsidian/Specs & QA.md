# Specs & QA
#qa

## Автоматическая проверка
- `./tools/Check-Code.ps1`: StyLua, Selene, Rojo sourcemap, Luau LSP (**0 ошибок, 0 предупреждений**).
- [[Specs]] в Studio:
  `PASS 64 core/64 + 64 wings/64 (20 shapes) / discoveries / coop-domain / cap / wipe`

## Проверено в Studio (`work/Stage05QA.rbxlx`, `GridPreview=true`, `TestSeed=17`)
- **`PathfindingService` без прыжков:** **20/20 залов** (вход с приёмки и возврат на Базу) и **41/41 портов — 0 отказов**, `0` ворот к ночи 10.
- **Нагрузка (Ночь 10, весь 20-зальный ТЦ + атриум + приёмка):** `3250` descendants / `2603` BasePart / `73` PointLights (`StreamingEnabled = false`).
- **Сброс персонажа (`LoadCharacterAsync`) в `entry_vestibule`:** `before=(69, 2, -46)` → `after=(69, 2, -46)`, **`drift = 0`**.
- **Живая погоня `Watcher` в `service_yard` (`170, 52`, `Z > 40`):** `headedToWingNotBase = true`.
- **Кадры сохранены в `renders/`:** `stage05_atrium_day.jpg`, `stage05_atrium_night.jpg`, `stage05_anchor_night.jpg`, `stage05_cinema_night.jpg`, `stage05_grandhall_night.jpg`.
- **Output Studio:** 0 ошибок.

## Честные ограничения (НЕ проверено / нужно улучшить)
- **Тест двух реальных клиентов:** текущий MCP Studio умеет только одиночный `start_stop_play` (1 клиент) без второго локального клиента. Нужен ручной Local Server 2-Player тест автором в Studio.
- **Свет в дальних крыльях ночью:** потолочные `PointLight` в `WingWorld.luau` пока не приглушаются ночью (`Brightness = 0.72`), поэтому `Cinema` и `GrandHall` светлее атмосферного атриума.
- **Пропы `GrandHall`:** `Planter` и `Bench` пока примитивы — нужны Blender-меши (`ART_QUALITY.md`).
- Реальная облачная запись `MallDiscoveries_v1`, `StreamingEnabled` (при дальнейшем росте карты), телефон, геймпад, финальный звук.
