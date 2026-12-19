--!nonstrict
local C = require(script.Parent.Catalog)
local Wings = require(script.Parent.Wings)
local Loot = {}
-- Plan once per layout. Geometry reads the very same positions as the route tests.
function Loot.plan(map)
	local slots = {}
	for _, room in map.rooms do
		local shop = C.shops[room.id]
		if not shop then
			continue
		end
		for i, item in shop.stock do
			local dx = (i - (#shop.stock + 1) / 2) * math.min(6, 15 / math.max(1, #shop.stock - 1))
			table.insert(
				slots,
				{ x = room.x + dx, y = room.y + 4, z = room.z * 54, item = item, room = room.id }
			)
		end
	end
	local count = #slots
	if not map.preview then
		return slots, count
	end
	for _, room in map.wings.rooms do
		table.insert(slots, {
			x = room.x,
			y = 4,
			z = room.z,
			item = Wings.types[room.kind][3],
			room = room.name,
			wingRoom = room.id,
			anchor = room.anchor,
		})
	end
	return slots, count
end
function Loot.refill(r)
	local result = {}
	local count = #r.slots
	r.wingNight, r.nextSector = Wings.limit(r.day, r.night)
	local choice = (r.day + r.map.seed) % r.coreCount + 1
	for i, spot in r.slots do
		if spot.wingRoom then
			local room = r.map.wings.byId[spot.wingRoom]
			if not Wings.canEnter(room, r.wingNight, r) then
				continue
			end
		end
		if
			r.night
			and choice ~= i
			and not spot.anchor
			and (not spot.wingRoom or (i + r.day + r.map.seed) % 5 ~= 0)
		then
			continue
		end
		result[r.serial * count + i] = if r.night then "core" else spot.item
	end
	r.loot = result
end
return Loot
