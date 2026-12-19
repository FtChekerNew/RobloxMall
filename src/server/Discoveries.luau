--!nonstrict
-- Only monotonic unlocks cross runs. Studio never opens a live store.
local studio = game:GetService("RunService"):IsStudio()
local store = if not studio
	then game:GetService("DataStoreService"):GetDataStore("MallDiscoveries_v1")
	else nil
local D = { known = {}, dirty = {}, busy = {} }
function D.load(id)
	if not store or D.known[id] then
		return
	end
	for i = 1, 3 do
		local ok, v = pcall(function()
			return store:GetAsync("u" .. id)
		end)
		if ok then
			D.known[id] = D.known[id] or (v and v.Lift == true)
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
	for i = 1, 3 do
		local ok = pcall(function()
			store:UpdateAsync("u" .. id, function(old)
				local data = old or {}
				data.Lift = true
				return data
			end)
		end)
		if ok then
			D.dirty[id] = nil
			break
		end
		task.wait(i)
	end
	D.busy[id] = nil
	if D.dirty[id] then
		warn("Discovery pending retry")
	end
end
function D.unlock(id)
	D.known[id] = true
	if store then
		D.dirty[id] = true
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
