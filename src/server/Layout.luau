--!nonstrict
local Layout = {}
local function make(seed, fallback)
	local rng = Random.new(seed)
	local function pick()
		return if fallback then 1 else rng:NextInteger(1, 2) * 2 - 3
	end
	local side = pick()
	local rooms = { { id = "Base", z = 1, y = 0, x = 0 } }
	local ids = { "Radio", "Clinic", "Works" }
	for i = 1, 3 do
		local id = table.remove(ids, if fallback then 1 else rng:NextInteger(1, #ids))
		table.insert(
			rooms,
			{ id = id, z = if i == 3 then 1 else -1, y = if i == 1 then 0 else 16, x = pick() * 8 }
		)
	end
	local nodes = {
		hub = Vector3.zero,
		foot = Vector3.new(side * 29, 0, 22),
		head = Vector3.new(side * 29, 16, -14),
		north = Vector3.new(0, 16, -33),
		south = Vector3.new(0, 16, 33),
		bridge = Vector3.new(-side * 29, 16, 0),
	}
	local edges = {
		{ "hub", "foot" },
		{ "foot", "head" },
		{ "head", "north" },
		{ "north", "bridge" },
		{
			"bridge",
			"south",
		},
	}
	for _, r in rooms do
		nodes[r.id] = Vector3.new(r.x, r.y, r.z * 51)
		table.insert(
			edges,
			{ if r.y == 0 then "hub" elseif r.z < 0 then "north" else "south", r.id }
		)
	end
	local vendor = if pick() == 1 then "north" else "south"
	return {
		seed = seed,
		rooms = rooms,
		side = side,
		nodes = nodes,
		edges = edges,
		vendor = vendor,
		offer = rng:NextInteger(1, 2),
		markup = rng:NextInteger(0, 3),
		fallback = fallback,
	}
end
function Layout.valid(m)
	local seen = { Base = true }
	for _ = 1, #m.edges do
		for _, e in m.edges do
			local a, b = e[1], e[2]
			if not m.nodes[a] or not m.nodes[b] then
				return false
			end
			if
				m.nodes[a].Y ~= m.nodes[b].Y
				and (a ~= "foot" or b ~= "head" or (m.nodes[a] - m.nodes[b]).Magnitude < 36)
			then
				return false
			end
			if seen[a] or seen[b] then
				seen[a], seen[b] = true, true
			end
		end
	end
	local occupied = {}
	for _, r in m.rooms do
		local key = r.y * 10 + r.z
		if occupied[key] or math.abs(r.x) > 12 or not seen[r.id] or (r.y ~= 0 and r.y ~= 16) then
			return false
		end
		occupied[key] = true
	end
	for k in m.nodes do
		if not seen[k] then
			return false
		end
	end
	return #m.rooms == 4 and seen[m.vendor] == true
end
function Layout.generate(seed)
	local m = make(seed, false)
	if Layout.valid(m) then
		return m
	end
	m = make(1, true)
	assert(Layout.valid(m), "Layout check 2253")
	return m
end
return Layout
