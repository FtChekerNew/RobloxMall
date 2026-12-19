--!nonstrict
-- Only monotonic unlocks cross runs. Studio never opens a live store.
local studio = game:GetService("RunService"):IsStudio()
local store = if not studio
	then game:GetService("DataStoreService"):GetDataStore("MallDiscoveries_v1")
	else nil
local D = { known = {}, dirty = {}, busy = {} }
function D.load(id)
	if not store then
		return
	end
	for i = 1, 3 do
		local ok, v = pcall(function()
			return store:GetAsync("u" .. id)
		end)
		if ok then
			local known = D.known[id] or {}
			for _, flag in { "Lift", "Signal", "Exit", "Survivor" } do
				if v and v[flag] == true then
					known[flag] = true
				end
			end
			D.known[id] = known
			return
		end
		task.wait(i)
	end
	warn("Discovery read failed")
end
function D.flush(id)
	if not store or D.busy[id] or not D.dirty[id] then
		return
	end
	D.busy[id] = true
	local pending = D.dirty[id]
	for i = 1, 3 do
		local ok = pcall(function()
			store:UpdateAsync("u" .. id, function(old)
				local data = old or {}
				for key in pending do
					data[key] = true
				end
				return data
			end)
		end)
		if ok then
			if D.dirty[id] == pending then
				D.dirty[id] = nil
			end
			break
		end
		task.wait(i)
	end
	D.busy[id] = nil
	if D.dirty[id] then
		if D.dirty[id] ~= pending then
			task.defer(D.flush, id)
		else
			warn("Discovery pending retry")
		end
	end
end
function D.unlock(id, flag)
	local flags = table.clone(D.known[id] or {})
	flags[flag] = true
	D.known[id] = flags
	if store then
		D.dirty[id] = flags
		task.spawn(D.flush, id)
	end
end
if store then
	task.spawn(function()
		while task.wait(30) do
			for id in D.dirty do
				task.spawn(D.flush, id)
			end
		end
	end)
	game:BindToClose(function()
		for id in D.dirty do
			task.spawn(D.flush, id)
		end
		local limit = os.clock() + 23
		while next(D.dirty) and os.clock() < limit do
			task.wait(0.25)
		end
	end)
end
return D
