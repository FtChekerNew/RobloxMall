--!nonstrict
local Rules = {}
function Rules.validate(c)
	local function positive(v)
		return type(v) == "number" and v > 0 and v < math.huge and v % 1 == 0
	end
	assert(
		positive(c.day) and positive(c.night) and positive(c.maxPlayers) and positive(c.finale),
		"invalid round"
	)
	local function items(list)
		assert(next(list), "empty recipe")
		for id, n in list do
			assert(c.items[id] and positive(n), "invalid recipe component " .. id)
		end
	end
	for id, row in c.items do
		assert(row[1] ~= "" and positive(row[2]), "invalid sale " .. id)
	end
	local seen = {}
	assert(#c.shopPool >= 3, "three shops required")
	for _, id in c.shopPool do
		local shop = c.shops[id]
		assert(
			shop and not seen[id] and #shop.stock >= 1 and #shop.stock <= 5,
			"invalid shop " .. id
		)
		seen[id] = true
		for _, item in shop.stock do
			assert(c.items[item], "unknown stock " .. item)
		end
	end
	local flags = { Survivor = true }
	for day, event in c.story do
		assert(
			positive(day) and day <= c.finale and c.items[event.reward] and not flags[event.flag],
			"invalid event"
		)
		flags[event.flag] = true
	end
	for _, recipe in c.recipes do
		items(recipe.need)
		items(recipe.give)
		assert(
			positive(recipe.time) and (not recipe.requires or flags[recipe.requires]),
			"recipe gating"
		)
	end
	assert(#c.stations == 3 and c.recipes.relay, "invalid benches")
	for _, id in c.stations do
		assert(c.recipes[id], "invalid bench " .. id)
	end
	assert(#c.vendors > 0, "empty market")
	for _, v in c.vendors do
		assert(
			c.items[v.offer] and positive(v.price) and v.price >= c.items[v.offer][2],
			"invalid vendor price"
		)
	end
	for _, w in c.waves do
		local spec = c.enemies[w.kind]
		assert(
			spec and positive(w.from) and positive(spec.damage) and positive(spec.speed),
			"invalid threat"
		)
	end
	for _, entry in { c.daily, c.build } do
		for k, n in entry do
			assert(positive(n), "invalid " .. k)
		end
	end
	return flags
end
return Rules
