--!strict
local C = require(script.Parent.Catalog)
type Bag = { [string]: number }
type Owner = { bag: Bag, selected: string? }
local Inventory = {}
local items: { [string]: any } = C.items :: any
function Inventory.add(p: Owner, k: string, n: number)
	assert(items[k] ~= nil and n % 1 == 0, "Invalid item mutation")
	local balance = (p.bag[k] or 0) + n
	assert(balance >= 0, "Negative balance")
	p.bag[k] = balance
end
function Inventory.has(p: Owner, k: string, n: number?): boolean
	return (p.bag[k] or 0) >= (n or 1)
end
function Inventory.select(p: Owner, cycle: boolean): string?
	local keys: { string } = {}
	for key, n in p.bag do
		if n > 0 then
			table.insert(keys, key)
		end
	end
	table.sort(keys)
	local index = if p.selected then table.find(keys, p.selected) else nil
	if not index then
		p.selected = keys[1]
	elseif cycle then
		p.selected = keys[(index % #keys) + 1]
	end
	return p.selected
end
return Inventory
