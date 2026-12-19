--!nonstrict
local C = require(script.Parent.Catalog)
local I = require(script.Parent.Inventory)
local add = I.add

local Actions = {}

function Actions.meet(self, _player, k)
	if self.meeting and self.meeting.untilTime > self.clock then
		return "Точка сбора уже есть"
	end
	if k ~= "Base" and k ~= "Trader" then
		return "Нет такой точки"
	end
	local pos = if k == "Base"
		then Vector3.new(0, 3, 44)
		else self.map.nodes[self.map.vendor] + Vector3.new(-self.map.side * 17, 3, 0)
	self.meeting = {
		pos = pos,
		label = if k == "Base" then "База 01" else "Обмен 02",
		untilTime = self.clock + 35,
	}
	return "Общий сбор · " .. self.meeting.label, true
end
function Actions.story(self, p)
	local event = C.story[self.day]
	if not self.night or not event then
		return "Лифт не отвечает"
	end
	if p.claimed[self.day] then
		return "Награда уже получена"
	end
	p.claimed[self.day] = true
	p.unlocks[event.flag] = true
	add(p, event.reward, 1)
	if event.flag == "Signal" and not self.signal then
		self.signal = true
		self.armor = math.min(C.build.maxArmor, self.armor + C.build.armorGain)
	end
	return event.text, true
end
function Actions.exit(self, p)
	if not self.exitOpen then
		return "Дождитесь рассвета"
	end
	p.evacuated = true
	return "Эвакуация · смена завершена", true
end
function Actions.revive(self, p, k)
	if k and k ~= p and self.players[k.id] == k and k.down and k.online and not k.evacuated then
		k.down = false
		k.hp = 100
		return "Союзник спасён", true
	end
	return "Союзник недоступен", false
end
return Actions
