--!nonstrict
-- Non-uniform huge mall wing graph with explicit doorway ports and night-gated access.
-- Access is driven by unlockNight / predicate rules, never by grid column index.
-- Local space: lx = 0 joins ServiceLane outer wall at world x = side * 52, z = -40.
local Wings = {}
Wings.origin = 52
Wings.portalZ = -40
Wings.portalWidth = 10
Wings.portalHeight = 10
Wings.wallThickness = 1
Wings.stages = {
	{ night = 0, label = "Ядро крыла" },
	{ night = 3, label = "Служебный ход" },
	{ night = 5, label = "Фуд-корт и склад" },
	{ night = 7, label = "Разгрузка и депо" },
	{ night = 10, label = "Весь ТЦ" },
}
Wings.types = {
	{ "КИНОЗАЛ", "643B63", "wire" },
	{ "ФУД-КОРТ", "B26533", "kit" },
	{ "СКЛАД", "916536", "steel" },
	{ "СВЯЗЬ", "226F78", "radio" },
	{ "АПТЕКА", "953E3E", "kit" },
	{ "РЕМОНТ", "3C635A", "wire" },
	{ "УНИВЕРМАГ", "456187", "steel" },
	{ "ГИПЕРМАРКЕТ", "2E586B", "steel" },
	{ "ОПТИКА", "356D8C", "lens" },
}
function Wings.completed(day, night)
	return if night then day else day - 1
end
function Wings.limit(day, night)
	local done = Wings.completed(day, night)
	local unlocked = 0
	for _, stage in Wings.stages do
		if done < stage.night then
			return unlocked, stage.night
		end
		unlocked = stage.night
	end
	return unlocked, nil
end
function Wings.canEnter(room, completedNight, state)
	if not room then
		return false
	end
	if type(room.access) == "function" then
		return room.access(completedNight, state)
	end
	return completedNight >= room.unlockNight
end
function Wings.openRooms(graph, completedNight, state)
	local list = {}
	for _, room in graph.rooms do
		if Wings.canEnter(room, completedNight, state) then
			table.insert(list, room)
		end
	end
	return list
end
function Wings.isEdgeOpen(graph, edge, completedNight, state)
	return Wings.canEnter(graph.byId[edge.a], completedNight, state)
		and Wings.canEnter(graph.byId[edge.b], completedNight, state)
end
local function makeRoom(id, name, role, kind, anchor, unlockNight, x0, x1, z0, z1, h, side, flip)
	local mz0, mz1 = z0, z1
	if flip then
		mz0, mz1 = -80 - z1, -80 - z0
	end
	local wx0 = side * (Wings.origin + x0)
	local wx1 = side * (Wings.origin + x1)
	local minX, maxX = math.min(wx0, wx1), math.max(wx0, wx1)
	return {
		id = id,
		name = name,
		role = role,
		kind = kind,
		anchor = anchor,
		unlockNight = unlockNight,
		x = (minX + maxX) / 2,
		z = (mz0 + mz1) / 2,
		w = maxX - minX,
		d = mz1 - mz0,
		h = h,
		ports = {},
		links = {},
	}
end
local function addPort(
	graph,
	roomId,
	portId,
	axis,
	localNormal,
	lx,
	lz,
	width,
	height,
	toId,
	toPort
)
	local room = graph.byId[roomId]
	local z = if graph.flip then -80 - lz else lz
	local normal = if axis == "x"
		then graph.side * localNormal
		else (if graph.flip then -localNormal else localNormal)
	local wx = graph.side * (Wings.origin + lx)
	local port = {
		id = portId,
		axis = axis,
		normal = normal,
		x = wx,
		z = z,
		width = width,
		height = height,
		to = toId,
		toPort = toPort,
	}
	room.ports[portId] = port
	return port
