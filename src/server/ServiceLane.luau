--!nonstrict
-- Back-of-house loop from shop 01 to atrium. Use graph ports as the only door anchors.
local M = Enum.Material
local lane = {}
local wall = "AEAFA3"
local dark = "1A2B31"
local accent = "E7A449"
local function segment(part, x, z1, z2, h)
	if z2 > z1 then
		part("UtilityWall", x, h / 2, (z1 + z2) / 2, 1, h, z2 - z1, wall, M.Concrete)
	end
end
function lane.portal(part, sign, x, z1, z2, h, node, text)
	local z = node.Z
	segment(part, x, z1, z - 5, h)
	segment(part, x, z + 5, z2, h)
	part("Lintel", x, (h + 10) / 2, z, 1, h - 10, 10, wall, M.Concrete)
	for _, s in { -1, 1 } do
		part("Jamb", x, 5, z + 5 * s, 1.3, 10, 0.4, dark, M.Metal)
		for i = 0, 3 do
			part("Guard", x, 1 + i * 0.7, z + 5 * s, 1.38, 0.34, 0.45, accent)
		end
	end
	local side = math.sign(x)
	sign(text, x - side * 0.65, 11.5, z, 10, 2, dark, 1, accent, side * math.pi / 2)
end
function lane.build(map, part, sign, lamp, bind)
	local x = map.nodes.dock.X
	local s = math.sign(x)
	local exit = map.nodes.hatch.Z
	local back = -68
	local front = exit + 7
	local mid = (back + front) / 2
	local len = front - back
	part("ServiceFloor", x, -0.55, mid, 16, 1, len, "616968", M.Concrete)
	part("ServiceRoof", x, 13, mid, 16, 1, len, dark, M.Metal)
	if map.preview then
		lane.portal(
			part,
			sign,
			s * 52,
			back,
			front,
			13,
			Vector3.new(s * 52, 0, -40),
			"ГАЛЕРЕИ   A–L"
		)
	else
		segment(part, s * 52, back, front, 13)
	end
	part("Bulkhead", x, 6.5, back, 16, 13, 1, wall, M.Concrete)
	part("Bulkhead", x, 6.5, front, 16, 13, 1, wall, M.Concrete)
	for _, dx in { -3, 3 } do
		part("Lane", x + dx, -0.02, mid, 0.22, 0.07, len, accent).CanCollide = false
		part(
			"Pipe",
			x + dx,
			11.7,
			mid,
			len,
			0.6,
			0.6,
			"763C29",
			M.Metal,
			CFrame.Angles(0, math.pi / 2, 0)
		).Shape =
			Enum.PartType.Cylinder
	end
	for i = 1, 3 do
		local z = back + len * i / 4
		lamp(x, 11.8, z, 4, if i == 2 then "EBEACB" else accent, i ~= 2)
		part("Truss", x, 12.25, z, 16, 0.25, 0.3, "8C8B83", M.Metal)
	end
	for i = 1, 9 do
		part("DockSlat", x, 0.55 + i * 0.92, back + 0.55, 12, 0.87, 0.3, "4E5D60", M.Metal)
	end
	sign("ПРИЁМКА   /   03", x, 10, back + 0.9, 13, 2, dark, -1, accent)
	sign(
		if s < 0 then "←   АТРИУМ" else "АТРИУМ   →",
		x,
		6,
		front - 0.65,
		12,
		2,
		"146F70",
		1
	)
	sign(
		if s < 0 then "МАГАЗИН   →" else "←   МАГАЗИН",
		x,
		9,
		-57,
		11,
		1.5,
		dark,
		-1,
		accent
	)
	for i = 1, 3 do
		local z = -78 + i * 15
		local cx = s * 49.2
		part("Pallet", cx, 0.25, z, 4.6, 0.6, 6, "966A47", M.WoodPlanks)
		for k = 1, i do
			part("Freight", cx, k * 1.6 - 0.25, z, 4, 1.53, 5, "B88D60", M.Wood)
			part("Seal", cx, k * 1.6 - 0.25, z, 4.06, 1.56, 0.36, "534238")
		end
	end
	local panel = part("Breaker", s * 37.5, 3, -40, 1.8, 5, 4, dark, M.Metal)
	sign("АВАРИЙНЫЙ", s * 38.5, 4, -40, 4, 1, dark, 1, accent, -s * math.pi / 2)
	for i = 1, 3 do
		part(
			"Fuse",
			s * 38.48,
			2.1,
			-42 + i,
			0.2,
			1.3,
			0.55,
			if i == 1 then "EF4D39" else accent,
			M.Metal
		)
	end
	part("Pilot", s * 38.5, 4.9, -40, 0.24, 0.25, 3, accent, M.Neon)
	bind(panel, "Дать импульс", "Реле · оглушение на 12 с", "pulse")
end
return lane
