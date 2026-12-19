-- Studio Play Server only. Pause with TestSpeed=0 during daytime, one test player.
local src = game.ServerScriptService.MallServer
local build = require(src.World)
local make = require(src.Layout)
local Run = require(src.Run)
local path = game:GetService("PathfindingService")
	:CreatePath({ AgentCanJump = false, AgentRadius = 2 })
local old = workspace.Meridian
local hr = game.Players:GetPlayers()[1].Character.HumanoidRootPart
local anchored = hr.Anchored
local cf = hr.CFrame
hr.Anchored = true
hr.CFrame = CFrame.new(0, 60, 0)
old.Parent = game.ServerStorage
local count = 0
local failures = {}
local active
local ok, err = pcall(function()
	for i = 1, 20 do
		local map = make.generate(i)
		local state = Run.new(map)
		local world = build(state, function() end)
		world.update()
		active = world.root
		task.wait(1)
		local base = Vector3.new(0, 3, 46)
		local goals = {
			map.nodes[map.vendor] + Vector3.new(-map.side * 17, 3, 0),
			Vector3.new(-map.side * 30, 3, 0),
		}
		for _, p in active.Goods:GetChildren() do
			table.insert(goals, p.Position - Vector3.new(0, 1, math.sign(p.Position.Z) * 4))
		end
		for j, g in goals do
			for _, reverse in { false, true } do
				path:ComputeAsync(if reverse then g else base, if reverse then base else g)
				count += 1
				if path.Status ~= Enum.PathStatus.Success then
					table.insert(failures, i .. "/" .. j .. "/" .. tostring(reverse))
				end
			end
		end
		-- Walk the service loop one segment at a time. Reject detours via main doors.
		local via = {
			Vector3.new(-map.side * 29, 3, map.nodes.hatch.Z),
			map.nodes.hatch + Vector3.new(0, 3, 0),
			Vector3.new(-map.side * 43, 3, -40),
			map.nodes.dock + Vector3.new(0, 3, 0),
			Vector3.new(-map.side * 30, 3, -57),
		}
		for j = 2, #via do
			for _, rev in { false, true } do
				local a, b = via[j - 1], via[j]
				path:ComputeAsync(if rev then b else a, if rev then a else b)
				count += 1
				local length = 0
				local prev = if rev then b else a
				for _, point in path:GetWaypoints() do
					length += (point.Position - prev).Magnitude
					prev = point.Position
				end
				if path.Status ~= Enum.PathStatus.Success or length > (b - a).Magnitude + 11 then
					table.insert(failures, i .. "/dock" .. j .. "/" .. tostring(rev))
				end
			end
		end
		local actor = state:join(1)
		actor.bag.wire = 2
		state:act(actor, "bridge")
		world.update()
		task.wait(0.55)
		local start = Vector3.new(12 * map.side, 19, 32)
		local stop = Vector3.new(12 * map.side, 19, -32)
		for _, rev in { false, true } do
			local from = if rev then stop else start
			path:ComputeAsync(from, if rev then start else stop)
			local total = 0
			for _, wp in path:GetWaypoints() do
				total += (wp.Position - from).Magnitude
				from = wp.Position
			end
			count += 1
			if path.Status ~= Enum.PathStatus.Success or total > 76 then
				table.insert(failures, i .. "/bridge/" .. tostring(rev))
			end
		end
		active:Destroy()
	end
end)
if active then
	active:Destroy()
end
old.Parent = workspace
hr.CFrame = cf
hr.Anchored = anchored
return { ok, err or "", count, #failures, table.concat(failures, ","):sub(1, 280) }
