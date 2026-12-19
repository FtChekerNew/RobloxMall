--!nonstrict
local C = require(script.Parent.Catalog)
local Events = require(script.Parent.Events)
local Loot = require(script.Parent.Loot)
local I = require(script.Parent.Inventory)
local handlers = {}
for _, actions in
	{
		require(script.Parent.Economy),
		require(script.Parent.Defense),
		require(script.Parent.Campaign),
	}
do
	for name, fn in actions do
		assert(not handlers[name], "duplicate action " .. name)
		handlers[name] = fn
	end
end
local Run = {}
Run.__index = Run
function Run.new(map)
	local slots, count = Loot.plan(map)
	local state = setmetatable({
		slots = slots,
		coreCount = count,
		depot = { wire = 0, steel = 0 },
		lost = 0,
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
	Loot.refill(state)
	return state
end
function Run:join(id)
	local existing = self.players[id]
	if existing then
		existing.online = true
		return existing
	end
	local active = self:population()
	if active >= C.maxPlayers then
		return nil, "Сервер полон"
	end
	self.players[id] = {
		id = id,
		purchases = 0,
		repairs = 0,
		hp = 100,
		unlocks = {},
		bag = {},
		down = false,
		claimed = {},
		evacuated = false,
		online = true,
	}
	return self.players[id]
end
function Run:population()
	local active, up = 0, 0
	for _, p in self.players do
		if p.online and not p.evacuated then
			active += 1
			if not p.down then
				up += 1
			end
		end
	end
	return active, up
end
function Run:step(dt, speed)
	if self.ended then
		return "closed"
	end
	local active, up = self:population()
	if active == 0 then
		return "evacuated"
	end
	if up == 0 then
		self.lost += dt
		if self.lost >= C.wipeGrace then
			return "lost"
		end
		return "rescue"
	end
	self.lost = 0
	local elapsed = math.min(dt * speed, self.left)
	self.clock += elapsed
	self.left -= elapsed
	if self.left <= 0 then
		self:phase()
		return if self.night then "night" else "dawn"
	end
	return "running"
end
function Run:damage(p, amount, now)
	if
		self.ended
		or not p
		or not p.online
		or p.down
		or p.evacuated
		or now < (p.protectedUntil or 0)
	then
		return false
	end
	p.hp = math.max(1, p.hp - amount)
	p.down = p.hp <= 1
	return true
end
function Run:leave(id)
	local p = self.players[id]
	if p then
		p.online = false
	end
end
function Run:phase()
	self.night = not self.night
	self.stunnedUntil = 0
	self.lureUntil = 0
	self.trackers = {}
	self.left = if self.night then C.night else C.day
	if not self.night then
		self.day += 1
		if self.day > C.finale then
			self.exitOpen = true
		end
		for _, p in self.players do
			p.purchases = 0
			p.repairs = 0
			p.hp = 100
			if p.down then
				for k, n in p.bag do
					p.bag[k] = math.floor(n / 2)
				end
				p.down = false
			end
		end
	end
	self.serial += 1
	self.anomaly = Events.forNight(self.day, self.night, self.map.seed)
	Loot.refill(self)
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
			I.add(p, k, n)
		end
		p.job = nil
		return true
	end
	return false
end
function Run:act(p, a, k)
	if not p or self.players[p.id] ~= p or self.ended or not p.online or p.evacuated then
		return "Забег окончен"
	end
	if p.down then
		if a == "recover" and I.has(p, "kit") then
			I.add(p, "kit", -1)
			p.down = false
			p.hp = 100
			return "Вы поднялись"
		end
		return "Нужна помощь"
	end
	local handler = handlers[a]
	if handler then
		local text, changed = handler(self, p, k)
		return text or "Недоступно", changed
	end
	return "Недоступно"
end
return Run
