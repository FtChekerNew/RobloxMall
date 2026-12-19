--!nonstrict
-- Helpers are local to the current world. Every decorative piece stays out of the navmesh.
local M = Enum.Material

local rot = CFrame.Angles
local dark, bronze, jade, chalk, amber = "16292C", "B5814B", "1E665F", "EBDEB9", "FFC36B"
local A = {}
function A.build(map, part, sign, lamp, bind)
	local function decor(...)
		local p = part(...)
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		return p
	end
	local function disk(x, y, z, r, depth, color)
		local p =
			decor("Dial", x, y, z, depth, 2 * r, 2 * r, color, M.Metal, rot(0, math.pi / 2, 0))
		p.Shape = Enum.PartType.Cylinder
		return p
	end
	local cy = 14
	lamp(0, 9, 0, 3, amber, true)
	disk(0, cy, 0, 5.25, 0.95, bronze)
	disk(0, cy, 0, 5, 1.05, dark)
	disk(0, cy, 0, 4.76, 1.12, chalk)
	disk(0, cy, 0, 3.85, 1.15, "CFC7B2")
	disk(0, cy, 0, 3.72, 1.17, "1E3135")
	for i = 0, 47 do
		local a = i * math.pi / 24
		decor(
			"Index",
			4.29 * math.sin(a),
			cy + 4.29 * math.cos(a),
			0,
			if i % 4 == 0 then 0.2 else 0.075,
			if i % 4 == 0 then 0.68 else 0.25,
			1.19,
			dark,
			M.Metal,
			rot(0, 0, -a)
		)
	end
	local hands = {}
	for _, s in { -1, 1 } do
		local hand = decor("Hand", 0, cy, 0, 0.14, 3.2, 0.09, "E6B463", M.Neon)
		hands[s] = hand
		decor("Suspension", s * 3, 24.6, 0, 0.13, 13, 0.13, bronze, M.Metal)
		decor("Beam", 0, 19.5, s * 0.51, 10, 0.18, 0.18, bronze)
		sign("М Е Р И Д И А Н", 0, cy + 1.1, -s * 0.61, 4.9, 0.7, "1E3135", s, amber)
		sign("1986", 0, cy - 1.6, -s * 0.61, 2, 0.6, "1E3135", s, chalk)
	end
	disk(0, cy, 0, 0.34, 1.7, bronze)
	for _, s in { -1, 1 } do
		for _, d in { -1, 1 } do
			local x, z = s * 15, 6 + d * 7.5
			for _, k in
				{
					{ 1.1, 2.1, 3.1, "AE7048" },
					{ 2.1, 0.3, 3.4, bronze },
					{ 2.23, 0.12, 3.15, "403730" },
				}
			do
				decor(
					"Planter",
					x,
					k[1],
					z,
					k[2],
					k[3],
					k[3],
					k[4],
					M.Concrete,
					rot(0, 0, math.pi / 2)
				).Shape =
					Enum.PartType.Cylinder
			end
			local h = if d == s then 7 else 5
			decor("Stem", x, h / 2 + 2, z, 0.49, h, 0.46, "70513C", M.Wood, rot(0.05, 0, 0.09 * s))
			for i = 0, 10 do
				local a = i * 2.4 + s
				local spread = 1.5 + (i % 3) * 0.22
				local leaf = decor(
					"Frond",
					x + math.sin(a) * spread,
					h + 1.5 + (i % 4) * 0.39,
					z + math.cos(a) * spread,
					1.65,
					0.45,
					5.2,
					({ "477351", "31584A", "75814A", "476B42" })[i % 4 + 1],
					M.Grass,
					rot(0, a, 0) * rot(0.62 - i * 0.066, 0, 0)
				)
				local shape = Instance.new("SpecialMesh")
				shape.MeshType = Enum.MeshType.Sphere
				shape.Parent = leaf
			end
		end
		for j = 0, 6 do
			decor("Slat", s * 15, 1.97, 1.4 + j * 1.52, 3.1, 0.21, 1.39, "AC7548", M.Wood)
		end
		for _, z in { -25, 0, 25 } do
			for _, d in { -1, 1 } do
				decor(
					"ColumnFlute",
					s * 19.86,
					7.5,
					z + d * 0.68,
					0.12,
					11.7,
					0.11,
					bronze,
					M.Metal
				)
			end
			decor("Capital", s * 21, 12.95, z, 3.1, 0.25, 3.1, bronze, M.Metal)
		end
		for i = -4, 4 do
			decor("Soffit", i * 4.5, 14.7, s * 26, 0.18, 0.75, 1, bronze, M.Metal)
		end
		decor("Cornice", 0, 14.1, s * 26, 71, 0.18, 0.63, bronze, M.Metal)
		for i = 1, 3 do
			local x = s * (23 + i * 3)
			decor("Sconce", x, 11.6, s * 39, 1.0, 0.14, 0.9, "C99252", M.Metal)
		end
	end
	for i = 0, 31 do
		local a = i * math.pi / 16
		for _, r in { 6, 13.4 } do
			decor(
				"SkylightRing",
				math.sin(a) * r,
				31.12,
				math.cos(a) * r,
				r * 0.199,
				0.22,
				0.21,
				bronze,
				M.Metal,
				rot(0, a, 0)
			)
		end
		if i % 2 == 0 then
			decor(
				"SkylightRib",
				math.sin(a) * 5,
				31.45,
				math.cos(a) * 5,
				0.14,
				0.21,
				10,
				bronze,
				M.Metal,
				rot(0, a, 0)
			)
		end
	end
	-- Telescoping catwalk. Both ends are fenced until powered.
	local bx = map.nodes.crossNorth.X
	local deck, gates, panels = {}, {}, {}
	for _, s in { -1, 1 } do
		local gate = part("Gate", bx, 17.55, s * 26, 8, 3.2, 0.32, jade, M.Metal)
		local plate = sign(
			"ПУСК   /   2 ПРОВОДА",
			bx,
			17.55,
			s * 26.24,
			6.6,
			1.15,
			dark,
			-s,
			amber
		)
		table.insert(gates, gate)
		plate.Parent = gate
		local console =
			part("Motor", bx - map.side * 4.7, 17.6, s * 27, 1.4, 3.2, 1.5, bronze, M.Metal)
		bind(console, "Подать питание", "Мост · 2 провода", "bridge")
		table.insert(panels, console)
		local px = console.Position.X
		decor("Control", px, 18.19, s * 27.77, 1.22, 1.4, 0.09, dark, M.Metal)
		for i = 1, 2 do
			decor(
				"Push",
				px + (i - 1.5) * 0.51,
				18.38,
				s * 27.88,
				0.18,
				0.38,
				0.38,
				if i == 1 then "BA4935" else "96D49A",
				M.Metal,
				rot(0, math.pi / 2, 0)
			).Shape =
				Enum.PartType.Cylinder
		end
		for i = 1, 4 do
			decor("Slot", px, 16.5 + i * 0.155, s * 27.77, 0.96, 0.08, 0.08, dark)
		end
		sign("02", px, 17.81, s * 27.88, 0.74, 0.34, dark, -s, chalk)
		sign("МОСТ  /  02", bx, 22.25, s * 26, 8, 1.35, dark, -s, amber)
		for _, d in { -1, 1 } do
			decor("Portal", bx + d * 4.1, 19.12, s * 26, 0.22, 6.24, 0.24, bronze, M.Metal)
		end
	end
	for _, d in { -1, 1 } do
		for z = -24, 24, 6 do
			table.insert(
				deck,
				part("Pilot", bx + 3.68 * d, 16.42, z, 0.14, 0.4, 1.3, amber, M.Neon)
			)
		end
		table.insert(deck, part("Handrail", bx + 3.9 * d, 19, 0, 0.24, 0.24, 52, bronze, M.Metal))
		table.insert(deck, part("BridgeRail", bx + 3.9 * d, 17.4, 0, 0.2, 2.8, 52, jade, M.Glass))
	end
	for i = 1, 13 do
		table.insert(
			deck,
			part(
				"Deck",
				bx,
				15.7,
				-28 + i * 4,
				8,
				0.6,
				4,
				if i % 2 == 0 then "6E8682" else "819693",
				M.DiamondPlate
			)
		)
	end
	local opened = nil
	local last = -1
	return function(run)
		local sec = math.ceil(run.left)
		if last ~= sec then
			last = sec
			local a = math.pi * 2 * sec / 60
			for s, p in hands do
				p.CFrame = CFrame.new(0, cy, -s * 0.75) * rot(0, 0, s * a) * CFrame.new(0, 1.55, 0)
			end
		end
		if opened == run.bridge then
			return
		end
		opened = run.bridge
		for _, p in gates do
			p.CanCollide = not opened
			if opened then
				p.Sign:Destroy()
			end
			p.Transparency = if opened then 1 else 0
		end
		for _, p in panels do
			local q = p:FindFirstChild("bridge")
			if q then
				q.Enabled = not opened
			end
			p.Color = Color3.fromHex(if opened then "5CD4AE" else "FF9F34")
		end
		for _, p in deck do
			p.Transparency = if opened then (if p.Name == "BridgeRail" then 0.52 else 0) else 1
			p.CanCollide = opened and p.Name ~= "Pilot"
			p.CanQuery = opened
		end
	end