end
local function connect(graph, aId, aPortId, bId, bPortId, axis, aNormal, lx, lz, width, height)
	local pa = addPort(graph, aId, aPortId, axis, aNormal, lx, lz, width, height, bId, bPortId)
	local pb = addPort(graph, bId, bPortId, axis, -aNormal, lx, lz, width, height, aId, aPortId)
	local a = graph.byId[aId]
	local b = graph.byId[bId]
	if not table.find(a.links, bId) then
		table.insert(a.links, bId)
	end
	if not table.find(b.links, aId) then
		table.insert(b.links, aId)
	end
	table.insert(graph.edges, {
		a = aId,
		aPort = aPortId,
		b = bId,
		bPort = bPortId,
		axis = axis,
		x = pa.x,
		z = pa.z,
		width = width,
		height = height,
		normalA = pa.normal,
		normalB = pb.normal,
	})
end
function Wings.create(seed, side, fallback)
	local rng = Random.new(seed + 731)
	local flip = if fallback then false else rng:NextInteger(0, 1) == 1
	local s1 = if fallback then 0 else rng:NextInteger(0, 2) * 8
	local anchorH = if fallback then 24 else 24 + rng:NextInteger(0, 1) * 4
	local fcExtra = if fallback then 0 else rng:NextInteger(0, 1) * 12
	local sbExtra = if fallback then 0 else rng:NextInteger(0, 1) * 10
	local galleryKind = if fallback then 4 else ({ 4, 6, 9 })[rng:NextInteger(1, 3)]
	local longKind = if fallback then 6 else ({ 4, 6, 9 })[rng:NextInteger(1, 3)]
	local annexKind = if fallback then 1 else ({ 1, 4, 5, 9 })[rng:NextInteger(1, 4)]
	local anchorW = 76 + s1
	local eastX = 32 + anchorW
	local concourseX = eastX + 36
	local fcW = 48 + fcExtra
	local farX = concourseX + fcW
	local outerX = farX + 32
	local eastWingX = outerX + 104
	local yardD = 32 + sbExtra
	local yardZ = 32 + yardD
	local southZ = yardZ + 44
	local graph = {
		side = side,
		flip = flip,
		entry = "entry_vestibule",
		entryPort = {
			x = side * Wings.origin,
			z = Wings.portalZ,
			axis = "x",
			normal = -side,
			width = Wings.portalWidth,
			height = Wings.portalHeight,
		},
		rooms = {},
		byId = {},
		edges = {},
	}
	local defs = {
		-- Stage 0: Core loop around the anchor store (short gallery vs longer detour).
		{ "entry_vestibule", "В-01", "dock", 6, false, 0, 0, 32, -56, -24, 16 },
		{ "short_gallery", "Г-К", "gallery", galleryKind, false, 0, 0, eastX, -76, -56, 18 },
		{ "anchor_store", "Я-01", "anchor", 7, true, 0, 32, eastX, -56, -16, anchorH },
		{ "long_west", "Г-Д1", "gallery", longKind, false, 0, 0, 32, -24, 32, 17 },
		{ "long_south", "Г-Д2", "gallery", 5, false, 0, 32, eastX, 0, 32, 19 },
		{ "east_concourse", "П-02", "junction", 4, false, 0, eastX, concourseX, -76, 32, 20 },
		-- Stage 3: Inner maintenance corridor changing internal routing.
		{ "service_lane", "С-03", "service", 3, false, 3, 32, eastX, -16, 0, 14 },
		-- Stage 5: Food court & back-of-house unloading bay.
		{ "food_court", "Ф-05", "food_court", 2, true, 5, concourseX, farX, -76, -16, 22 },
		{ "service_bay", "Р-05", "service", 3, false, 5, concourseX, farX, -16, 32, 16 },
		-- Stage 7: Unloading yard & freight deck.
		{ "service_yard", "Р-07", "service", 3, false, 7, 32, farX, 32, yardZ, 15 },
		{ "freight_deck", "ПГ-07", "service", 3, false, 7, 32, farX, yardZ, southZ, 18 },
		-- Stage 10: Full realistic mega-mall expansion (cinema, hypermarket, north promenade).
		{ "east_arcade", "Г-10", "gallery", annexKind, false, 10, farX, outerX, -76, yardZ, 20 },
		{ "north_pavilion", "П-10", "gallery", 1, true, 10, 0, outerX, -104, -76, 23 },
		{ "cinema_lobby", "КЛ-10", "gallery", 1, false, 10, outerX, eastWingX, -76, -16, 22 },
		{ "cinema_hall", "КЗ-10", "cinema", 1, true, 10, outerX, eastWingX, -16, yardZ, 26 },
		{ "south_corner", "ЮГ-10", "gallery", 9, false, 10, farX, outerX, yardZ, southZ, 20 },
		{
			"hypermarket",
			"ГМ-10",
			"hypermarket",
			8,
			true,
			10,
			outerX,
			eastWingX,
			yardZ,
			southZ,
			22,
		},
		{ "north_foyer", "СВ-10", "grand_hall", 7, true, 10, 0, farX, -164, -104, 26 },
		{ "north_link", "СН-10", "junction", 4, false, 10, outerX, eastWingX, -104, -76, 20 },
		{ "tech_corner", "ТХ-10", "hypermarket", 4, false, 10, farX, eastWingX, -164, -104, 22 },
	}
	for _, d in defs do
		local room =
			makeRoom(d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[9], d[10], d[11], side, flip)
		table.insert(graph.rooms, room)
		graph.byId[room.id] = room
	end
	-- External port joining ServiceLane (at x = side * 52, z = -40, width = 10).
	addPort(
		graph,
		"entry_vestibule",
		"dock_in",
		"x",
		-1,
		0,
		Wings.portalZ,
		Wings.portalWidth,
		Wings.portalHeight,
		nil,
		nil
	)
	local anchorMid = 32 + anchorW / 2
	local fcMid = concourseX + fcW / 2
	local eastWingMid = outerX + 52
	local edgeDefs = {
		-- Stage 0 loop ports.
		{ "entry_vestibule", "to_short", "short_gallery", "from_entry", "z", -1, 16, -56, 14, 12 },
		{ "entry_vestibule", "to_anchor", "anchor_store", "from_entry", "x", 1, 32, -40, 16, 12 },
		{ "entry_vestibule", "to_long", "long_west", "from_entry", "z", 1, 16, -24, 14, 12 },
		{
			"short_gallery",
			"to_anchor",
			"anchor_store",
			"from_short",
			"z",
			1,
			anchorMid,
			-56,
			16,
			12,
		},
		{ "short_gallery", "to_east", "east_concourse", "from_short", "x", 1, eastX, -66, 14, 12 },
		{ "anchor_store", "to_east", "east_concourse", "from_anchor", "x", 1, eastX, -36, 16, 12 },
		{ "long_west", "to_long_south", "long_south", "from_long_west", "x", 1, 32, 16, 14, 12 },
		{ "long_south", "to_east", "east_concourse", "from_long_south", "x", 1, eastX, 16, 14, 12 },
		-- Stage 3 inner maintenance shortcut.
		{ "long_west", "to_service", "service_lane", "from_west", "x", 1, 32, -8, 10, 10 },
		{ "service_lane", "to_east", "east_concourse", "from_service", "x", 1, eastX, -8, 10, 10 },
		{
			"anchor_store",
			"to_service",
			"service_lane",
			"from_anchor",
			"z",
			1,
			anchorMid,
			-16,
			10,
			10,
		},
		-- Stage 5 food court & unloading bay.
		{
			"east_concourse",
			"to_fc_n",
			"food_court",
			"from_east_n",
			"x",
			1,
			concourseX,
			-60,
			14,
			12,
		},
		{
			"east_concourse",
			"to_fc_s",
			"food_court",
			"from_east_s",
			"x",
			1,
			concourseX,
			-30,
			14,
			12,
		},
		{ "east_concourse", "to_bay", "service_bay", "from_east", "x", 1, concourseX, 12, 14, 12 },
		{ "food_court", "to_bay", "service_bay", "from_fc", "z", 1, fcMid, -16, 12, 10 },
		-- Stage 7 south unloading yard & freight deck.
		{ "long_south", "to_yard", "service_yard", "from_long", "z", 1, anchorMid, 32, 14, 10 },
		{
			"east_concourse",
			"to_yard",
			"service_yard",
			"from_east",
			"z",
			1,
			eastX + 18,
			32,
			14,
			10,
		},
		{ "service_bay", "to_yard", "service_yard", "from_bay", "z", 1, fcMid, 32, 14, 10 },
		{
			"service_yard",
			"to_deck_w",
			"freight_deck",
			"from_yard_w",
			"z",
			1,
			anchorMid,
			yardZ,
			16,
			12,
		},
		{
			"service_yard",
			"to_deck_e",
			"freight_deck",
			"from_yard_e",
			"z",
			1,
			fcMid,
			yardZ,
			16,
			12,
		},
		-- Stage 10 full mega-mall expansion.
		{ "food_court", "to_arcade", "east_arcade", "from_fc", "x", 1, farX, -46, 14, 12 },
		{ "service_bay", "to_arcade", "east_arcade", "from_bay", "x", 1, farX, 8, 12, 10 },
		{
			"service_yard",
			"to_arcade",
			"east_arcade",
			"from_yard",
			"x",
			1,
			farX,
			32 + yardD / 2,
			12,
			10,
		},
		{
			"short_gallery",
			"to_north",
			"north_pavilion",
			"from_short",
			"z",
			-1,
			anchorMid,
			-76,
			14,
			12,
		},
		{
			"east_concourse",
			"to_north",
			"north_pavilion",
			"from_east",
			"z",
			-1,
			eastX + 18,
			-76,
			14,
			12,
		},
		{ "food_court", "to_north", "north_pavilion", "from_fc", "z", -1, fcMid, -76, 14, 12 },
		{
			"east_arcade",
			"to_north",
			"north_pavilion",
			"from_arcade",
			"z",
			-1,
			farX + 16,
			-76,
			14,
			12,
		},
		-- Cinema wing.
		{
			"east_arcade",
			"to_cinema_l",
			"cinema_lobby",
			"from_arcade",
			"x",
			1,
			outerX,
			-46,
			16,
			14,
		},
		{ "east_arcade", "to_cinema_h", "cinema_hall", "from_arcade", "x", 1, outerX, 14, 16, 14 },
		{
			"cinema_lobby",
			"to_cinema_h",
			"cinema_hall",
			"from_lobby",
			"z",
			1,
			eastWingMid,
			-16,
			18,
			14,
		},
		-- South corner & hypermarket.
		{ "east_arcade", "to_sc", "south_corner", "from_arcade", "z", 1, farX + 16, yardZ, 14, 12 },
		{ "freight_deck", "to_sc", "south_corner", "from_deck", "x", 1, farX, yardZ + 22, 16, 12 },
		{ "south_corner", "to_hm", "hypermarket", "from_sc", "x", 1, outerX, yardZ + 22, 18, 14 },
		{
			"cinema_hall",
			"to_hm",
			"hypermarket",
			"from_cinema",
			"z",
			1,
			eastWingMid,
			yardZ,
			18,
			14,
		},
		-- North grand foyer, north link, and tech plaza.
		{
			"north_pavilion",
			"to_foyer_w",
			"north_foyer",
			"from_np_w",
			"z",
			-1,
			anchorMid,
			-104,
			18,
			14,
		},
		{
			"north_pavilion",
			"to_foyer_e",
			"north_foyer",
			"from_np_e",
			"z",
			-1,
			fcMid,
			-104,
			18,
			14,
		},
		{ "north_pavilion", "to_nl", "north_link", "from_np", "x", 1, outerX, -90, 14, 12 },
		{
			"north_link",
			"to_cinema_l",
			"cinema_lobby",
			"from_nl",
			"z",
			1,
			eastWingMid,
			-76,
			16,
			14,
		},
		{ "north_foyer", "to_tech", "tech_corner", "from_foyer", "x", 1, farX, -134, 18, 14 },
		{ "north_pavilion", "to_tech", "tech_corner", "from_np", "z", -1, farX + 16, -104, 14, 12 },
		{ "north_link", "to_tech", "tech_corner", "from_nl", "z", -1, eastWingMid, -104, 16, 14 },
	}
	for _, ed in edgeDefs do
		connect(graph, ed[1], ed[2], ed[3], ed[4], ed[5], ed[6], ed[7], ed[8], ed[9], ed[10])
	end
	return graph
