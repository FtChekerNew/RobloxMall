--!nonstrict
local Players = game:GetService("Players")
local studio = game:GetService("RunService"):IsStudio()
local C = require(script.Parent.Catalog)
local I = require(script.Parent.Inventory)
local Wings = require(script.Parent.Wings)
require(script.Parent.Rules).validate(C)
local Run = require(script.Parent.Run)
local Layout = require(script.Parent.Layout)
local build = require(script.Parent.World)
local threats = require(script.Parent.Threats)
local D = require(script.Parent.Discoveries)
local run, world
local function message(pl, t)
	pl:SetAttribute("Notice", t)
	pl:SetAttribute("Stamp", workspace:GetServerTimeNow())
end
local function tell(t)
	for _, pl in Players:GetPlayers() do
		message(pl, t)
	end
end
local function refresh(pl, p)
	local k = I.select(p, false)
	pl:SetAttribute(
		"Item",
		if k then C.items[k][1] .. " ×" .. p.bag[k] .. "  ›" else "Рюкзак пуст"
	)
	pl:SetAttribute("Down", p.down)
	pl:SetAttribute("Job", if p.job then math.ceil(p.job.at - run.clock) else nil)
	local known = D.known[pl.UserId] or {}
	for key in known do
		p.unlocks[key] = true
	end
	pl:SetAttribute("Lift", known.Lift == true)
	pl:SetAttribute("Evacuated", p.evacuated)
	pl:SetAttribute("Saved", if p.saved then C.items[p.saved][1] else nil)
	pl:SetAttribute("Med", (p.bag.kit or 0) > 0)
	pl:SetAttribute("Survivor", known.Survivor == true)
end
local function stand(pl)
	local member = run.players[pl.UserId]
	if member then
		member.protectedUntil = os.clock() + 3
	end
	local h = pl.Character and pl.Character:FindFirstChildOfClass("Humanoid")
	if h then
		h.WalkSpeed = 16
		h.JumpPower = 50
		h.JumpHeight = 7.2
		h.Health = h.MaxHealth
		local q = h.RootPart and h.RootPart:FindFirstChild("Help")
		if q then
			q:Destroy()
		end
	end
end
local function bind(obj, label, title, a, k)
	local session = run
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = if a == "revive" then "Help" else a
	prompt.ObjectText = title
	prompt.ActionText = label
	prompt.RequiresLineOfSight = false
	prompt.MaxActivationDistance = 8
	prompt.HoldDuration = if a == "revive" or a == "exit" then 2 else 0.32
	prompt.Parent = obj
	prompt.Triggered:Connect(function(pl)
		local hr = pl.Character and pl.Character:FindFirstChild("HumanoidRootPart")
		local p = session.players[pl.UserId]
		if
			session ~= run
			or not obj:IsDescendantOf(workspace)
			or not prompt.Enabled
			or not hr
			or not p
			or (hr.Position - obj.Position).Magnitude > 9
			or os.clock() < (p.cool or 0)
		then
			return
		end
		p.cool = os.clock() + 0.4
		local key = k
		if a == "sell" then
			key = p.selected
		elseif a == "revive" then
			key = run.players[k.UserId]
		end
		if a == "revive" and not key then
			return
		end
		local result, ok = run:act(p, a, key)
		if ok then
			if a == "bridge" then
				world.update()
				tell(result)
			elseif a == "donate" or a == "meet" or a == "pulse" or a == "lure" then
				tell(result)
			elseif a == "take" then
				obj:Destroy()
			elseif a == "story" then
				D.unlock(pl.UserId, C.story[run.day].flag)
			elseif a == "exit" then
				D.unlock(pl.UserId, "Survivor")
				hr.Anchored = true
				pl.Character:PivotTo(CFrame.new(0, 25, 0))
			elseif a == "revive" then
				stand(k)
			end
		end
		message(pl, result)
		refresh(pl, p)
	end)
end
local function hit(hr, dmg)
	local pl = Players:GetPlayerFromCharacter(hr.Parent)
	if not pl then
		return
	end
	local p = run.players[pl.UserId]
	local h = hr.Parent:FindFirstChildOfClass("Humanoid")
	if not h or not run:damage(p, dmg, os.clock()) then
		return
	end
	h.Health = p.hp
	if p.down then
		p.down = true
		h.WalkSpeed = 0
		h.JumpPower = 0
		h.JumpHeight = 0
		bind(hr, "Поднять", pl.DisplayName, "revive", pl)
		tell(pl.DisplayName .. " нужна помощь!")
	end
end
local event = Instance.new("RemoteEvent")
event.Name = "Bag"
event.Parent = game:GetService("ReplicatedStorage")
event.OnServerEvent:Connect(function(pl)
	local p = run.players[pl.UserId]
	if not p or os.clock() < (p.nextTap or 0) then
		return
	end
	p.nextTap = os.clock() + 0.2
	if p.down then
		message(pl, run:act(p, "recover"))
		if not p.down then
			stand(pl)
		end
	else
		I.select(p, true)
	end
	refresh(pl, p)
end)
local function start()
	if world then
		run.ended = true
		world.root:Destroy()
	end
	local seed = if studio then workspace:GetAttribute("TestSeed") else nil
	local map = Layout.generate(seed or math.random(1, 999999))
	map.preview = studio and workspace:GetAttribute("GridPreview") == true
	run = Run.new(map)
	run.clock = 0
	workspace:SetAttribute("Seed", run.map.seed)
	world = build(run, bind)
	for _, pl in Players:GetPlayers() do
		if run:join(pl.UserId) then
			task.spawn(function()
				pl:LoadCharacterAsync()
			end)
		end
	end
