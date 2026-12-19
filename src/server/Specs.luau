--!nonstrict
-- Domain & adapter unit specs.
-- NOTE: Two simulated player records inside Run do NOT replace a live two-client Studio test.
local C = require(script.Parent.Catalog)
local Discoveries = require(script.Parent.Discoveries)
local Events = require(script.Parent.Events)
local Layout = require(script.Parent.Layout)
local Run = require(script.Parent.Run)
local Wings = require(script.Parent.Wings)

local function testWings()
	local variants = {}
	local shapesTotal = 0
	for seed = 1, 64 do
		local side = if seed % 2 == 0 then 1 else -1
		local g = Wings.create(seed, side)
		local function fp(graph)
			local s = tostring(graph.side) .. "/" .. tostring(graph.flip) .. "/"
			for _, room in graph.rooms do
				s ..= room.id .. ":" .. room.x .. "," .. room.z .. "," .. room.w .. "," .. room.d .. "," .. room.h .. "," .. room.kind .. "," .. room.unlockNight .. ";"
			end
			for _, e in graph.edges do
				s ..= e.a .. ">" .. e.b .. "@" .. e.x .. "," .. e.z .. ";"
			end
			return s
		end
		local sig = fp(g)
		assert(Wings.validate(g), `wing invalid seed {seed}`)
		assert(sig == fp(Wings.create(seed, side)), `wing non-deterministic seed {seed}`)
		variants[sig] = true
		-- Verify non-uniform room dimensions & decoupled column-free access.
		local seenShapes = {}
		for _, room in g.rooms do
			assert(room.column == nil, `wing column leak seed {seed}`)
			seenShapes[room.w .. "x" .. room.d .. "x" .. room.h] = true
		end
		local sc = 0
		for _ in seenShapes do
			sc += 1
		end
		assert(sc >= 6, `wing needs diverse shapes seed {seed}`)
		shapesTotal = math.max(shapesTotal, sc)
		-- Verify two distinct gallery lengths around the anchor store (no teleports).
		local shortDist = Wings.shortestDistance(g, "entry_vestibule", "east_concourse", {
			entry_vestibule = true,
			short_gallery = true,
			east_concourse = true,
		})
		local longDist = Wings.shortestDistance(g, "entry_vestibule", "east_concourse", {
			entry_vestibule = true,
			long_west = true,
			long_south = true,
			east_concourse = true,
		})
		assert(
			shortDist and longDist and longDist >= shortDist + 30,
			`gallery loop lengths seed {seed}: {shortDist} vs {longDist}`
		)
		-- Verify night 10 opens full graph and has no next stage.
		local night10, nextAfter10 = Wings.limit(10, true)
		assert(
			night10 == 10 and nextAfter10 == nil and #Wings.openRooms(g, night10) == #g.rooms,
			`full graph night 10 seed {seed}`
		)
		-- Verify night 1 day starts with core loop only (locked future stages remain).
		local day1, nextAfter1 = Wings.limit(1, false)
		assert(
			day1 == 0 and nextAfter1 == 3 and #Wings.openRooms(g, day1) < #g.rooms,
			`day 1 gating seed {seed}`
		)
	end
	local vc = 0
	for _ in variants do
		vc += 1
	end
	assert(vc > 16, `wing variants too low: {vc}`)
	-- Mutation tests: broken port, overlapping room, and column-based leak must fail validation.
	local badPort = Wings.create(1, 1)
	badPort.byId.short_gallery.ports.from_entry.x += 2
	assert(not Wings.validate(badPort), "wing mutated port accepted")
	local badOverlap = Wings.create(1, 1)
	badOverlap.byId.anchor_store.w += 20
	assert(not Wings.validate(badOverlap), "wing overlapping room accepted")
	local badColumn = Wings.create(1, 1)
	badColumn.byId.anchor_store.column = 1
	assert(not Wings.validate(badColumn), "wing column field accepted")
	local badNight = Wings.create(1, 1)
	badNight.byId.food_court.unlockNight = 11
	assert(not Wings.validate(badNight), "wing night>10 accepted")
	-- Verify predicate access decoupling works independently of room.unlockNight.
	local customRoom = {
		id = "x",
		unlockNight = 99,
		access = function(_n, st)
			return st and st.hasKey == true
		end,
	}
	assert(not Wings.canEnter(customRoom, 10, {}), "custom access denied")
	assert(Wings.canEnter(customRoom, 0, { hasKey = true }), "custom access allowed")
	return vc, shapesTotal
