--!nonstrict
local C = require(script.Parent.Catalog)
local Run = {}
Run.__index = Run
function Run.new(map)
	return setmetatable({
		map = map,
		players = {},
		money = 0,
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
		or { bag = {}, down = false, claimed = false, online = true }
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
	self.left = if self.night then C.night else C.day
	if not self.night then
		self.day += 1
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
	if self.ended or not p.online then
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
	elseif a == "story" then
		if not self.night or self.day ~= C.story.night then
			return "Лифт откроется в ночь 5"
		end
		if p.claimed then
			return "Пропуск уже получен"
		end
		p.claimed = true
		add(p, C.story.reward, 1)
		return "Этаж −1 · пропуск и реле", true
	elseif a == "revive" then
		if k and k.down and k.online then
			k.down = false
			return "Союзник спасён", true
		end
	end
	return "Недоступно"
end
return Run
