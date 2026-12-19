# Main.server
#server

Файл: `src/server/Main.server.luau`

Серверная точка входа: цикл времени, `ProximityPrompt`, `CharacterAdded`, `RemoteEvent('Bag')`, запуск `Specs` в Studio.

## Исправлено в Stage 05 (эксплойт Reset-телепорта!)
- В `CharacterAdded` `ch:PivotTo(lastPosition)` вызывался до размещения `SpawnLocation`, из-за чего движок на следующем кадре возвращал игрока на Базу `(0, 3, 46)` (фактически бесплатный телепорт обратно!).
- Исправлено: `task.wait()` + флаг `current.restoring = ch` (чтобы 0.2-секундный цикл не перезаписывал `lastPosition` во время респавна).
- Проверено в Studio: сброс персонажа в `entry_vestibule` (`69, 2, -46`) → респавн (`69, 2, -46`), `drift = 0`.

## Связи
[[Catalog]] [[Inventory]] [[Wings]] [[Rules]] [[Run]] [[Layout]] [[World]] [[Threats]] [[Discoveries]] [[Specs]]