end

local function testDiscoveries()
	-- 1. Read failure retry (2 failures then success) and permanent failure preserve known flags.
	local reads = 0
	local warns = {}
	local data = { u7 = { Lift = true, legacyNum = 42, legacyTag = "old" } }
	local storeRead = {
		GetAsync = function(_self, key)
			reads += 1
			if reads <= 2 then
				error("transient read failure")
			end
			return table.clone(data[key])
		end,
		UpdateAsync = function(_self, key, fn)
			local updated = fn(data[key])
			data[key] = updated
			return updated
		end,
	}
	local d1 = Discoveries.create({
		store = storeRead,
		wait = function() end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function(fn, ...)
			fn(...)
		end,
		warn = function(msg)
			table.insert(warns, msg)
		end,
	})
	d1.known[7] = { Survivor = true }
	assert(d1.load(7) and reads == 3, "discovery read retry")
	assert(d1.known[7].Lift and d1.known[7].Survivor, "discovery read merged monotonically")

	local permFailStore = {
		GetAsync = function()
			error("offline")
		end,
		UpdateAsync = function()
			error("offline")
		end,
	}
	local dFail = Discoveries.create({
		store = permFailStore,
		wait = function() end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function(fn, ...)
			fn(...)
		end,
		warn = function(msg)
			table.insert(warns, msg)
		end,
	})
	dFail.known[8] = { Signal = true }
	assert(not dFail.load(8) and dFail.known[8].Signal, "discovery perm read fail kept known")
	assert(#warns == 1, "discovery warn logged")

	-- 2. Legacy fields & monotonic flags preserved on write.
	d1.unlock(7, "Signal")
	assert(
		data.u7.Lift == true
			and data.u7.Signal == true
			and data.u7.Survivor == true
			and data.u7.legacyNum == 42
			and data.u7.legacyTag == "old",
		"discovery legacy & monotonic preservation"
	)

	-- 3. Two overlapping writes: unlock B happens while A is mid-UpdateAsync.
	local overlapData = { u9 = { Lift = true, legacy = "keep" } }
	local deferred = {}
	local writes = 0
	local inFlight = 0
	local maxInFlight = 0
	local dOverlap
	local overlapStore = {
		GetAsync = function(_self, key)
			return overlapData[key]
		end,
		UpdateAsync = function(_self, key, fn)
			writes += 1
			inFlight += 1
			maxInFlight = math.max(maxInFlight, inFlight)
			if writes == 1 then
				-- Simulate overlapping unlock arriving before first UpdateAsync commits.
				dOverlap.unlock(9, "Exit")
			end
			local res = fn(overlapData[key])
			overlapData[key] = res
			inFlight -= 1
			return res
		end,
	}
	dOverlap = Discoveries.create({
		store = overlapStore,
		wait = function() end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function(fn, ...)
			table.insert(deferred, { fn = fn, args = { ... } })
		end,
		warn = function() end,
	})
	dOverlap.unlock(9, "Signal")
	assert(maxInFlight == 1, "overlapping write serialized per player")
	assert(dOverlap.dirty[9] ~= nil, "dirty kept after overlapping unlock")
	while #deferred > 0 do
		local job = table.remove(deferred, 1)
		job.fn(table.unpack(job.args))
	end
	assert(writes == 2 and dOverlap.dirty[9] == nil, "deferred flush cleared dirty")
	assert(
		overlapData.u9.Lift == true
			and overlapData.u9.Signal == true
			and overlapData.u9.Exit == true
			and overlapData.u9.legacy == "keep",
		"overlapping write kept all flags & legacy field"
	)

	-- 4. Failed first write with concurrent second unlock recovers both flags.
	local recData = { u10 = { oldFlag = "v1" } }
	local recDeferred = {}
	local recCalls = 0
	local dRec
	local recStore = {
		GetAsync = function()
			return nil
		end,
		UpdateAsync = function(_self, key, fn)
			recCalls += 1
			if recCalls == 1 then
				dRec.unlock(10, "Signal")
			end
			if recCalls <= 3 then
				error("write blip")
			end
			local res = fn(recData[key])
			recData[key] = res
			return res
		end,
	}
	dRec = Discoveries.create({
		store = recStore,
		wait = function() end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function(fn, ...)
			table.insert(recDeferred, { fn = fn, args = { ... } })
		end,
		warn = function() end,
	})
	dRec.unlock(10, "Lift")
	while #recDeferred > 0 do
		local job = table.remove(recDeferred, 1)
		job.fn(table.unpack(job.args))
	end
	assert(
		recData.u10.Lift == true
			and recData.u10.Signal == true
			and recData.u10.oldFlag == "v1"
			and dRec.dirty[10] == nil,
		"failed write + concurrent unlock recovery"
	)

	-- 5. Server close flushes all dirty records & times out cleanly if store stays down.
	local closeData = {}
	local dClose = Discoveries.create({
		store = {
			GetAsync = function()
				return nil
			end,
			UpdateAsync = function(_self, key, fn)
				local res = fn(closeData[key])
				closeData[key] = res
				return res
			end,
		},
		wait = function() end,
		spawn = function() end,
		defer = function() end,
		clock = function()
			return 0
		end,
		warn = function() end,
	})
	dClose.unlock(1, "Lift")
	dClose.unlock(2, "Exit")
	-- Re-bind spawn to immediate for close flush verification.
	local closeNow = Discoveries.create({
		store = {
			GetAsync = function()
				return nil
			end,
			UpdateAsync = function(_self, key, fn)
				local res = fn(closeData[key])
				closeData[key] = res
				return res
			end,
		},
		wait = function() end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function() end,
		clock = function()
			return 0
		end,
		warn = function() end,
	})
	closeNow.dirty = dClose.dirty
	assert(
		closeNow.close() and closeData.u1.Lift == true and closeData.u2.Exit == true,
		"close flushed dirty players"
	)

	local now = 0
	local dTimeout = Discoveries.create({
		store = permFailStore,
		wait = function(sec)
			now += sec
		end,
		spawn = function(fn, ...)
			fn(...)
		end,
		defer = function() end,
		clock = function()
			return now
		end,
		closeTimeout = 1,
		warn = function() end,
	})
	dTimeout.dirty[5] = { Lift = true }
	assert(not dTimeout.close() and dTimeout.dirty[5].Lift == true, "close timeout preserved dirty")
end

return function()
	local variants = {}
	for seed = 1, 64 do
		local m = Layout.generate(seed)
		local function fingerprint(map)
			local s = map.nodes.hatch.Z .. "/" .. map.side .. map.vendor .. map.offer .. map.markup
			for _, r in map.rooms do
				s ..= r.id .. r.x .. r.z .. r.y
			end
			return s
		end
		assert(
			not m.fallback
				and Layout.valid(m)
				and fingerprint(m) == fingerprint(Layout.generate(seed)),
			`seed {seed}`
		)
		variants[fingerprint(m)] = true
		table.remove(m.edges, 6)
		assert(not Layout.valid(m), "Specs check 554")
	end
	local n = 0
	for _ in variants do
		n += 1
	end
	assert(n > 20, "Specs check 637")

	local wingVariants, wingShapes = testWings()
	testDiscoveries()

	-- Core economy, crafting, loot, lift, revive, locker, story, endless.
	local r = Run.new(Layout.generate(1))
	r.clock = 0
	local a, b = r:join(1), r:join(2)
	r.loot[1] = "radio"
	r:act(a, "take", 1)
	r:act(b, "take", 1)
	assert(a.bag.radio == 1 and not b.bag.radio, "Specs check 803")
	r:act(a, "craft", "salvage")
	assert(not r:finish(a), "Specs check 879")
	r.clock = 5
	assert(r:finish(a) and not r:finish(a) and a.bag.wire == 2, "Specs check 917")
	r:act(a, "craft", "alarm")
	r.clock = 13
	r:finish(a)
	r:act(a, "alarm")
	assert(r.alarm, "Specs check 1052")
	a.bag.radio = 1
	a.bag.wire = 1
	r:act(a, "craft", "restore")
	r.clock = 25
	r:finish(a)
	r:act(a, "sell", "fixed")
	r:act(a, "sell", "fixed")
	assert(r.money == 18, "Specs check 1213")
	r:act(a, "armor")
	assert(r.armor == 50 and r.money == 8, "Specs check 1255")

	-- Personal buy limit with ample cash + personal independence for player b.
	r.money = 100
	local price = C.vendors[r.map.offer].price + r.map.markup
	r:act(a, "buy")
	assert(r.money == 100 - price, "first buy charged")
	local balance = r.money
	r:act(a, "buy")
	assert(balance == r.money and a.purchases == 1, "personal buy limit blocked repeat")
	r:act(b, "buy")
	assert(r.money == balance - price and b.purchases == 1, "second player independent buy limit")

	-- Personal cash repair limit with ample cash; steel repair remains unlimited.
	r:act(a, "armor")
	assert(r.armor == 50, "second cash repair blocked for a")
	r:act(b, "armor")
	assert(r.armor == 100 and b.repairs == 1, "b can still cash-repair once")
	b.bag.steel = 1
	r:act(b, "armor")
	assert(r.armor == 150 and b.bag.steel == 0, "steel repair bypasses cash limit")

	-- Relay recipe gating before and after Lift (night 5).
	a.bag.steel = 1
	a.bag.wire = 2
	r:act(a, "craft", "relay")
	assert(not a.job and a.bag.steel == 1 and a.bag.wire == 2, "relay blocked before Lift")

	-- Optics content pack: lens item sale + focus recipe producing sensor.
	a.bag.lens = 1
	r:act(a, "craft", "focus")
	assert(a.job and a.job.id == "focus" and a.bag.lens == 0 and a.bag.wire == 1, "focus started")
	r.clock += C.recipes.focus.time
	assert(r:finish(a) and a.bag.sensor == 1, "focus produced sensor")
	a.bag.sensor = 0
	a.bag.wire = 2
	assert(C.shops.Optics and table.find(C.shopPool, "Optics"), "Optics shop registered")

	r.day = 5
	r:phase()
	r:act(a, "story")
	r:act(a, "story")
	assert(a.bag.core == 1 and a.unlocks.Lift, "Specs check 1471")
	r:act(a, "craft", "relay")
	assert(a.job and a.job.id == "relay" and a.bag.steel == 0 and a.bag.wire == 0, "relay started")
	r.clock += C.recipes.relay.time
	assert(r:finish(a) and a.bag.core == 2, "relay produced core after Lift")

	r.loot[2] = "core"
	r.loot[3] = "core"
	r:act(a, "take", 2)
	r:phase()
	assert(
		not r.loot[3]
			and r.loot[r.serial * #r.slots + 1] ~= nil
			and a.bag.core == 3
			and r:join(1) == a,
		"Specs check 1568"
	)

	-- Revive & reconnect while downed (retains loot, down state, hp).
	b.down = true
	r:act(a, "revive", b)
	assert(not b.down, "Specs check 1671")
	b.bag.wire = 3
	b.down = true
	b.hp = 1
	r:phase()
	r:phase()
	assert(b.bag.wire == 1 and not b.down, "dawn penalty")
	b.bag.wire = 3
	b.down = true
	b.hp = 1
	r:leave(2)
	r:act(a, "revive", b)
	assert(b.down and r:join(2) == b and b.hp == 1 and b.bag.wire == 3, "offline")
	r:act(a, "revive", b)
	local _, again = r:act(a, "revive", b)
	assert(not again and not b.down, "duplicate revive")
	r:phase()
	r:phase()
	assert(b.bag.wire == 3, "rescued bag")

	-- Locker isolation between player a and player b.
	a.bag.radio = 1
	a.selected = "radio"
	r:act(a, "stash")
	b.selected = "wire"
	r:act(b, "stash")
	assert(a.saved == "radio" and b.saved == "wire" and b.bag.wire == 2, "isolated deposits")
	b.selected = nil
	r:act(b, "stash")
	assert(
		not b.saved and b.bag.wire == 3 and a.saved == "radio" and not b.bag.radio,
		"isolated withdraw"
	)
	a.selected = nil
	r:act(a, "stash")
	assert(not a.saved and a.bag.radio == 1, "owner withdraw")

	-- Meeting beacon & two-player depot donation into bridge.
	r:act(a, "meet", "Trader")
	r:act(b, "meet", "Base")
	assert(r.meeting.pos.Y == 19, "meeting locked")
	r.clock += 36
	r:act(b, "meet", "Base")
	assert(r.meeting.pos.Y == 3, "meeting expired")
	a.bag.wire = 1
	a.selected = "wire"
	b.selected = "wire"
	r:act(a, "donate")
	r:act(b, "donate")
	assert(r.depot.wire == 2 and a.bag.wire == 0 and b.bag.wire == 2, "two-player donation")
	local edgeCount = #r.map.edges
	r:act(b, "bridge")
	r:act(b, "bridge")
	assert(
		r.depot.wire == 0
			and b.bag.wire == 2
			and r.bridge
			and #r.map.edges == edgeCount + 1
			and Layout.valid(r.map),
		"power short cut once from shared depot"
	)

	-- Night 10 & 15 events, radar, pulse, personal exit, endless.
	r.day = 10
	r:phase()
	r:act(a, "story")
	r:act(a, "story")
	a.bag.fixed = 2
	r:act(a, "lure")
	r:act(a, "lure")
	assert(a.bag.fixed == 1 and r.lureUntil == r.clock + 20, "lure consumed twice")
	r.trackers.Watcher = { Parent = true, Position = Vector3.new(0, 3, 30) }
	assert(r:warning() ~= nil, "radar")
	local stock = a.bag.core
	r:act(a, "pulse")
	r:act(a, "pulse")
	assert(a.bag.core == stock - 1 and r.stunnedUntil == r.clock + 12, "pulse double spend")
	assert(a.bag.sensor == 1 and r.signal, "signal")
	r:phase()
	r.day = 15
	r:phase()
	r:act(a, "story")
	r:act(a, "exit")
	assert(not a.evacuated, "early exit")
	r:phase()
	r:act(a, "exit")
	assert(a.evacuated and not b.evacuated and r.exitOpen, "personal exit")
	r:phase()
	r:phase()
	assert(r.day == 17 and r.exitOpen, "endless")

	-- Endless night anomalies (nights 16+) stay nil for story nights 1..15 and rotate deterministically.
	for d = 1, 15 do
		assert(Events.forNight(d, true, 17) == nil, `no anomaly on story night {d}`)
		assert(Events.forNight(d, false, 17) == nil, `no anomaly on day {d}`)
	end
	local seenAnom = {}
	for d = 16, 40 do
		local a1 = Events.forNight(d, true, 17)
		local a2 = Events.forNight(d, true, 17)
		assert(a1 and a1 == a2 and a1.speedMult > 0 and a1.shutterDamage > 0, "anomaly bounds")
		assert(Events.forNight(d, false, 17) == nil, "no anomaly on endless day")
		seenAnom[a1.id] = true
	end
	local anomCount = 0
	for _ in seenAnom do
		anomCount += 1
	end
	assert(anomCount == #Events.pool, `all endless anomalies reachable: {anomCount}`)
	-- Verify pulseBonus extends stun during surge anomaly.
	local surgeRun = Run.new(Layout.generate(1))
	local sp = surgeRun:join(1)
	surgeRun.night = true
	surgeRun.day = 16
	surgeRun.anomaly = Events.pool[2] -- surge (+4s pulse)
	sp.bag.core = 1
	surgeRun:act(sp, "pulse")
	assert(surgeRun.stunnedUntil == surgeRun.clock + 16, "surge extends pulse stun to 16s")

	-- Defeat/wipe timer resets on recovery and triggers after wipeGrace.
	local w = Run.new(Layout.generate(2))
	local p1, p2 = w:join(1), w:join(2)
	p1.down = true
	p2.down = true
	assert(w:step(C.wipeGrace - 1, 1) == "rescue", "wipe grace holds")
	p1.down = false
	assert(w:step(1, 1) == "running" and w.lost == 0, "wipe timer resets on stand")
	p1.down = true
	assert(w:step(C.wipeGrace - 0.5, 1) == "rescue", "wipe timer restarts")
	assert(w:step(0.5, 1) == "lost", "wipe triggers defeat")

	-- Server cap of 4 players & concurrent spend guard.
	local cap = Run.new(Layout.generate(3))
	local c1, c2, c3, c4 = cap:join(1), cap:join(2), cap:join(3), cap:join(4)
	assert(c1 and c2 and c3 and c4, "4 players allowed")
	local c5, capMsg = cap:join(5)
	assert(not c5 and capMsg ~= nil, "5th player blocked")
	assert(cap:join(2) == c2, "existing player can reconnect at cap")
	local spendPrice = C.vendors[cap.map.offer].price + cap.map.markup
	cap.money = spendPrice
	cap:act(c1, "buy")
	cap:act(c2, "buy")
	assert(cap.money == 0 and c1.purchases == 1 and c2.purchases == 0, "concurrent cash spend")
	cap.depot.wire = 2
	cap:act(c3, "bridge")
	cap:act(c4, "bridge")
	assert(cap.depot.wire == 0 and cap.bridge, "concurrent depot spend")

	-- Preview-mode wing loot slots decouple from columns and honor unlockNight.
	local pmap = Layout.generate(17)
	pmap.preview = true
	local prun = Run.new(pmap)
	assert(prun.wingNight == 0, "preview starts night 0")
	local day1WingLoot = 0
	for i, spot in prun.slots do
		assert(spot.column == nil, "loot slot has no column")
		if spot.wingRoom and prun.loot[prun.serial * #prun.slots + i] then
			day1WingLoot += 1
		end
	end
	assert(day1WingLoot == #Wings.openRooms(pmap.wings, 0), "day 1 loot matches open wing rooms")
	prun.day = 10
	prun:phase()
	assert(prun.wingNight == 10 and prun.nextSector == nil, "preview night 10 unlocked")
	local night10Open = #Wings.openRooms(pmap.wings, 10)
	assert(night10Open == #pmap.wings.rooms, "night 10 opens all wing rooms")

	return "PASS 64 core/"
		.. n
		.. " + 64 wings/"
		.. wingVariants
		.. " ("
		.. wingShapes
		.. " shapes) / discoveries / coop-domain / cap / wipe / endless-events"
end
