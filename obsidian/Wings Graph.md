# Wings Graph (Огромный 20-зальный ТЦ без сетки)
#hub #wing

Реализация в [[Wings]] (`src/server/Wings.luau`) и [[WingWorld]] (`src/server/WingWorld.luau`), пока под флагом `Workspace.GridPreview=true`.

## Масштаб и свойства
- **20 уникальных помещений** разных `(w, d, h)` — габарит крыла ~**356 × 282 студа** (вместе с атриумом > **440 студов** в ширину!).
- **41 внутренний дверной порт** с точными координатами, нормалями, обрамлением и амбер-подсветкой.
- Доступ по `unlockNight` / предикату `room.access`, **без колонок** и **без телепортов**.
- На каждой стадии (`0 / 3 / 5 / 7 / 10`) подграф **2-рёберно-связен** (удаление любого одного прохода оставляет все открытые залы доступными пешком туда и обратно).
- Проверено в Studio (`TestSeed=17`): **20/20 залов** и **41/41 портов** без прыжков, **0 ворот** к ночи 10.

## Залы по стадиям
- **Ночь 0:** [[entry_vestibule]], [[short_gallery]], [[anchor_store]], [[long_west]], [[long_south]], [[east_concourse]]
- **Ночь 3:** [[service_lane]]
- **Ночь 5:** [[food_court]], [[service_bay]]
- **Ночь 7:** [[service_yard]], [[freight_deck]]
- **Ночь 10 (весь ТЦ):** [[east_arcade]], [[north_pavilion]], [[cinema_lobby]], [[cinema_hall]], [[south_corner]], [[hypermarket]], [[north_foyer]], [[north_link]], [[tech_corner]]

Схема стартового ядра: [[Meridian-Map.canvas]]
