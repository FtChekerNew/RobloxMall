--!nonstrict
local C = require(script.Parent.Catalog)
local I = require(script.Parent.Inventory)
local add = I.add
local has = I.has
local Actions = {}

function Actions.take(self, p, k)
	local item = self.loot[k]
	if not item then
		return "Уже забрали"
	end
	self.loot[k] = nil
	add(p, item, 1)
	return "+ " .. C.items[item][1], true
end
function Actions.sell(self, p, k)
	if not C.items[k] or not has(p, k) then
		return "Нет предмета"
	end
	add(p, k, -1)
	self.money += C.items[k][2]
	return "В кассу +" .. C.items[k][2]
end
function Actions.buy(self, p)
	if p.purchases >= C.daily.purchases then
		return "Личный лимит · до рассвета"
	end
	local v = C.vendors[self.map.offer]
	local price = v.price + self.map.markup
	if self.money < price then
		return "Нужно " .. price
	end
	self.money -= price
	p.purchases += 1
	add(p, v.offer, 1)
	return "+ " .. C.items[v.offer][1]
end
function Actions.craft(self, p, k)
	if p.job then
		return "Станок занят"
	end
	local r = C.recipes[k]
	if not r then
		return "Нет рецепта"
	end
	if r.requires and not p.unlocks[r.requires] then
		return "Чертёж у лифта · ночь 5"
	end
	for item, n in r.need do
		if not has(p, item, n) then
			return "Нужно " .. C.items[item][1] .. " ×" .. n
		end
	end
	for item, n in r.need do
		add(p, item, -n)
	end
	p.job = { id = k, at = self.clock + r.time }
	return r.label .. " · " .. r.time .. " с"
end
function Actions.stash(_state, p)
	local item = if p.selected and has(p, p.selected) then p.selected else nil
	local saved = p.saved
	if not saved and not item then
		return "Нечего положить"
	end
	if saved then
		add(p, saved, 1)
	end
	if item and item ~= saved then
		add(p, item, -1)
		p.saved = item
	else
		p.saved = nil
	end
	return if p.saved then "В сейфе · " .. C.items[p.saved][1] else "Сейф пуст"
end
return Actions
