--!nonstrict
local C = require(script.Parent.Catalog)
local art = require(script.Parent.Atrium)
local lane = require(script.Parent.ServiceLane)
local L = game:GetService("Lighting")
local V = Vector3.new
local CF = CFrame.new
local M = Enum.Material
local cream, dark, teal, gold, white = "CFCFC8", "18242A", "1B5E63", "D89A4B", "EAF0F2"
local function ingredients(items)
	local list = {}
	for key, n in items do
		table.insert(list, C.items[key][1] .. (if n > 1 then " ×" .. n else ""))
	end
	table.sort(list)
	return table.concat(list, " + ")
end
local function build(run, bind)
	local root = Instance.new("Model")
	root.Name = "Meridian"
	root.Parent = workspace
	local lamps, shutters = {}, {}
	local function part(name, x, y, z, w, h, d, c, mat, rot)
		local p = Instance.new("Part")
		p.Name = name
		p.Anchored = true
		p.Size = V(w, h, d)
		p.CFrame = CF(x, y, z) * (rot or CF())
		p.Material = mat or M.SmoothPlastic
		p.Color = Color3.fromHex(c)
		p.Parent = root
		return p
	end
	local function sign(str, x, y, z, w, h, c, s, fg, angle)
		local p = part(
			"Sign",
			x,
			y,
			z,
			w,
			h,
			0.14,
			c,
			nil,
			CFrame.Angles(0, angle or (s == 1 and 0 or math.pi), 0)
		)
		p.CanCollide = false
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.CanvasSize = Vector2.new(w * 46, h * 46)
		gui.LightInfluence = 0.15
		gui.Parent = p
		local t = Instance.new("TextLabel")
		t.Size = UDim2.fromScale(0.91, 0.82)
		t.Position = UDim2.fromScale(0.045, 0.09)
		t.BackgroundTransparency = 1
		t.Text = str
		t.TextScaled = true
		t.Font = Enum.Font.GothamBold
		t.TextColor3 = Color3.fromHex(fg or white)
		t.Parent = gui
		return p
	end
	local function lamp(x, y, z, w, c, emergency)
		local p = part("Strip", x, y, z, w, 0.14, 0.36, c, M.Neon)
		p.CanCollide = false
		local l = Instance.new("PointLight")
		l.Range = if emergency then 24 else 26
		l.Color = p.Color
		l.Shadows = emergency == true
		l.Parent = p
		lamps[l] = { p = p, emergency = if emergency then 1 else 0, dayColor = p.Color }
	end
	local side = run.map.side
	lane.build(run.map, part, sign, lamp, bind)
	part("Tile", 0, -0.55, 0, 72, 1, 80, "CACBC4", M.Marble)
	for i = -8, 8 do
		part("Joint", i * 4, -0.04, 0, 0.035, 0.02, 80, "9DA19C")
	end
	for i = -9, 9 do
		part("Joint", 0, -0.04, i * 4, 72, 0.02, 0.035, "9DA19C")
	end
	for _, s in { -1, 1 } do
		if s == -side then
			lane.portal(
				part,
				sign,
				36.5 * s,
				-40,
				40,
				35,
				run.map.nodes.hatch,
				"03   /   СКЛАД"
			)
		else
			part("Wall", s * 36.5, 17, 0, 1, 36, 82, cream)
		end
		for _, z in { -25, 0, 25 } do
			part("Column", s * 21, 16, z, 2.2, 32, 2.2, cream, M.Concrete)
			for _, y in { 1, 14, 17, 30 } do
				part("Cuff", s * 21, y, z, 2.4, 1.3, 2.4, teal, M.Metal)
			end
		end
		part("Gallery", 0, 15.5, s * 33, 72, 1, 14, cream, M.Marble)
		part("Fascia", 0, 15, s * 26, 72, 1.8, 0.4, teal)
		local bx = run.map.nodes.crossNorth.X
		for _, d in { -1, 1 } do
			local edge = bx + d * 4
			local center = (edge + d * 21) / 2
			local width = math.abs(edge - d * 21)
			part("Rail", center, 19, s * 26, width, 0.32, 0.38, dark)
			local glass = part("Guard", center, 17.5, s * 26, width, 3, 0.12, teal, M.Glass)
			glass.Transparency = 0.52
			for j = 0, math.floor(width / 4) do
				part("Post", edge + d * j * 4, 17.5, s * 26, 0.18, 3, 0.18, teal)
			end
		end
		for _, x in { -14, 14 } do
			lamp(x, 14, s * 33, 8, white, false)
			lamp(x, 30, s * 33, 8, white, false)
		end
		part("Return", s * 6, 0, s * 20, 0.32, 0.04, 39, teal)
		for z = -36, 36, 8 do
			part("Guide", s * 8, 0.02, z, 0.3, 0.04, 2, "C89852", M.SmoothPlastic).CanCollide =
				false
		end
	end
	part("Bridge", -side * 29, 15.5, 0, 14, 1, 52, cream)
	part("Guard", -side * 22, 17.5, 0, 0.3, 3, 52, teal, M.Glass).Transparency = 0.45
	part("Rail", -side * 22, 19, 0, 0.5, 0.3, 52, dark)
	part("Landing", side * 29, 15.5, -20, 14, 1, 12, cream)
	local slope = CFrame.Angles(math.atan(16 / 36), 0, 0)
	part("Escalator", side * 29, 7.53, 4, 13.8, 1, 39.6, dark, M.DiamondPlate, slope)
	for i = 0, 35 do
		local p = part(
			"Tread",
			side * 29,
			(i + 0.5) * 16 / 36,
			21.5 - i,
			12,
			0.12,
			1,
			if i % 6 == 0 then "AD9047" else "546369",
			M.Metal
		)
		p.CanCollide = false
	end
	for _, dx in { -6.3, 6.3 } do
		part("Side", side * 29 + dx, 9.3, 4, 0.65, 2.6, 39.5, teal, M.Metal, slope)
		part("Grip", side * 29 + dx, 10.8, 4, 0.8, 0.32, 39.6, dark, nil, slope)
	end
	sign("02   ↑   РЫНОК", side * 29, 7, 21, 12, 2, teal, -1)
	part("Ceiling", 0, 33, 0, 72, 1, 82, "A9ADA8", M.Concrete)
	for i = 0, 31 do
		local a = i * math.pi / 16
		for _, r in { 10, 17 } do
			part(
				"Oculus",
				math.sin(a) * r,
				31,
				math.cos(a) * r,
				r * 0.2,
				0.75,
				0.65,
				if r == 10 then "B5814B" else teal,
				M.Metal,
				CFrame.Angles(0, a, 0)
			)
		end
		if i % 2 == 0 then
			part(
				"Rib",
				math.sin(a) * 13.5,
				31.4,
				math.cos(a) * 13.5,
				0.32,
				0.45,
				7,
				dark,
				nil,
				CFrame.Angles(0, a, 0)
			)
		end
	end
	local sky =
		part("Sky", 0, 32, 0, 0.4, 34, 34, "C4E8EB", M.Glass, CFrame.Angles(0, 0, math.pi / 2))
	sky.Shape = Enum.PartType.Cylinder
	for _, s in { -1, 1 } do
		lamp(s * 7, 30, 0, 7, white, false)
		part("Cable", s * 6, 23, 0, 0.1, 15, 0.1, dark)
		sign("М Е Р И Д И А Н", 0, 21, s * 0.15, 18, 3, dark, s, gold)
	end
	for _, d in { -1, 1 } do
		local x = d * 15
		part("Seat", x, 1, 6, 3, 1.8, 11, "925734", M.WoodPlanks)
		part("Back", x + d * 1.35, 2.6, 6, 0.35, 1.6, 11, "9F6542", M.WoodPlanks)
		local board = part("Map", x, 4, -12, 6, 8, 1, dark)
		bind(
			board,
			"Общий сбор",
			if d == 1 then "Убежище · 01" else "Торговец · 02",
			"meet",
			if d == 1 then "Base" else "Trader"
		)
		sign("МЕРИДИАН", x, 7, -11.4, 5.6, 1, teal, -1)
		sign("02    ОБМЕН", x, 5, -11.4, 5.6, 1, dark, -1, gold)
		sign("01    БАЗА", x, 3.6, -11.4, 5.6, 1, teal, -1)
		part("Tape", x, 2, -11.4, 5, 0.65, 0.1, "736F59", M.Fabric, CFrame.Angles(0, 0, 0.1))
	end
	local lift = part("Lift", -side * 35, 5, 0, 2, 10, 12, dark, M.Metal)
	for _, s in { -1, 1 } do
		part("Door", -side * 33.9, 4.6, s * 2.35, 0.2, 9, 4.6, "697774", M.Metal)
	end
	sign(
		"ГРУЗОВОЙ   −1",
		-side * 33.7,
		10,
		0,
		11,
		1.6,
		dark,
		1,
		gold,
		-side * math.pi / 2
	)
	bind(lift, "Вызвать", "Лифт −1", "story")
	local boarding = part("Boarding", -side * 34.8, 3, 10, 1.6, 6, 5, teal)
	sign("ВЫЕЗД", -side * 33.9, 5, 10, 5, 1.5, dark, 1, gold, -side * math.pi / 2)
	bind(boarding, "Эвакуироваться", "После ночи 15", "exit")
	local transmitter = part("Transmitter", 14, 3, 47, 5, 6, 3, dark, M.Metal)
	sign("ЭФИР", 14, 5, 45.4, 4, 1.5, teal, 1, white)
	for i = 1, 7 do
		part("Vent", 12 + i * 0.5, 2.4, 45.43, 0.2, 2, 0.22, "788886", M.Metal)
	end
	bind(
		transmitter,
		"Отвлечь на 20 с",
		"Приёмник → сигнал в приёмке",
		"lure"
	)
	local locker = part("Locker", -14, 3, 47, 5, 6, 3, teal, M.Metal)
	sign("СЕЙФ", -14, 5, 45.4, 4, 1.5, dark, 1, gold)
	bind(locker, "Обменять", "Один личный слот", "stash")
	local function shelf(x, y, z, id, col)
		part("Shelf", x, y + 3, z, 7, 6, 0.45, dark)
		for j = 0, 2 do
			part("Shelf", x, y + 0.6 + j * 1.9, z, 7, 0.2, 2, cream)
			for i = -1, 1 do
				local a, b = x + i * 2.1, y + 1.4 + j * 1.9
				if id == "Radio" then
					part("Speaker", a, b, z, 1.8, 1.4, 1.4, "364047")
					part(
						"Cone",
						a,
						b,
						z,
						1.6,
						1,
						1,
						"101B23",
						M.Metal,
						CFrame.Angles(0, math.pi / 2, 0)
					).Shape =
						Enum.PartType.Cylinder
				elseif id == "Clinic" then
					part("Bottle", a, b, z, 0.95, 1.25, 0.95, white)
					part("Label", a, b, z, 1, 0.48, 1, col)
				else
					part("Case", a, b, z, 1.9, 1.2, 1.3, "A87B53", M.Wood)
					part("Tape", a, b, z, 0.32, 1.26, 1.36, col)
				end
			end
		end
	end

	for _, r in run.map.rooms do
		local x, y, s = r.x, r.y, r.z
		local shop = C.shops[r.id]
		local col = if shop then shop.color else teal
		local name = if shop then shop.name else "01   /   УБЕЖИЩЕ"
		part(
			"Floor",
			0,
			y - 0.5,
			s * 54,
			72,
			1,
			28,
			if r.id == "Works" then "8A8171" else cream,
			M.Concrete
		)
		part("Wall", 0, y + 8, s * 68, 72, 16, 1, cream)
		if y == 16 then
			part("Roof", 0, 32.5, s * 54, 72, 1, 28, cream)
		end
		for _, d in { -1, 1 } do
			if d == -side and s == -1 and y == 0 then
				lane.portal(
					part,
					sign,
					36 * d,
					-68,
					-40,
					16,
					run.map.nodes.dock,
					"03   /   ПРИЁМКА"
				)
			else
				part("Wall", 36 * d, y + 8, s * 54, 1, 16, 28, cream)
			end
			local w = 29 - x * d
			local mid = x + d * (7 + w / 2)
			art.window(r.id, mid, y, s, w, col, part, sign)
			part("Window", mid, y + 6, s * 40, w, 10, 0.4, "679496", M.Glass).Transparency = 0.73
			part("Plinth", mid, y + 1, s * 40, w, 2, 1.3, col)
			for i = 0, 3 do
				part("Frame", x + d * (7 + i * w / 4), y + 6, s * 40, 0.35, 12, 0.85, dark)
			end
			shelf(x + d * 11, y, s * 61, r.id, col)
			lamp(x + d * 12, y + 13, s * 53, 8, white, false)
			lamp(x + d * 6, y + 9.7, s * 39, 2, gold, true)
		end
		part("Header", 0, y + 13, s * 40, 72, 5, 1, col)
		for i = -17, 17 do
			part("Slats", 2 * i, y + 13, s * 39.4, 0.15, 4.7, 0.3, dark)
		end
		sign(name, x, y + 13, s * 39, 26, 4.2, dark, s)
		part("Counter", x, y + 1.55, s * 54, 18, 3.1, 3, col)
		part("Worktop", x, y + 3.2, s * 54, 18.3, 0.24, 3.3, cream)
		if shop then
			local clinic = r.id == "Clinic"
			local radio = r.id == "Radio"
			part("Feature", 0, y + 6.5, s * 67, 71, 13, 1, col)
			part("Stripe", 0, y + 3, s * 66.3, 71, 0.34, 0.25, white)
			sign(name, x, y + 9, s * 65, 21, 3.8, dark, s)
			local aisle = if clinic
				then "ПЕРВАЯ ПОМОЩЬ"
				elseif radio then "АУДИО"
				else "ИНСТРУМЕНТЫ"
			sign(aisle, x, y + 1.6, s * 52.4, 15, 1.8, dark, s, gold)
			for _, d in { -1, 1 } do
				local px = x + d * 17
				part("Display", px, y + 4.8, s * 55, 6, 9, 0.5, col)
				if clinic then
					part("Cross", px, y + 6, s * 54.5, 4, 1, 0.25, white)
					part("Cross", px, y + 6, s * 54.5, 1, 4, 0.25, white)
				elseif radio then
					for j = -2, 2 do
						part("Wave", px + j, y + 5, s * 54.5, 0.5, 2 + (j + 3) % 3, 0.3, gold)
					end
				else
					for j = 0, 3 do
						part("Crate", px, y + 1 + j * 2, s * 53, 5, 1.96, 3, "956442", M.WoodPlanks)
					end
				end
				sign(if d == 1 then "02" else "01", px, y + 2, s * 54.4, 5, 2, dark, s)
				shelf(d * 27, y, s * 51, r.id, col)
			end
		else
			for _, d in { -1, 1 } do
				sign("01", d * 10, 6.6, 39.2, 5.5, 4, teal, 1, white)
				sign("УБЕЖИЩЕ", d * 10, 3.8, 39.2, 5.5, 1.35, dark, 1, gold)
			end
			local bin = part("Supply", -13, 3, 54, 4, 3, 2, teal)
			bind(
				bin,
				"Внести для команды",
				"Сталь или провод · стройка",
				"donate"
			)
			local tech = part("RelayBench", 13, 3, 54, 4, 3, 2, dark)
			local bp = C.recipes.relay
			bind(
				tech,
				bp.label .. " · " .. bp.time .. " с",
				ingredients(bp.need) .. " · чертёж 05",
				"craft",
				"relay"
			)
			for i, key in C.stations do
				local bx = (i - 2) * 6
				local b = part("Bench", bx, 4, 54, 4, 1.5, 2, dark)
				local recipe = C.recipes[key]
				sign(recipe.label, bx, 4, 52.95, 4, 1.2, dark, 1, gold)
				bind(
					b,
					recipe.label .. " · " .. recipe.time .. " с",
					ingredients(recipe.need) .. " → " .. ingredients(recipe.give),
					"craft",
					key
				)
			end
			for i = 1, 9 do
				table.insert(
					shutters,
					part("Shutter", 0, 10.5 - i * 0.6, 40, 13.7, 0.56, 0.45, "526B69", M.Metal)
				)
			end
			for _, d in { -1, 1 } do
				local box = part("Control", d * 8, 3.4, 42, 2, 3, 1, gold)
				bind(
					box,
					if d == 1 then "Усилить" else "Установить",
					if d == 1 then "Сталь / 10 монет" else "Датчик",
					if d == 1 then "armor" else "alarm"
				)
			end
			sign("ВЕРСТАК   /   01", 0, 8, 61, 19, 3, dark, 1)
		end
	end
	local s = if run.map.vendor == "north" then -1 else 1
	local v = C.vendors[run.map.offer]
	local vx = -side * 17
	part("Kiosk", vx, 17.5, s * 28.5, 12, 3, 4, dark)
	sign(v.name .. "   /   ОБМЕН", vx, 22, s * 28.5, 13, 2, dark, s, gold)
	for _, d in { -1, 1 } do
		part("Frame", vx + d * 5.8, 19, s * 28.5, 0.3, 6, 0.3, gold)
	end
	local sell = part("Scale", vx - 3, 19.5, s * 28.5, 4, 1, 3, teal)
	bind(sell, "Продать", "Выбранный предмет", "sell")
	bind(
		part("Till", vx + 3, 19.5, s * 28.5, 3, 1, 3, gold),
		"Купить",
		C.items[v.offer][1] .. " · " .. (v.price + run.map.markup),
		"buy"
	)
	for _, d in { -1, 1 } do
		sign(
			if s == 1 then "ОБМЕН   ↑   ЮГ" else "ОБМЕН   ↑   СЕВЕР",
			side * 28,
			22,
			-23 + d * 0.1,
			13,
			2,
			dark,
			d,
			gold
		)
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = V(8, 0.3, 5)
	spawn.Position = V(0, 0.1, 46)
	spawn.Transparency = 1
	spawn.Duration = 0
	spawn.Parent = root
	local drops = Instance.new("Folder")
	drops.Name = "Goods"
	drops.Parent = root
	local refreshWings = if run.map.preview
		then require(script.Parent.WingWorld)(run, root, part, sign, bind)
		else function() end
	local updateArt = art.build(run.map, part, sign, lamp, bind)
	-- Atmospheric post-processing grounded in 3008 / 99 Nights / A Dusty Trip gameplay frames.
	local atmo = L:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmo.Parent = L
	local bloom = L:FindFirstChildOfClass("BloomEffect") or Instance.new("BloomEffect")
	bloom.Threshold = 1.25
	bloom.Size = 16
	bloom.Parent = L
	local cc = L:FindFirstChildOfClass("ColorCorrectionEffect")
		or Instance.new("ColorCorrectionEffect")
	cc.Parent = L
	-- Warm "campfire" safe-zone heart inside Base (99 Nights contrast against cold dark mall).
	local hearth = part("BaseHearth", 0, 9.6, 44.5, 4.2, 0.24, 0.9, "FFA852", M.Neon)
	hearth.CanCollide = false
	hearth.Transparency = 0.25
	local hearthLight = Instance.new("PointLight")
	hearthLight.Color = Color3.fromHex("FF9E44")
	hearthLight.Range = 36
	hearthLight.Brightness = 0.45
	hearthLight.Shadows = true
	hearthLight.Parent = hearth
	L.GlobalShadows = true
	L.ShadowSoftness = 0.35
	L.EnvironmentDiffuseScale = 0.55
	L.EnvironmentSpecularScale = 0.50
	local function phase()
		local night = run.night
		sky.Color = Color3.fromHex(if night then "0B121B" else "C8DCE3")
		sky.Transparency = if night then 0.22 else 0.12
		if boarding:FindFirstChild("exit") then
			boarding.exit.Enabled = run.exitOpen
		end
		boarding.Color = Color3.fromHex(if run.exitOpen then gold else teal)
		if lift:FindFirstChild("story") then
			lift.story.Enabled = night and C.story[run.day] ~= nil
		end
		local anomaly = run.anomaly
		L.ExposureCompensation = if anomaly then anomaly.exposure elseif night then -0.28 else -0.18
		L.ClockTime = if night then 0.6 else 14.0
		L.Ambient = Color3.fromRGB(
			if night then 18 else 116,
			if night then 24 else 126,
			if night then 38 else 134
		)
		L.OutdoorAmbient = Color3.fromRGB(
			if night then 12 else 108,
			if night then 18 else 120,
			if night then 30 else 132
		)
		L.Brightness = if night then 0.16 else 2.4
		atmo.Density = if anomaly then anomaly.atmoDensity elseif night then 0.48 else 0.28
		atmo.Offset = if night then 0.06 else 0.18
		atmo.Color = Color3.fromHex(if night then "0E1826" else "CDD8DF")
		atmo.Decay = Color3.fromHex(if night then "050910" else "8D9FA9")
		atmo.Glare = if night then 0.06 else 0.08
		atmo.Haze = if night then 2.0 else 1.15
		bloom.Intensity = if night then 0.14 else 0.10
		cc.Contrast = if night then 0.16 else 0.08
		cc.Saturation = if night then -0.14 else -0.06
		cc.TintColor = Color3.fromHex(if night then "C7D8EB" else "F5F7F8")
		hearthLight.Brightness = if night then 1.85 else 0.35
		hearthLight.Range = if night then 36 else 26
		for l, info in lamps do
			if night then
				if info.emergency == 1 then
					l.Enabled = true
					l.Brightness = 0.38
					l.Range = 24
					l.Color = Color3.fromHex("E09A50")
					info.p.Color = Color3.fromHex("CC8440")
					info.p.Material = M.Neon
				else
					l.Enabled = true
					l.Brightness = 0.04
					l.Range = 14
					l.Color = Color3.fromHex("2A3945")
					info.p.Color = Color3.fromHex("263038")
					info.p.Material = M.SmoothPlastic
				end
			else
				l.Enabled = true
				l.Brightness = 0.42
				l.Range = 28
				l.Color = info.dayColor
				info.p.Color = info.dayColor
				info.p.Material = M.Neon
			end
		end
		drops:ClearAllChildren()
		refreshWings()
		for i = 1, run.coreCount do
			local spot = run.slots[i]
			local key = run.serial * #run.slots + i
			local item = run.loot[key]
			if not item then
				continue
			end
			local p = part(
				"Item",
				spot.x,
				spot.y,
				spot.z,
				2.4,
				1.35,
				1.6,
				if night
					then "5DAFA3"
					elseif item == "kit" then "A22F28"
					elseif item == "radio" then dark
					else gold,
				M.Metal
			)
			p.Parent = drops
			local function detail(dx, dy, w, h, c)
				local q = part("Detail", spot.x + dx, spot.y + dy, spot.z, w, h, 1.67, c)
				q.CanCollide = false
				q.Parent = p
			end
			if item == "kit" then
				detail(0, 0, 0.26, 1, white)
				detail(0, 0, 1, 0.26, white)
			elseif item == "radio" then
				detail(0.5, 0.2, 0.9, 0.28, gold)
				for j = 1, 4 do
					detail(-1 + j * 0.2, 0, 0.08, 1, cream)
				end
			else
				detail(0, 0, 0.45, 1.39, dark)
			end
			local tag = sign(
				C.items[item][1],
				spot.x,
				spot.y - 0.52,
				spot.z - math.sign(spot.z) * 0.9,
				2.4,
				0.48,
				dark,
				math.sign(spot.z),
				white
			)
			tag.Parent = p
			bind(p, "Забрать", C.items[item][1] .. " · " .. C.items[item][2], "take", key)
		end
	end
	phase()
	updateArt(run)
	return {
		root = root,
		phase = phase,
		update = function()
			updateArt(run)
			for i, p in shutters do
				p.Transparency = if i <= (if run.night then 3 else 1) + run.armor / 25 then 0 else 1
				p.CanCollide = false
			end
			-- Gentle breathing warmth inside the Base safe zone at night.
			if run.night then
				hearthLight.Brightness = 1.75 + math.sin(os.clock() * 2.2) * 0.18
			end
		end,
	}
end
return build
