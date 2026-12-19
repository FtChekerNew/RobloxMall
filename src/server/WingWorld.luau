--!nonstrict
local Wings = require(script.Parent.Wings)
local C = require(script.Parent.Catalog)
local M = Enum.Material
local dark, cream, light = "21373B", "C6BDA8", "F2C674"
-- Domain decides which sectors are open and what can be collected. Render only those cells.
return function(run, root, part, sign, bind)
	local graph = run.map.wings
	local side = graph.side
	local half = Wings.pitch / 2
	local built = 0
	local barriers = {}
	local goods = Instance.new("Folder")
	goods.Name = "WingGoods"
	goods.Parent = root
	local function wall(t, axis, s, door)
		local offset = half * s
		local function block(along, y, height, length)
			if axis == "x" then
				return part(
					"Partition",
					t.x + offset,
					y,
					t.z + along,
					1,
					height,
					length,
					cream,
					M.Concrete
				)
			end
			return part(
				"Partition",
				t.x + along,
				y,
				t.z + offset,
				length,
				height,
				1,
				cream,
				M.Concrete
			)
		end
		if not door then
			block(0, 11, 22, Wings.pitch)
			return
		end
		for _, d in { -1, 1 } do
			block(d * (half + 9) / 2, 11, 22, half - 9)
		end
		block(0, 18, 8, 18)
	end
	local function sector(t)
		local x, z = t.x, t.z
		local style = Wings.types[t.kind]
		local col = style[2]
		part(
			"MallFloor",
			x,
			-0.55,
			z,
			Wings.pitch,
			1,
			Wings.pitch,
			if t.anchor then "C08D57" else "A9AAA0",
			M.Concrete
		)
		part("MallCeiling", x, 22.5, z, Wings.pitch, 1, Wings.pitch, "8A887B", M.Concrete)
		if t.r == 1 then
			wall(t, "z", -1, false)
		end
		wall(t, "z", 1, t.south)
		wall(t, "x", side, t.outer)
		if t.c == 1 then
			if t.r == graph.entry then
				-- ServiceLane owns the matching 10-stud door.
				for _, d in { -1, 1 } do
					part(
						"ReturnWall",
						side * 52,
						11,
						z + d * (half + 5) / 2,
						1,
						22,
						half - 5,
						cream,
						M.Concrete
					)
				end
				part("ReturnLintel", side * 52, 16, z, 1, 12, 10, cream, M.Concrete)
			else
				wall(t, "x", -side, false)
			end
		end
		local header = t.name .. "   /   " .. style[1]
		for _, d in { -1, 1 } do
			sign(header, x - side * half + d * 0.62, 17, z, 17, 3, col, -1, light, -d * math.pi / 2)
			if d == -1 and t.r == 1 then
				continue
			end
			sign(t.name, x, 16, z + d * (half - 0.6), 9, 2, col, d)
		end
		local home = if t.r == graph.entry
			then (if side == 1 then "←" else "→")
			elseif t.r < graph.entry then "ЮГ"
			else "СЕВЕР"
		for _, d in { -1, 1 } do
			sign(
				"БАЗА   "
					.. (
						if t.r == graph.entry and d == 1
							then (if side == 1 then "→" else "←")
							else home
					),
				x,
				11,
				z + d * 0.1,
				13,
				2,
				dark,
				-d,
				light
			)
		end
		for _, d in { -1, 1 } do
			local lamp = part("Canopy", x + 17 * d, 20, z, 16, 0.22, 1.2, light, M.Neon)
			lamp.CanCollide = false
			local bulb = Instance.new("PointLight")
			bulb.Color = lamp.Color
			bulb.Range = 37
			bulb.Brightness = 0.8
			bulb.Parent = lamp
			part("Guide", x + 9 * d, 0.01, z, 0.3, 0.04, Wings.pitch, "C9A95A", M.Neon).CanCollide =
				false
			if t.r == graph.entry then
				part("Spine", x, 0.015, z + 9 * d, Wings.pitch, 0.04, 0.3, "469D90", M.Neon).CanCollide =
					false
			end
		end
		local counterX = x + side * 22
		part("Outlet", counterX, 1.5, z - 22, 21, 3, 5, col)
		part("Top", counterX, 3.05, z - 22, 21.3, 0.16, 5.25, cream)
		sign(header, counterX, 6, z - 29, 23, 3, col, -1, light)
		for _, d in { -1, 1 } do
			if t.kind == 1 then
				part("Screen", x - side * 22, 10, z + 34, 30, 13, 1, dark)
				for j = 1, 3 do
					part("CinemaRow", x - side * 22, 1.8, z + 11 + j * 5, 25, 3, 2, col)
				end
			elseif t.kind == 2 then
				part("Table", x - side * 24, 2.4, z + 23 * d, 13, 0.4, 7, col)
				part("Stand", x - side * 24, 1, z + 23 * d, 2, 2.5, 2, dark)
			else
				part("Bay", x - side * 25, 4, z + 26 * d, 23, 8, 4, col)
				for h = 1, 3 do
					part("Storage", x - side * 25, 2 * h, z + 26 * d, 24, 0.25, 6, dark)
				end
			end
		end
	end
	local function refresh()
		local unlocked = run.columns
		if built < unlocked then
			-- Populate behind the previous gate, then release the whole row together.
			for i = built * Wings.depth + 1, unlocked * Wings.depth do
				sector(graph.cells[i])
			end
			for _, p in barriers do
				p:Destroy()
			end
			barriers = {}
			built = unlocked
			if built < Wings.width then
				for r = 1, Wings.depth do
					local t = graph.cells[Wings.key(built, r)]
					if t.outer then
						local x = t.x + side * half
						table.insert(
							barriers,
							part("SecurityGate", x, 7, t.z, 1.1, 14, 18, dark, M.Metal)
						)
						table.insert(
							barriers,
							sign(
								"НОЧЬ   " .. run.nextSector,
								x - side * 0.65,
								7,
								t.z,
								15,
								3,
								dark,
								-1,
								light,
								side * math.pi / 2
							)
						)
					end
				end
			end
		end
		goods:ClearAllChildren()
		for i = 1, built * Wings.depth do
			local t = graph.cells[i]
			local key = run.serial * #run.slots + run.coreCount + i
			local item = run.loot[key]
			if item then
				local p = part(
					"Supply",
					t.x + side * 22,
					3.9,
					t.z - 22,
					3,
					1.5,
					2,
					if run.night then "62D9C6" else light,
					M.Neon
				)
				p.Parent = goods
				bind(p, "Забрать", C.items[item][1] .. " · " .. t.name, "take", key)
			end
		end
	end
	return refresh
end