end
function A.window(shop, x, y, s, width, col, part, sign)
	local z = s * 43
	local function prop(...)
		local p = part(...)
		p.CanCollide = false
		return p
	end
	local w = math.min(width - 1, 15)
	prop("Showcase", x, y + 1.25, z, w, 2.5, 2.8, dark)
	prop("Trim", x, y + 2.6, z, w, 0.16, 2.9, bronze)
	local title = ({
		Clinic = "24   /   ПОМОЩЬ",
		Works = "ИНСТРУМЕНТ",
		Radio = "СТЕРЕО",
		Optics = "ОПТИКА   /   ЛИНЗЫ",
		Base = "РЕЗЕРВ",
	})[shop] or shop
	sign(title, x, y + 8.6, z, math.min(w, 12), 1.45, col, s, chalk)
	for i = -1, 1 do
		local px = x + i * 3.2
		if shop == "Clinic" then
			prop("Kit", px, y + 3.65, z, 2.75, 2, 1.6, "CE5549")
			prop("Plus", px, y + 3.65, z - s * 0.85, 1.15, 0.28, 0.1, chalk)
			prop("Plus", px, y + 3.65, z - s * 0.85, 0.28, 1.15, 0.1, chalk)
		elseif shop == "Optics" then
			prop("Stand", px, y + 3.4, z, 0.45, 1.8, 0.45, dark, M.Metal)
			prop(
				"LensRing",
				px,
				y + 4.9,
				z,
				0.55,
				2.1,
				2.1,
				bronze,
				M.Metal,
				rot(0, math.pi / 2, 0)
			).Shape =
				Enum.PartType.Cylinder
			local glass = prop(
				"LensGlass",
				px,
				y + 4.9,
				z - s * 0.12,
				0.42,
				1.65,
				1.65,
				"8ED4E6",
				M.Glass,
				rot(0, math.pi / 2, 0)
			)
			glass.Shape = Enum.PartType.Cylinder
			glass.Transparency = 0.25
		elseif shop == "Radio" then
			prop("Stack", px, y + 4.8, z, 2.9, 4.3, 1.9, "78472D", M.Wood)
			for j = 1, 2 do
				prop(
					"Driver",
					px,
					y + 2.1 + j * 1.68,
					z - s,
					0.22,
					1.46,
					1.46,
					dark,
					M.Metal,
					rot(0, math.pi / 2, 0)
				).Shape =
					Enum.PartType.Cylinder
			end
		else
			prop("Case", px, y + 3.8, z, 2.98, 2.32, 2, col, M.Metal)
			prop("Catch", px, y + 3.8, z - s * 1.03, 1.21, 0.56, 0.14, bronze, M.Metal)
			prop("Band", px, y + 4.26, z, 3, 0.18, 2.05, dark)
		end
	end
end
return A
