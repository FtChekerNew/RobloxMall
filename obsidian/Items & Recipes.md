# Предметы и рецепты
#mechanic

## Предметы (`Catalog.items`)
- `radio` (Радио · 5), `wire` (Провод · 3), `kit` (Аптечка · 8), `steel` (Сталь · 6), `lens` (Линза · 4)
- `fixed` (Приёмник · 18 / приманка 20 с), `sensor` (Датчик · 14 / радар), `core` (Реле · 24 / импульс 12 с)

## Рецепты (`Catalog.recipes`)
- `salvage`: 1 `radio` → 2 `wire` (5 с)
- `restore`: 1 `radio` + 1 `wire` → 1 `fixed` (12 с)
- `alarm`: 2 `wire` → 1 `sensor` (8 с)
- `focus`: 1 `lens` + 1 `wire` → 1 `sensor` (9 с, новый из `CONTENT_GUIDE.md`)
- `relay`: 1 `steel` + 2 `wire` → 1 `core` (20 с, требует флаг `Lift` после ночи 5)