end
local function join(pl)
	local p, reason = run:join(pl.UserId)
	if not p then
		message(pl, reason or "Сервер полон")
		return
	end
	task.spawn(D.load, pl.UserId)
	pl.CharacterAdded:Connect(function(ch)
		local current = run.players[pl.UserId]
		if current then
			current.restoring = ch
		end
		local hr = ch:WaitForChild("HumanoidRootPart", 10)
		local humanoid = ch:WaitForChild("Humanoid", 5)
		if not hr or not humanoid or ch ~= pl.Character or current ~= run.players[pl.UserId] then
			if current and current.restoring == ch then
				current.restoring = nil
			end
			return
		end
		-- Wait a tick so engine SpawnLocation placement cannot overwrite PivotTo
		-- (which would otherwise allow an instant Reset-teleport back to Base).
		task.wait()
		if current.restoring == ch then
			current.restoring = nil
		end
		if ch ~= pl.Character or current ~= run.players[pl.UserId] then
			return
		end
		humanoid.Health = current.hp
		if current.evacuated then
			hr.Anchored = true
			ch:PivotTo(CFrame.new(0, 25, 0))
		else
			ch:PivotTo(if current.lastPosition then current.lastPosition else CFrame.new(0, 4, 46))
			if current.down then
				humanoid.WalkSpeed = 0
				humanoid.JumpHeight = 0
				humanoid.JumpPower = 0
				bind(hr, "Поднять", pl.DisplayName, "revive", pl)
			end
		end
	end)
	refresh(pl, p)
end
Players.PlayerAdded:Connect(join)
start()
for _, pl in Players:GetPlayers() do
	join(pl)
end
Players.PlayerRemoving:Connect(function(pl)
	run:leave(pl.UserId)
	task.spawn(D.flush, pl.UserId)
end)
if studio then
	task.spawn(function()
		workspace:SetAttribute("Tests", require(script.Parent.Specs)())
	end)
end
while true do
	local dt = task.wait(0.2)
	local online = Players:GetPlayers()
	if #online == 0 then
		continue
	end
	local speed = if studio then math.clamp(workspace:GetAttribute("TestSpeed") or 1, 0, 100) else 1
	local transition = run:step(dt, speed)
	if transition == "lost" or transition == "evacuated" then
		start()
		tell(
			if transition == "lost"
				then "Команда пала · новый забег"
				else "Эвакуация завершена · новый забег"
		)
		continue
	end
	for _, pl in online do
		local p = run.players[pl.UserId]
		if not p then
			continue
		end
		if run:finish(p) then
			message(pl, "Заказ готов")
		end
		local ch = pl.Character
		local hr = ch and ch:FindFirstChild("HumanoidRootPart")
		local h = ch and ch:FindFirstChildOfClass("Humanoid")
		if hr and h and h.Health > 0 and not p.evacuated then
			if math.abs(h.Health - p.hp) > 0.01 then
				h.Health = p.hp
			end
			if hr.Position.Y > 0 and not p.restoring then
				p.lastPosition = hr.CFrame
			end
		end
		refresh(pl, p)
	end
	if transition == "night" or transition == "dawn" then
		world.phase()
		if run.night then
			threats(world, run, hit)
			tell(
				if C.story[run.day]
					then C.story[run.day].hint
					elseif run.day < 3 then "Тихая ночь · ищите реле"
					elseif
						run.alarm
					then "Датчик · движение у северного входа"
					else "ТЦ закрыт"
			)
		else
			for _, pl in online do
				stand(pl)
			end
			tell(
				if run.day == 16
					then "Выезд у лифта открыт · можно остаться"
					else "Рассвет · магазины пополнены"
			)
		end
	end
	world.update()
	workspace:SetAttribute(
		"Goal",
		if run.stunnedUntil > run.clock
			then "Импульс · " .. math.ceil(run.stunnedUntil - run.clock) .. " с"
			elseif run.lureUntil > run.clock then "Эфир · " .. math.ceil(
				run.lureUntil - run.clock
			) .. " с"
			elseif run.night and run.anomaly then run.anomaly.hint
			elseif run.night and C.story[run.day] then C.story[run.day].hint
			elseif
				run.exitOpen
			then "Выезд у лифта открыт · можно остаться"
			else nil
	)
	local meet = run.meeting
	if meet and meet.untilTime <= run.clock then
		run.meeting = nil
		meet = nil
	end
	workspace:SetAttribute("Meeting", if meet then meet.pos else nil)
	workspace:SetAttribute("MeetLabel", if meet then meet.label else nil)
	local radar, distance = run:warning()
	workspace:SetAttribute("ThreatMeters", distance)
	workspace:SetAttribute("PulseOn", run.stunnedUntil > run.clock)
	workspace:SetAttribute("Radar", radar)
	workspace:SetAttribute(
		"Halls",
		if run.map.preview then #Wings.openRooms(run.map.wings, run.wingNight or 0) else nil
	)
	workspace:SetAttribute("HallsTotal", if run.map.preview then #run.map.wings.rooms else nil)
	workspace:SetAttribute("NextWing", if run.map.preview then run.nextSector else nil)
	workspace:SetAttribute("SharedWire", run.depot.wire)
	workspace:SetAttribute("SharedSteel", run.depot.steel)
	workspace:SetAttribute("Night", run.night)
	workspace:SetAttribute("Day", run.day)
	workspace:SetAttribute("Left", math.ceil(run.left))
	workspace:SetAttribute("Cash", run.money)
	workspace:SetAttribute("Armor", run.armor)
	workspace:SetAttribute("Market", if run.map.vendor == "north" then "Север" else "Юг")
end
