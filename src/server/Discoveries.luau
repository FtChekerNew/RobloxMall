--!nonstrict
-- Studio tests stay in memory and never open a live DataStore.
-- Use create(opts) to inject a fake store adapter for deterministic unit tests.
local FLAGS = { "Lift", "Signal", "Exit", "Survivor" }
local function create(opts)
	local config = opts or {}
	local store = config.store
	local waitFn = config.wait or task.wait
	local spawnFn = config.spawn or task.spawn
	local deferFn = config.defer or task.defer
	local clockFn = config.clock or os.clock
	local warnFn = config.warn or warn
	local closeTimeout = config.closeTimeout or 23
	local D = { known = {}, dirty = {}, busy = {}, flags = FLAGS }
	function D.load(id)
		if not store then
			return false
		end
		for i = 1, 3 do
			local ok, v = pcall(function()
				return store:GetAsync("u" .. id)
			end)
			if ok then
				local known = table.clone(D.known[id] or {})
				if type(v) == "table" then
					for _, flag in FLAGS do
						if v[flag] == true then
							known[flag] = true
						end
					end
				end
				D.known[id] = known
				return true
			end
			waitFn(i)
		end
		warnFn("Discovery read failed")
		return false
	end
	function D.flush(id)
		if not store or D.busy[id] or not D.dirty[id] then
			return false
		end
		D.busy[id] = true
		local pending = D.dirty[id]
		local flushed = false
		for i = 1, 3 do
			local ok = pcall(function()
				store:UpdateAsync("u" .. id, function(old)
					local data = if type(old) == "table" then table.clone(old) else {}
					for key, val in pending do
						if val == true then
							data[key] = true
						end
					end
					return data
				end)
			end)
			if ok then
				flushed = true
				if D.dirty[id] == pending then
					D.dirty[id] = nil
				end
				break
			end
			waitFn(i)
		end
		D.busy[id] = nil
		if D.dirty[id] then
			if D.dirty[id] ~= pending then
				deferFn(D.flush, id)
			else
				warnFn("Discovery pending retry")
			end
		end
		return flushed
	end
	function D.unlock(id, flag)
		local flags = table.clone(D.known[id] or {})
		flags[flag] = true
		D.known[id] = flags
		if store then
			local dirty = table.clone(D.dirty[id] or {})
			for key, val in flags do
				if val == true then
					dirty[key] = true
				end
			end
			D.dirty[id] = dirty
			spawnFn(D.flush, id)
		end
	end
	function D.close()
		if not store then
			return true
		end
		for id in D.dirty do
			if not D.busy[id] then
				spawnFn(D.flush, id)
			end
		end
		local limit = clockFn() + closeTimeout
		while next(D.dirty) and clockFn() < limit do
			waitFn(0.25)
		end
		return next(D.dirty) == nil
	end
	return D
end
local studio = game:GetService("RunService"):IsStudio()
local liveStore = if not studio
	then game:GetService("DataStoreService"):GetDataStore("MallDiscoveries_v1")
	else nil
local default = create({ store = liveStore })
default.create = create
if liveStore then
	task.spawn(function()
		while task.wait(30) do
			for id in default.dirty do
				task.spawn(default.flush, id)
			end
		end
	end)
	game:BindToClose(default.close)
end
return default
