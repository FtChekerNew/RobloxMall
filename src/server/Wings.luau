--!nonstrict
-- Coordinates are in local grid space. Rows grow south. Column 1 joins the loading dock.
local Wings = {}
Wings.width = 12
Wings.depth = 9
Wings.pitch = 88
Wings.origin = 52
Wings.center = -40
Wings.stages = {
	{ night = 0, last = 1 },
	{ night = 3, last = 3 },
	{ night = 5, last = 6 },
	{ night = 7, last = 9 },
	{ night = 10, last = 12 },
}
Wings.types = {
	{ "КИНОЗАЛ", "643B63", "wire" },
	{ "ФУД-КОРТ", "B26533", "kit" },
	{ "СКЛАД", "916536", "steel" },
	{ "СВЯЗЬ", "226F78", "radio" },
	{ "АПТЕКА", "953E3E", "kit" },
	{ "РЕМОНТ", "3C635A", "wire" },
	{ "УНИВЕРМАГ", "456187", "steel" },
}
function Wings.limit(day, night)
	local completed = if night then day else day - 1
	local n = 1
	for _, stage in Wings.stages do
		if completed < stage.night then
			return n, stage.night
		end
		n = stage.last
	end
	return n, nil
end
function Wings.key(c, r)
	return (c - 1) * Wings.depth + r
end
function Wings.create(seed, side, fallback)
	local random = Random.new(seed + 731)
	local cells = {}
	local mid = (Wings.depth + 1) / 2
	for c = 1, Wings.width do
		for r = 1, Wings.depth do
			local i = Wings.key(c, r)
			local x = side * (Wings.origin + (c - 0.5) * Wings.pitch)
			local z = Wings.center + (r - mid) * Wings.pitch
			local anchor = r == mid and c % 3 == 0
			local kind = if anchor
				then ({ 2, 1, 7, 3 })[c / 3]
				else random:NextInteger(1, #Wings.types)
			local cell = {
				id = i,
				c = c,
				r = r,
				x = x,
				z = z,
				kind = kind,
				anchor = anchor,
				links = {},
				name = string.char(64 + c) .. r,
			}
			cells[i] = cell
			-- Each row connects to its own central crossroads, preserving connectivity at every gate.
			if r > 1 then
				local prev = cells[i - 1]
				prev.south = true
				cell.north = true
				table.insert(prev.links, i)
				table.insert(cell.links, prev.id)
			end
			if c > 1 and (r == mid or fallback or random:NextNumber() < 0.38) then
				local prev = cells[Wings.key(c - 1, r)]
				prev.outer = true
				cell.inner = true
				table.insert(prev.links, i)
				table.insert(cell.links, prev.id)
			end
		end
	end
	return { cells = cells, side = side, entry = mid }
end
function Wings.validate(graph)
	if #graph.cells ~= Wings.depth * Wings.width or math.abs(graph.side) ~= 1 then
		return false
	end
	for i, t in graph.cells do
		if t.id ~= i or i ~= Wings.key(t.c, t.r) or not Wings.types[t.kind] then
			return false
		end
		if
			t.x ~= graph.side * (Wings.origin + (t.c - 0.5) * Wings.pitch)
			or t.z ~= Wings.center + (t.r - graph.entry) * Wings.pitch
		then
			return false
		end
		for _, j in t.links do
			local b = graph.cells[j]
			if
				not b
				or not table.find(b.links, i)
				or math.abs(t.c - b.c) + math.abs(t.r - b.r) ~= 1
			then
				return false
			end
			if b.c > t.c and not (t.outer and b.inner) then
				return false
			end
			if b.r > t.r and not (t.south and b.north) then
				return false
			end
		end
	end
	for _, stage in Wings.stages do
		local stack = { graph.entry }
		local seen = { [graph.entry] = true }
		local count = 0
		while #stack > 0 do
			local id = table.remove(stack)
			count += 1
			for _, j in graph.cells[id].links do
				if not seen[j] and graph.cells[j].c <= stage.last then
					seen[j] = true
					table.insert(stack, j)
				end
			end
		end
		if count ~= stage.last * Wings.depth then
			return false
		end
	end
	return true
end
return Wings
