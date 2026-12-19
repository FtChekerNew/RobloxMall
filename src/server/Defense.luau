--!nonstrict
local C = require(script.Parent.Catalog)
local I = require(script.Parent.Inventory)
local add = I.add
local has = I.has
local Actions = {}
-- Contributions are irrevocable and can only buy team improvements.
local function spend(state, p, item, n)
	local fromDepot = math.min(n, state.depot[item])
	if (p.bag[item] or 0) + fromDepot < n then
		return false
	end
	state.depot[item] -= fromDepot
	add(p, item, fromDepot - n)
	return true
end
function Actions.armor(self, p)
	local b = C.build
	if self.armor >= b.maxArmor then
		return "Максимум"
	end
	if not spend(self, p, "steel", 1) then
		if p.repairs >= C.daily.cashRepairs then
			return "Дальше нужна сталь"
		end
		if self.money < b.armorCost then
			return "Нужна сталь или " .. b.armorCost .. " монет"
		end
		self.money -= b.armorCost
		p.repairs += 1
	end
	self.armor = math.min(b.maxArmor, self.armor + b.armorGain)
	return "Ставни усилены"
end
function Actions.bridge(self, p)
	if self.bridge then
		return "Мост уже открыт"
	end
	if not spend(self, p, "wire", C.build.bridgeWire) then
		return "Нужно 2 провода"
	end

	self.bridge = true
	table.insert(self.map.edges, self.map.shortcut)
	return "Мост открыт · короткий путь на 02", true
end
function Actions.donate(self, p)
	local item = p.selected
	if (item ~= "steel" and item ~= "wire") or not has(p, item) then
		return "Выберите провод или сталь"
	end
	add(p, item, -1)
	self.depot[item] += 1
	return "На стройку · " .. C.items[item][1], true
end
function Actions.alarm(self, p)
	if self.alarm then
		return "Датчик установлен"
	end
	if not has(p, "sensor") then
		return "Соберите датчик"
	end
	add(p, "sensor", -1)
	self.alarm = true
	return "Датчик включён"
end
function Actions.lure(self, p)
	if not self.night or self.day < 3 then
		return "Нет угрозы"
	end
	if self.clock < self.lureUntil then
		return "Сигнал уже идёт"
	end
	if not has(p, "fixed") then
		return "Нужен приёмник"
	end
	add(p, "fixed", -1)
	self.lureUntil = self.clock + 20
	return "Приманка включена · 20 с", true
end
function Actions.pulse(self, p)
	if not self.night or self.day < 3 then
		return "Нет угрозы"
	end
	if self.clock < self.stunnedUntil then
		return "Импульс уже активен"
	end
	if not has(p, "core") then
		return "Нужно ночное реле"
	end
	add(p, "core", -1)
	local bonus = if self.anomaly then self.anomaly.pulseBonus else 0
	self.stunnedUntil = self.clock + 12 + bonus
	return if bonus > 0
		then "Импульс · " .. (12 + bonus) .. " с (скачок эфира)"
		else "Импульс · 12 секунд на отход",
		true
end
return Actions