end
function Wings.shortestDistance(graph, startId, goalId, allowedIds)
	local dist = { [startId] = 0 }
	local queue = { { id = startId, x = graph.byId[startId].x, z = graph.byId[startId].z, d = 0 } }
	while #queue > 0 do
		table.sort(queue, function(a, b)
			return a.d < b.d
		end)
		local cur = table.remove(queue, 1)
		if cur.id == goalId then
			return cur.d
		end
		if cur.d > (dist[cur.id] or math.huge) then
			continue
		end
		local room = graph.byId[cur.id]
		for _, port in room.ports do
			if not port.to or (allowedIds and not allowedIds[port.to]) then
				continue
			end
			local nd = cur.d + math.abs(port.x - cur.x) + math.abs(port.z - cur.z)
			if nd < (dist[port.to] or math.huge) then
				dist[port.to] = nd
				table.insert(queue, { id = port.to, x = port.x, z = port.z, d = nd })
			end
		end
	end
	return nil
end
local function portOnWall(room, port)
	local eps = 1e-4
	if port.axis == "x" then
		local wallX = room.x + port.normal * (room.w / 2)
		if math.abs(port.x - wallX) > eps then
			return false
		end
		return port.z - port.width / 2 >= room.z - room.d / 2 - eps
			and port.z + port.width / 2 <= room.z + room.d / 2 + eps
	elseif port.axis == "z" then
		local wallZ = room.z + port.normal * (room.d / 2)
		if math.abs(port.z - wallZ) > eps then
			return false
		end
		return port.x - port.width / 2 >= room.x - room.w / 2 - eps
			and port.x + port.width / 2 <= room.x + room.w / 2 + eps
	end
	return false
