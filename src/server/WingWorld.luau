--!nonstrict
local Wings = require(script.Parent.Wings)
local C = require(script.Parent.Catalog)
local M = Enum.Material
local dark, light = "1E2B30", "E6EEF2"
local teal, bronze, amber = "1B5E63", "A87846", "D99A4E"
local palettes = {
	anchor = {
		wall = "A7B0AA",
		floor = "6E543D",
		floorMat = M.WoodPlanks,
		ceil = "434A4E",
		dado = "223034",
	},
	food_court = {
		wall = "C2B5A2",
		floor = "947D6A",
		floorMat = M.Concrete,
		ceil = "4F4238",
		dado = "332B25",
	},
	cinema = {
		wall = "2E343E",
		floor = "2B2530",
		floorMat = M.Fabric,
		ceil = "1C2026",
		dado = "171B21",
	},
	hypermarket = {
		wall = "B4BABB",
		floor = "7A8082",
		floorMat = M.Concrete,
		ceil = "3E454A",
		dado = "262D32",
	},
	grand_hall = {
		wall = "C5C8C3",
		floor = "8B8E8A",
		floorMat = M.Marble,
		ceil = "4B5156",
		dado = "232F33",
	},
	service = {
		wall = "878D8D",
		floor = "555C5D",
		floorMat = M.Concrete,
		ceil = "3B4244",
		dado = "202627",
	},
	default = {
		wall = "BFC4C1",
		floor = "8F9592",
		floorMat = M.Concrete,
		ceil = "4E5559",
		dado = "1E2B30",
	},
}
-- Render non-uniform wing rooms and exact port doorways behind the Workspace.GridPreview flag.
-- Access is governed purely by Wings.canEnter(room, run.wingNight, run), with zero teleports.
return function(run, root, part, sign, bind)
	local graph = run.map.wings
	local side = graph.side
	local built = {}
	local barriers = {}
	local wingLamps = {}
	local wingSkylights = {}
	local goods = Instance.new("Folder")
	goods.Name = "WingGoods"
	goods.Parent = root
	local function decor(...)
		local p = part(...)
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		return p
	end
	local function wallWithPorts(room, axis, normal, ports, pal)
		local thickness = Wings.wallThickness
		local h = room.h
		local minAlong, maxAlong
		local wallCoord
		if axis == "x" then
			wallCoord = room.x + normal * (room.w / 2 - thickness / 2)
			minAlong = room.z - room.d / 2
			maxAlong = room.z + room.d / 2
		else
			wallCoord = room.z + normal * (room.d / 2 - thickness / 2)
			minAlong = room.x - room.w / 2
			maxAlong = room.x + room.w / 2
		end
		local function segment(a, b, y0, y1)
			local span = b - a
			local sh = y1 - y0
			if span <= 0.05 or sh <= 0.05 then
				return
			end
			local center = (a + b) / 2
			local cy = (y0 + y1) / 2
			if axis == "x" then
				part("Partition", wallCoord, cy, center, thickness, sh, span, pal.wall, M.Concrete)
				if y0 == 0 then
					-- Sleek dado wainscot + crown molding for realistic architectural depth.
					decor(
						"Dado",
						wallCoord - normal * (thickness / 2 + 0.04),
						1.3,
						center,
						0.08,
						2.6,
						span,
						pal.dado,
						M.Concrete
					)
				end
				if y1 >= h - 0.1 then
					decor(
						"Cornice",
						wallCoord - normal * (thickness / 2 + 0.08),
						h - 0.45,
						center,
						0.16,
						0.55,
						span,
						pal.dado,
						M.Metal
					)
				end
			else
				part("Partition", center, cy, wallCoord, span, sh, thickness, pal.wall, M.Concrete)
				if y0 == 0 then
					decor(
						"Dado",
						center,
						1.3,
						wallCoord - normal * (thickness / 2 + 0.04),
						span,
						2.6,
						0.08,
						pal.dado,
						M.Concrete
					)
				end
				if y1 >= h - 0.1 then
					decor(
						"Cornice",
						center,
						h - 0.45,
						wallCoord - normal * (thickness / 2 + 0.08),
						span,
						0.55,
						0.16,
						pal.dado,
						M.Metal
					)
				end
			end
			-- Rhythmic pilasters along wide unbroken walls (breaks flat-box silhouette).
			if y0 == 0 and span >= 26 then
				local count = math.max(1, math.floor(span / 24))
				for pi = 1, count do
					local pos = a + span * pi / (count + 1)
					local face = wallCoord - normal * (thickness / 2 + 0.22)
					if axis == "x" then
						decor("Pilaster", face, h / 2, pos, 0.44, h, 0.85, pal.dado, M.Concrete)
					else
						decor("Pilaster", pos, h / 2, face, 0.85, h, 0.44, pal.dado, M.Concrete)
					end
				end
			end
		end
		table.sort(ports, function(p1, p2)
			local v1 = if axis == "x" then p1.z else p1.x
			local v2 = if axis == "x" then p2.z else p2.x
			return v1 < v2
		end)
		local cursor = minAlong
		for _, p in ports do
			local c = if axis == "x" then p.z else p.x
			local lo = c - p.width / 2
			local hi = c + p.width / 2
			segment(cursor, lo, 0, h)
			segment(lo, hi, p.height, h)
			-- Architectural dark metal doorway frame + amber wayfinding trim.
			local face = wallCoord - normal * (thickness / 2 + 0.08)
			if axis == "x" then
				for _, sidePos in { lo, hi } do
					decor(
						"PortJamb",
						wallCoord,
						p.height / 2,
						sidePos,
						thickness + 0.3,
						p.height,
						0.45,
						dark,
						M.Metal
					)
				end
				decor(
					"PortLintel",
					wallCoord,
					p.height + 0.25,
					c,
					thickness + 0.35,
					0.5,
					p.width + 0.9,
					dark,
					M.Metal
				)
				decor(
					"PortTrim",
					face,
					p.height + 0.72,
					c,
					0.14,
					0.24,
					p.width * 0.7,
					bronze,
					M.Metal
				)
			else
				for _, sidePos in { lo, hi } do
					decor(
						"PortJamb",
						sidePos,
						p.height / 2,
						wallCoord,
						0.45,
						p.height,
						thickness + 0.3,
						dark,
						M.Metal
					)
				end
				decor(
					"PortLintel",
					c,
					p.height + 0.25,
					wallCoord,
					p.width + 0.9,
					0.5,
					thickness + 0.35,
					dark,
					M.Metal
				)
				decor(
					"PortTrim",
					c,
					p.height + 0.72,
					face,
					p.width * 0.7,
					0.24,
					0.14,
					bronze,
					M.Metal
				)
			end
			cursor = hi
		end
		segment(cursor, maxAlong, 0, h)
	end
	local function roomGeometry(room)
		local x, z, w, d, h = room.x, room.z, room.w, room.d, room.h
		local style = Wings.types[room.kind]
		local col = style[2]
		local pal = palettes[room.role] or palettes.default
		part("MallFloor", x, -0.55, z, w, 1, d, pal.floor, pal.floorMat)
		part("MallCeiling", x, h + 0.5, z, w, 1, d, pal.ceil, M.Concrete)
		-- Structural ceiling trusses for large halls & galleries.
		if w >= 48 then
			local beams = math.max(1, math.floor(w / 32))
			for i = 1, beams do
				local bx = x - w / 2 + w * i / (beams + 1)
				decor("Truss", bx, h - 0.55, z, 0.9, 1.1, d - 1, dark, M.Metal)
			end
		elseif d >= 48 then
			local beams = math.max(1, math.floor(d / 32))
			for i = 1, beams do
				local bz = z - d / 2 + d * i / (beams + 1)
				decor("Truss", x, h - 0.55, bz, w - 1, 1.1, 0.9, dark, M.Metal)
			end
		end
		-- Subtle floor wayfinding strip leading visually back toward ServiceLane / Base.
		local guideCol = if room.role == "service" then amber else teal
		decor("FloorStrip", x, 0.015, z, w * 0.65, 0.03, 0.42, guideCol, M.Concrete)
		local buckets = {
			["x:-1"] = {},
			["x:1"] = {},
			["z:-1"] = {},
			["z:1"] = {},
		}
		for _, port in room.ports do
			table.insert(buckets[port.axis .. ":" .. port.normal], port)
		end
		wallWithPorts(room, "x", -1, buckets["x:-1"], pal)
		wallWithPorts(room, "x", 1, buckets["x:1"], pal)
		wallWithPorts(room, "z", -1, buckets["z:-1"], pal)
		wallWithPorts(room, "z", 1, buckets["z:1"], pal)
		-- Sleek ceiling fixture grid; only 1 in 3 stays lit as a tight amber anchor at night.
		local lampX = math.max(1, math.floor(w / 44))
		local lampZ = math.max(1, math.floor(d / 44))
		local idx = 0
		for ix = 1, lampX do
			for iz = 1, lampZ do
				idx += 1
				local lx = x - w / 2 + w * ix / (lampX + 1)
				local lz = z - d / 2 + d * iz / (lampZ + 1)
				decor("Fixture", lx, h - 0.90, lz, 9.2, 0.28, 1.15, dark, M.Metal)
				local lamp = decor("Canopy", lx, h - 1.10, lz, 8.5, 0.14, 0.72, light, M.Neon)
				local bulb = Instance.new("PointLight")
				bulb.Color = lamp.Color
				local maxDim: number = if w > d then w else d
				bulb.Range = math.min(42, maxDim * 0.65)
				bulb.Brightness = 0.42
				local isEmergency = (idx % 3 == 1)
				bulb.Shadows = isEmergency
				bulb.Parent = lamp
				table.insert(wingLamps, {
					lamp = lamp,
					bulb = bulb,
					emergency = isEmergency,
				})
			end
		end
		-- Signage pointing back toward entry / base (no teleport).
		local header = room.name .. "   /   " .. style[1]
		local dir = if room.id == graph.entry
			then (if side == 1 then "← ПРИЁМКА" else "ПРИЁМКА →")
			else (if side == 1 then "← БАЗА" else "БАЗА →")
		local headerW = if w - 4 < 18 then w - 4 else 18
		sign(header, x, math.min(h - 2, 13), z, headerW, 2.6, col, 1, light)
		sign(dir, x, math.min(h - 5, 9.5), z, 12, 2, dark, -1, light)
		-- Distinct silhouette props per room role (keeping central sightlines and ports clear).
		if room.role == "anchor" then
			local sk =
				decor("SkylightBand", x, h - 0.08, z, w * 0.55, 0.16, d * 0.45, teal, M.Glass)
			table.insert(
				wingSkylights,
				{ part = sk, dayHex = "9CCBD4", nightHex = "162630", dayMat = M.Glass }
			)
			for _, ox in { -1, 1 } do
				local dx = x + ox * (w * 0.24)
				part("Display", dx, 2.1, z, 10, 4.2, 8, "4D3E32", M.Wood)
				part("DisplayTop", dx, 4.32, z, 10.4, 0.24, 8.4, "A9A497", M.Concrete)
				decor("DisplayTrim", dx, 3.95, z, 10.2, 0.16, 8.2, bronze, M.Metal)
				decor("MerchBox", dx - 2.2, 5.1, z - 1.2, 2.4, 1.35, 2.1, "5C6968", M.Metal)
				decor("MerchBox", dx + 2.4, 4.9, z + 1.4, 2.8, 0.95, 2.4, "7D5D42", M.Wood)
			end
		elseif room.role == "cinema" then
			decor(
				"ScreenFrame",
				x + side * (w * 0.36),
				h * 0.52,
				z,
				0.6,
				h * 0.58,
				d * 0.56,
				dark,
				M.Metal
			)
			decor(
				"ScreenSurface",
				x + side * (w * 0.355),
				h * 0.52,
				z,
				0.25,
				h * 0.5,
				d * 0.5,
				"1D2630",
				M.SmoothPlastic
			)
			-- Acoustic wall baffles flanking the screen.
			for _, bz in { -1, 1 } do
				decor(
					"AcousticPanel",
					x + side * (w * 0.36),
					h * 0.52,
					z + bz * (d * 0.37),
					0.5,
					h * 0.52,
					d * 0.14,
					"232830",
					M.Fabric
				)
			end
			for rIdx = 1, 3 do
				local rx = x - side * (w * 0.12 + rIdx * 8)
				local ry = 0.6 + (rIdx - 1) * 0.8
				local rowLen = d * 0.45
				decor(
					"CinemaRiser",
					rx,
					(rIdx - 1) * 0.4,
					z,
					6.6,
					(rIdx - 1) * 0.8 + 0.25,
					rowLen + 2,
					"1D1B22",
					M.Fabric
				)
				part("CinemaRow", rx, ry + 0.45, z, 2.2, 1.4, rowLen, "3D2832", M.Fabric)
				decor(
					"CinemaBack",
					rx - side * 1.1,
					ry + 1.35,
					z,
					0.55,
					2.2,
					rowLen,
					"4A2F3B",
					M.Fabric
				)
				for _, az in { -1, 1 } do
					decor(
						"AisleStrip",
						rx,
						(rIdx - 1) * 0.8 + 0.16,
						z + az * (rowLen / 2 + 0.65),
						2.2,
						0.06,
						0.22,
						"C88B44",
						M.Neon
					)
				end
			end
		elseif room.role == "hypermarket" then
			local aisles = math.max(2, math.floor(w / 32))
			local boxCols = { "7A6650", "556164", "6B5847", "485258", "8B7A62" }
			for i = 1, aisles do
				local ax = x - w * 0.32 + (i - 1) * (w * 0.64 / math.max(1, aisles - 1))
				if math.abs(ax - x) < 10 then
					continue
				end
				for _, sz in { -1, 1 } do
					local az = z + sz * (d * 0.22)
					local rackLen = math.min(18, d * 0.26)
					part("Shelf", ax, 4.2, az, 0.45, 8.4, rackLen, "384046", M.Metal)
					for _, pz in { -rackLen / 2 + 0.2, 0, rackLen / 2 - 0.2 } do
						for _, px in { -1.9, 1.9 } do
							decor(
								"RackPost",
								ax + px,
								4.2,
								az + pz,
								0.32,
								8.4,
								0.32,
								"2D343A",
								M.Metal
							)
						end
					end
					for lv = 1, 3 do
						local sy = lv * 2.35
						decor("ShelfTier", ax, sy, az, 4.2, 0.22, rackLen + 0.2, dark, M.Metal)
						-- Varied muted stock cartons along each rack level (3008 warehouse vibe).
						for bi = -1, 1 do
							local bc = boxCols[((i + lv + bi) % #boxCols) + 1]
							local bz = az + bi * (rackLen * 0.29)
							local bh = if (i + lv + bi) % 2 == 0 then 1.35 else 0.95
							decor(
								"Carton",
								ax + ((bi % 2) * 0.4 - 0.2),
								sy + 0.11 + bh / 2,
								bz,
								2.8,
								bh,
								math.min(3.8, rackLen * 0.24),
								bc,
								M.Cardboard
							)
						end
					end
				end
			end
			decor("HyperSign", x, h - 4, z, math.min(28, w * 0.35), 2.8, 0.45, teal, M.Metal)
		elseif room.role == "grand_hall" then
			local sk =
				decor("GrandSkylight", x, h - 0.1, z, w * 0.68, 0.2, d * 0.56, "9CCBD4", M.Glass)
			table.insert(
				wingSkylights,
				{ part = sk, dayHex = "9CCBD4", nightHex = "172433", dayMat = M.Glass }
			)
			for i = -2, 2 do
				decor(
					"SkylightRib",
					x + i * (w * 0.14),
					h - 0.32,
					z,
					0.85,
					0.65,
					d * 0.58,
					dark,
					M.Metal
				)
			end
			for _, ox in { -1, 1 } do
				local px = x + ox * (w * 0.24)
				local bz = z + 9
				-- Grounded slatted bench with dark metal legs & backrest.
				part("BenchSeat", px, 1.35, bz, 12, 0.42, 3, bronze, M.Wood)
				part("BenchBack", px, 2.35, bz + 1.25, 12, 1.2, 0.35, bronze, M.Wood)
				for _, lx in { -4.8, 4.8 } do
					decor("BenchLeg", px + lx, 0.65, bz, 0.5, 1.3, 2.8, dark, M.Metal)
				end
				-- Layered architectural planter matching Atrium language.
				local pz = z - 9
				local pot = decor(
					"PlanterPot",
					px,
					1.2,
					pz,
					2.4,
					4.4,
					4.4,
					"AE7048",
					M.Concrete,
					CFrame.Angles(0, 0, math.pi / 2)
				)
				pot.Shape = Enum.PartType.Cylinder
				local rim = decor(
					"PlanterRim",
					px,
					2.35,
					pz,
					0.34,
					4.8,
					4.8,
					bronze,
					M.Metal,
					CFrame.Angles(0, 0, math.pi / 2)
				)
				rim.Shape = Enum.PartType.Cylinder
				local soil = decor(
					"PlanterSoil",
					px,
					2.42,
					pz,
					0.16,
					4.1,
					4.1,
					"403730",
					M.Concrete,
					CFrame.Angles(0, 0, math.pi / 2)
				)
				soil.Shape = Enum.PartType.Cylinder
				decor("Stem", px, 5.2, pz, 0.52, 6, 0.5, "70513C", M.Wood)
				for fi = 0, 7 do
					local a = fi * (math.pi / 4)
					local leaf = decor(
						"Frond",
						px + math.sin(a) * 1.6,
						7.6 + (fi % 2) * 0.45,
						pz + math.cos(a) * 1.6,
						1.5,
						0.4,
						5.2,
						if fi % 2 == 0 then "3E6E4E" else "2F5747",
						M.Grass,
						CFrame.Angles(0, a, 0) * CFrame.Angles(0.58, 0, 0)
					)
					local mesh = Instance.new("SpecialMesh")
					mesh.MeshType = Enum.MeshType.Sphere
					mesh.Parent = leaf
				end
			end
		elseif room.role == "food_court" then
			for _, ox in { -1, 1 } do
				for _, oz in { -1, 1 } do
					local tx, tz = x + ox * (w * 0.22), z + oz * (d * 0.22)
					part("Table", tx, 2.4, tz, 8, 0.36, 4.8, "967353", M.Wood)
					decor("TableEdge", tx, 2.25, tz, 8.15, 0.14, 4.95, dark, M.Metal)
					part("Stand", tx, 1.1, tz, 1.4, 2.2, 1.4, dark, M.Metal)
					decor("FootBase", tx, 0.1, tz, 3.2, 0.2, 3.2, dark, M.Metal)
					decor(
						"Tray",
						tx + ox * 1.4,
						2.66,
						tz - oz * 0.6,
						1.8,
						0.14,
						1.2,
						"3C4A4D",
						M.Metal
					)
					for _, bz in { -3.1, 3.1 } do
						decor("Seat", tx, 1.28, tz + bz, 6.2, 0.28, 1.1, "7B5A3E", M.Wood)
						for _, lx in { -2.4, 2.4 } do
							decor("SeatLeg", tx + lx, 0.64, tz + bz, 0.3, 1.28, 0.85, dark, M.Metal)
						end
					end
					-- Subtle hanging pendant shade (unlit decor for silhouette rhythm).
					decor("PendantCord", tx, (h + 9.2) / 2, tz, 0.1, h - 9.2, 0.1, dark, M.Metal)
					decor("PendantShade", tx, 9.1, tz, 2.6, 0.75, 2.6, "2B3538", M.Metal)
				end
			end
		elseif room.role == "service" then
			local rackW = math.min(18, w * 0.35)
			local rackX = if room.id == "service_lane" then x + w * 0.24 else x
			local rackZ = if room.id == "service_lane" then z + d * 0.24 else z
			part("Bay", rackX, 3.5, rackZ, rackW, 7, 3.2, "3B4446", M.Metal)
			for s = 1, 3 do
				part("Storage", rackX, s * 1.9, rackZ, rackW + 0.6, 0.24, 3.6, dark, M.Metal)
				decor(
					"Crate",
					rackX + (s - 2) * (rackW * 0.28),
					s * 1.9 + 0.72,
					rackZ,
					2.8,
					1.2,
					2.6,
					if s % 2 == 0 then "6B5541" else "525A58",
					M.WoodPlanks
				)
			end
			-- Industrial overhead conduit pipe running the length of the room.
			decor("Conduit", x - w * 0.32, h - 1.5, z, 0.55, 0.55, d - 2, "5B3E31", M.Metal)
			decor(
				"HazardLine",
				rackX,
				0.02,
				rackZ - 2.1,
				rackW + 1.2,
				0.04,
				0.32,
				amber,
				M.Concrete
			)
		else
			-- Gallery rest island / directory plinth (replaces bare box).
			part("Outlet", x, 1.25, z, math.min(10, w * 0.36), 2.5, 3.4, "2A3538", M.Metal)
			part("Top", x, 2.58, z, math.min(10.6, w * 0.36 + 0.6), 0.22, 3.8, "7C5B3F", M.Wood)
			decor(
				"PlinthTrim",
				x,
				2.36,
				z,
				math.min(10.3, w * 0.36 + 0.3),
				0.14,
				3.55,
				bronze,
				M.Metal
			)
		end
	end
	local function refresh()
		local completed = run.wingNight or 0
		for _, room in graph.rooms do
			if not built[room.id] and Wings.canEnter(room, completed, run) then
				roomGeometry(room)
				built[room.id] = true
			end
		end
		-- Sync wing lamps & skylights with 3008 / A Dusty Trip night darkness contrast.
		local night = run.night
		for _, entry in wingLamps do
			if night then
				if entry.emergency then
					entry.bulb.Enabled = true
					entry.bulb.Brightness = 0.58
					entry.bulb.Range = 26
					entry.bulb.Color = Color3.fromHex("CF8942")
					entry.lamp.Color = Color3.fromHex("BD7C3B")
					entry.lamp.Material = M.Neon
				else
					entry.bulb.Enabled = false
					entry.lamp.Color = Color3.fromHex("1D252C")
					entry.lamp.Material = M.SmoothPlastic
				end
			else
				entry.bulb.Enabled = true
				entry.bulb.Brightness = 0.42
				entry.bulb.Range = 42
				entry.bulb.Color = Color3.fromHex(light)
				entry.lamp.Color = Color3.fromHex(light)
				entry.lamp.Material = M.Neon
			end
		end
		for _, sk in wingSkylights do
			sk.part.Color = Color3.fromHex(if night then sk.nightHex else sk.dayHex)
			sk.part.Material = if night then M.Glass else sk.dayMat
		end
		-- Rebuild gates only on ports connecting an open room to a still-locked room.
		for _, b in barriers do
			b:Destroy()
		end
		barriers = {}
		for _, e in graph.edges do
			local openA = built[e.a] == true
			local openB = built[e.b] == true
			if openA ~= openB then
				local locked = graph.byId[if openA then e.b else e.a]
				local openRoom = graph.byId[if openA then e.a else e.b]
				local sx = if e.axis == "x" then 1.2 else e.width
				local sz = if e.axis == "z" then 1.2 else e.width
				local gate =
					part("SecurityGate", e.x, e.height / 2, e.z, sx, e.height, sz, dark, M.Metal)
				table.insert(barriers, gate)
				local signAngle = if e.axis == "x" then side * math.pi / 2 else 0
				local nx = if e.axis == "x" then math.sign(openRoom.x - e.x) * 0.75 else 0
				local nz = if e.axis == "z" then math.sign(openRoom.z - e.z) * 0.75 else 0
				table.insert(
					barriers,
					sign(
						"НОЧЬ   " .. locked.unlockNight,
						e.x + nx,
						e.height * 0.55,
						e.z + nz,
						math.min(e.width - 1, 11),
						2.4,
						dark,
						-1,
						light,
						signAngle
					)
				)
			end
		end
		goods:ClearAllChildren()
		for i, room in graph.rooms do
			if not built[room.id] then
				continue
			end
			local key = run.serial * #run.slots + run.coreCount + i
			local item = run.loot[key]
			if item then
				local offsetY = if room.role == "anchor" then 5.2 else 3.9
				local p = part(
					"Supply",
					room.x,
					offsetY,
					room.z,
					3,
					1.5,
					2,
					if run.night then "5B8A84" else "C89B54",
					M.Metal
				)
				p.Parent = goods
				bind(p, "Забрать", C.items[item][1] .. " · " .. room.name, "take", key)
			end
		end
	end
	return refresh
end
