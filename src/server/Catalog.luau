--!strict
return {
	day = 140,
	night = 70,
	shops = {
		Radio = {
			name = "ВОЛНА  /  HI-FI",
			color = "147E84",
			stock = {
				"radio",
				"wire",
				"radio",
			},
		},
		Clinic = { name = "ПУЛЬС   +", color = "B94A39", stock = { "kit", "wire", "kit" } },
		Works = { name = "ЦЕХ   08", color = "BD7027", stock = { "steel", "steel", "wire" } },
	},
	items = {
		radio = { "Радио", 5 },
		wire = { "Провод", 3 },
		kit = { "Аптечка", 8 },
		steel = { "Сталь", 6 },
		fixed = { "Приёмник", 18 },
		sensor = { "Датчик", 14 },
		core = { "Реле", 24 },
	},
	recipes = {
		salvage = {
			label = "Разобрать",
			need = { radio = 1 },
			give = { wire = 2 },
			time = 5,
		},
		restore = {
			label = "Починить",
			need = { radio = 1, wire = 1 },
			give = { fixed = 1 },
			time = 12,
		},
		alarm = {
			label = "Собрать датчик",
			need = { wire = 2 },
			give = { sensor = 1 },
			time = 8,
		},
	},
	vendors = {
		{ name = "ЛИРА", offer = "kit", price = 11 },
		{
			name = "ФЕРРУМ",
			offer = "steel",
			price = 8,
		},
	},
	enemies = {
		Watcher = { speed = 7, damage = 24, color = "FF4826" },
		Listener = { speed = 12, damage = 35, color = "93FFED" },
	},
	waves = { { from = 3, kind = "Watcher" }, { from = 4, kind = "Listener" } },
	story = { night = 5, unlock = "Lift", reward = "core" },
}