end
local function reachable(graph, startId, allowedIds, skipEdge)
	local seen = { [startId] = true }
	local stack = { startId }
	local count = 0
	while #stack > 0 do
		local id = table.remove(stack)
		count += 1
		for _, e in graph.edges do
			if e == skipEdge then
				continue
			end
			if e.a == id and allowedIds[e.b] and not seen[e.b] then
				seen[e.b] = true
				table.insert(stack, e.b)
			elseif e.b == id and allowedIds[e.a] and not seen[e.a] then
				seen[e.a] = true
				table.insert(stack, e.a)
			end
		end
	end
	return count, seen
end
function Wings.validate(graph)
	if not graph or math.abs(graph.side or 0) ~= 1 or not graph.rooms or #graph.rooms == 0 then
		return false
	end
	if not graph.byId or not graph.byId[graph.entry] or not graph.edges then
		return false
	end
	local seenIds = {}
	local roles = {}
	local shapes = {}
	for _, r in graph.rooms do
		if
			not r.id
			or seenIds[r.id]
			or graph.byId[r.id] ~= r
			or not Wings.types[r.kind]
			or type(r.unlockNight) ~= "number"
			or r.unlockNight < 0
			or r.unlockNight > 10
			or r.w <= 0
			or r.d <= 0
			or r.h <= 0
			or r.column ~= nil
		then
			return false
		end
		seenIds[r.id] = true
		roles[r.role] = (roles[r.role] or 0) + 1
		shapes[r.w .. "x" .. r.d .. "x" .. r.h] = true
		for _, port in r.ports do
			if
				port.width <= 0
				or port.height <= 0
				or port.height > r.h
				or math.abs(port.normal) ~= 1
				or not portOnWall(r, port)
			then
				return false
			end
		end
	end
	local shapeCount = 0
	for _ in shapes do
		shapeCount += 1
	end
	if
		shapeCount < 2
		or not roles.dock
		or not roles.anchor
		or not roles.food_court
		or not roles.service
		or (roles.gallery or 0) < 2
	then
		return false
	end
	for i = 1, #graph.rooms do
		local a = graph.rooms[i]
		for j = i + 1, #graph.rooms do
			local b = graph.rooms[j]
			local ox = math.min(a.x + a.w / 2, b.x + b.w / 2)
				- math.max(a.x - a.w / 2, b.x - b.w / 2)
			local oz = math.min(a.z + a.d / 2, b.z + b.d / 2)
				- math.max(a.z - a.d / 2, b.z - b.d / 2)
			if ox > 1e-4 and oz > 1e-4 then
				return false
			end
		end
	end
	local entry = graph.byId[graph.entry]
	local dockPort = entry.ports.dock_in
	local ep = graph.entryPort
	if
		not dockPort
		or not ep
		or dockPort.axis ~= ep.axis
		or dockPort.normal ~= ep.normal
		or math.abs(dockPort.x - ep.x) > 1e-4
		or math.abs(dockPort.z - ep.z) > 1e-4
		or dockPort.width ~= ep.width
		or dockPort.height ~= ep.height
		or dockPort.to ~= nil
	then
		return false
	end
	local usedPorts = {}
	local linkPairs = {}
	for _, e in graph.edges do
		local a, b = graph.byId[e.a], graph.byId[e.b]
		if not a or not b or a == b then
			return false
		end
		local pa, pb = a.ports[e.aPort], b.ports[e.bPort]
		local keyA, keyB = e.a .. ":" .. e.aPort, e.b .. ":" .. e.bPort
		if
			not pa
			or not pb
			or usedPorts[keyA]
			or usedPorts[keyB]
			or pa.to ~= e.b
			or pb.to ~= e.a
			or pa.toPort ~= e.bPort
			or pb.toPort ~= e.aPort
			or pa.axis ~= pb.axis
			or pa.axis ~= e.axis
			or pa.normal ~= -pb.normal
			or math.abs(pa.x - pb.x) > 1e-4
			or math.abs(pa.z - pb.z) > 1e-4
			or pa.width ~= pb.width
			or pa.height ~= pb.height
			or math.abs(pa.x - e.x) > 1e-4
			or math.abs(pa.z - e.z) > 1e-4
			or pa.width ~= e.width
			or pa.height ~= e.height
		then
			return false
		end
		usedPorts[keyA] = true
		usedPorts[keyB] = true
		linkPairs[e.a .. ">" .. e.b] = true
		linkPairs[e.b .. ">" .. e.a] = true
	end
	for _, r in graph.rooms do
		for portId, port in r.ports do
			if port.to and not usedPorts[r.id .. ":" .. portId] then
				return false
			end
		end
		for _, neighbor in r.links do
			local nb = graph.byId[neighbor]
			if
				not nb
				or not linkPairs[r.id .. ">" .. neighbor]
				or not table.find(nb.links, r.id)
			then
				return false
			end
		end
	end
	for _, stage in Wings.stages do
		local open = Wings.openRooms(graph, stage.night)
		local allowed = {}
		for _, r in open do
			allowed[r.id] = true
		end
		if not allowed[graph.entry] then
			return false
		end
		local count, seen = reachable(graph, graph.entry, allowed)
		if count ~= #open then
			return false
		end
		for _, r in open do
			if not seen[r.id] then
				return false
			end
			local _, back = reachable(graph, r.id, allowed)
			if not back[graph.entry] then
				return false
			end
		end
		for _, e in graph.edges do
			if allowed[e.a] and allowed[e.b] then
				local withoutEdge = reachable(graph, graph.entry, allowed, e)
				if withoutEdge ~= #open then
					return false
				end
			end
		end
	end
	if #Wings.openRooms(graph, 10) ~= #graph.rooms then
		return false
	end
	return true
end
return Wings
