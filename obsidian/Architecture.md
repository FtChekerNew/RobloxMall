# Архитектура RobloxMall
#hub #server

Источник истины: `src/` и `default.project.json`. Связано с [[00 - Meridian Index]], [[Stage 05 Status]].

## Дерево Rojo
- `ServerScriptService/MallServer` ← `src/server/`
- `StarterPlayer/StarterPlayerScripts/MallClient` ← `src/client/`
- `ReplicatedStorage/MallShared` ← `src/shared/`

## Поток данных
1. [[Catalog]] хранит конфиги (магазины, предметы, рецепты, торговцы, угрозы, сюжет 5/10/15, лимиты).
2. [[Rules]] валидирует [[Catalog]] на старте [[Main.server]].
3. [[Layout]] генерирует ядро (атриум, 3 магазина, мост, приёмка) и вызывает [[Wings]].
4. [[Run]] владеет игровым состоянием, фазами, участниками, лимитами и делегирует действия в [[Economy]], [[Defense]], [[Campaign]].
5. [[Loot]] планирует точки добычи ядра и (под `GridPreview`) крыла.
6. [[World]] строит геометрию ядра через [[Atrium]] и [[ServiceLane]], а при `GridPreview=true` подключает [[WingWorld]].
7. [[Threats]] двигает сущности ночью и применяет урон.
8. [[Discoveries]] хранит монотонные мета-флаги (`MallDiscoveries_v1` только вне Studio).
9. [[Hud.client]] отображает серверные атрибуты и шлёт `RemoteEvent("Bag")` для смены предмета / подъёма с аптечкой.
10. [[Specs]] проверяет инварианты на 64 seed, адаптере `Discoveries` и доменных сценариях.
