--!nonstrict
local Layout = require(script.Parent.Layout)
local Run = require(script.Parent.Run)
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
	r.money = 12 + r.map.markup
	r:act(a, "buy")
	local balance = r.money
	r:act(a, "buy")
	assert(balance == r.money, "Specs check 1383")
	r.day = 5
	r:phase()
	r:act(a, "story")
	r:act(a, "story")
	assert(a.bag.core == 1, "Specs check 1471")
	r.loot[2] = "core"
	r.loot[3] = "core"
	r:act(a, "take", 2)
	r:phase()
	assert(
		not r.loot[3]
			and r.loot[r.serial * #r.slots + 1] ~= nil
			and a.bag.core == 2
			and r:join(1) == a,
		"Specs check 1568"
	)
	b.down = true
	r:act(a, "revive", b)
	assert(not b.down, "Specs check 1671")
	b.bag.wire = 3
	b.down = true
	r:phase()
	r:phase()
	assert(b.bag.wire == 1 and not b.down, "dawn penalty")
	b.bag.wire = 3
	b.down = true
	b.online = false
	r:act(a, "revive", b)
	assert(b.down and r:join(2) == b, "offline")
	r:act(a, "revive", b)
	local _, again = r:act(a, "revive", b)
	assert(not again and not b.down, "duplicate revive")
	r:phase()
	r:phase()
	assert(b.bag.wire == 3, "rescued bag")
	b.selected = "wire"
	r:act(b, "stash")
	assert(b.bag.wire == 2 and b.saved == "wire", "deposit")
	b.selected = nil
	r:act(b, "stash")
	assert(b.bag.wire == 3 and not b.saved, "withdraw")
	r:act(a, "meet", "Trader")
	r:act(b, "meet", "Base")
	assert(r.meeting.pos.Y == 19, "meeting locked")
	r.clock += 36
	r:act(b, "meet", "Base")
	assert(r.meeting.pos.Y == 3, "meeting expired")
	local edgeCount = #r.map.edges
	r:act(b, "bridge")
	r:act(b, "bridge")
	assert(
		b.bag.wire == 1 and r.bridge and #r.map.edges == edgeCount + 1 and Layout.valid(r.map),
		"power short cut once"
	)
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
	return "PASS 64 seeds / "
		.. n
		.. " layouts / economy / loot / lift / revive / locker / story / endless"
end
