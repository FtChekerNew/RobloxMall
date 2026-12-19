--!strict
return {
	maxPlayers = 4,
	wipeGrace = 6,
	finale = 15,
	shopPool = { "Radio", "Clinic", "Works", "Optics" },
	build = { armorCost = 10, armorGain = 50, maxArmor = 150, bridgeWire = 2 },
	daily = { purchases = 1, cashRepairs = 1 },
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
		Optics = {
			name = "ОПТИКА  /  202",
			color = "356D8C",
			stock = { "lens", "wire", "lens" },
		},
	},
	items = {
		radio = { "Радио", 5 },
		wire = { "Провод", 3 },
		kit = { "Аптечка", 8 },
		steel = { "Сталь", 6 },
		lens = { "Линза", 4 },
		fixed = { "Приёмник", 18 },
		sensor = { "Датчик", 14 },
		core = { "Реле", 24 },
	},
	recipes = {
		focus = {
			label = "Собрать датчик",
			need = { lens = 1, wire = 1 },
			give = { sensor = 1 },
			time = 9,
		},
		relay = {
			label = "Собрать реле",
			need = { steel = 1, wire = 2 },
			give = { core = 1 },
			time = 20,
			requires = "Lift",
		},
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
	stations = { "salvage", "restore", "alarm" },
	story = {
		[5] = {
			flag = "Lift",
			reward = "core",
			hint = "01 · вызовите грузовой лифт",
			text = "Пропуск −1 · открыт чертёж реле",
		},
		[10] = {
			flag = "Signal",
			reward = "sensor",
			hint = "01 · направьте лифт к диспетчеру",
			text = "Смена спасена · выезд через 5 ночей",
		},
		[15] = {
			flag = "Exit",
			reward = "kit",
			hint = "01 · откройте выезд у лифта",
			text = "Аптечка · выезд откроется на рассвете",
		},
	},
}
