--!nonstrict
local C = require(script.Parent.Catalog)
local Run = {}
Run.__index = Run
function Run.new(map)
	return setmetatable({
		map = map,
		players = {},
		money = 0,
		clock = 0,
		exitOpen = false,
		signal = false,
		bridge = false,
		stunnedUntil = 0,
		lureUntil = 0,
		trackers = {},
		armor = 0,
		alarm = false,
		night = false,
		day = 1,
		left = C.day,
		loot = {},
		serial = 0,
		ended = false,
	}, Run)
end
function Run:join(id)
	self.players[id] = self.players[id]
		or { bag = {}, down = false, claimed = {}, evacuated = false, online = true }
	self.players[id].online = true
	return self.players[id]
end
local function add(p, k, n)
	p.bag[k] = (p.bag[k] or 0) + n
end
local function has(p, k, n)
	return (p.bag[k] or 0) >= (n or 1)
end
function Run:phase()
	self.night = not self.night
	self.stunnedUntil = 0
	self.lureUntil = 0
	self.trackers = {}
	self.left = if self.night then C.night else C.day
	if not self.night then
		self.day += 1
		if self.day >= 16 then
			self.exitOpen = true
		end
		for _, p in self.players do
			if p.down then
				for k, n in p.bag do
					p.bag[k] = math.floor(n / 2)
				end
				p.down = false
			end
		end
	end
	self.loot = {}
	self.serial += 1
end
function Run:warning()
	if not self.alarm or not self.night or self.stunnedUntil > self.clock then
		return nil
	end
	local name, distance = nil, math.huge
	for kind, body in self.trackers do
		if body.Parent then
			local d = (body.Position - Vector3.new(0, 3, 40)).Magnitude
			if d < distance then
				name, distance = kind, d
			end
		end
	end
	if not name then
		return nil
	end
	return (if name == "Listener" then "Слухач" else "Смотритель")
		.. " · до ставней "
		.. math.floor(distance * 0.28)
		.. " м",
		math.floor(distance * 0.28)
end
function Run:finish(p)
	if p.job and p.job.at <= self.clock then
		for k, n in C.recipes[p.job.id].give do
			add(p, k, n)
		end
		p.job = nil
		return true
	end
	return false
end
function Run:act(p, a, k)
	if self.ended or not p.online or p.evacuated then
		return "Забег окончен"
	end
	if p.down then
		if a == "recover" and has(p, "kit") then
			add(p, "kit", -1)
			p.down = false
			return "Вы поднялись"
		end
		return "Нужна помощь"
	end
	if a == "take" then
		local item = self.loot[k]
		if not item then
			return "Уже забрали"
		end
		self.loot[k] = nil
		add(p, item, 1)
		return "+ " .. C.items[item][1], true
	elseif a == "sell" then
		if not has(p, k) then
			return "Нет предмета"
		end
		add(p, k, -1)
		self.money += C.items[k][2]
		return "В кассу +" .. C.items[k][2]
	elseif a == "buy" then
		local v = C.vendors[self.map.offer]
		local price = v.price + self.map.markup
		if self.money < price then
			return "Нужно " .. price
		end
		self.money -= price
		add(p, v.offer, 1)
		return "+ " .. C.items[v.offer][1]
	elseif a == "craft" then
		if p.job then
			return "Станок занят"
		end
		local r = C.recipes[k]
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
	elseif a == "armor" then
		if self.armor >= 150 then
			return "Максимум"
		end
		if has(p, "steel") then
			add(p, "steel", -1)
		elseif self.money >= 10 then
			self.money -= 10
		else
			return "Нужна сталь или 10 монет"
		end
		self.armor = math.min(150, self.armor + 50)
		return "Ставни усилены"
	elseif a == "alarm" then
		if self.alarm then
			return "Датчик установлен"
		end
		if not has(p, "sensor") then
			return "Соберите датчик"
		end
		add(p, "sensor", -1)
		self.alarm = true
		return "Датчик включён"
	elseif a == "meet" then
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
	elseif a == "bridge" then
		if self.bridge then
			return "Мост уже открыт"
		end
		if not has(p, "wire", 2) then
			return "Нужно 2 провода"
		end
		add(p, "wire", -2)
		self.bridge = true
		table.insert(self.map.edges, self.map.shortcut)
		return "Мост открыт · короткий путь на 02", true
	elseif a == "lure" then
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
	elseif a == "pulse" then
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
		self.stunnedUntil = self.clock + 12
		return "Импульс · 12 секунд на отход", true
	elseif a == "stash" then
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
	elseif a == "story" then
		local event = C.story[self.day]
		if not self.night or not event then
			return "Лифт не отвечает"
		end
		if p.claimed[self.day] then
			return "Награда уже получена"
		end
		p.claimed[self.day] = true
		add(p, event.reward, 1)
		if event.flag == "Signal" and not self.signal then
			self.signal = true
			self.armor = math.min(150, self.armor + 50)
		end
		return event.text, true
	elseif a == "exit" then
		if not self.exitOpen then
			return "Дождитесь рассвета"
		end
		p.evacuated = true
		return "Эвакуация · смена завершена", true
	elseif a == "revive" then
		if k and k.down and k.online then
			k.down = false
			return "Союзник спасён", true
		end
	end
	return "Недоступно"
end
return Run
