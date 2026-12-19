--!nonstrict
local C = require(script.Parent.Catalog)
local Players = game:GetService("Players")
local Path = game:GetService("PathfindingService")
local function inBase(pos)
	return pos.Z > 40 and pos.Y < 14 and math.abs(pos.X) < 38
end
local function spawnEnemy(world, run, kind, hit)
	local spec = C.enemies[kind]
	local body = Instance.new("Part")
	body.Name = kind
	body.Size = Vector3.new(2.6, 6, 2)
	body.Anchored = true
	body.CanCollide = false
	body.Color = Color3.fromHex("101621")
	body.Position = if kind == "Listener"
		then run.map.nodes.dock + Vector3.new(0, 3, 0)
		else Vector3.new(0, 3, -34)
	run.trackers[kind] = body
	body.Parent = world.root
	local eye = body:Clone()
	eye.Name = "Signal"
	eye.Material = Enum.Material.Neon
	eye.Color = Color3.fromHex(spec.color)
	eye.Size = if kind == "Listener"
		then Vector3.new(0.18, 2.2, 1.2)
		else Vector3.new(1.8, 0.2, 1.55)
	eye.Parent = body
	eye.Position = body.Position + Vector3.new(0, 1.9, 0)
	local figure = Instance.new("Model")
	figure.Name = kind .. "Rig"
	figure.PrimaryPart = body
	figure.Parent = world.root
	body.Parent = figure
	local function limb(offset, size, color, tilt)
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = false
		p.Material = Enum.Material.Metal
		p.Size = size
		p.Color = Color3.fromHex(color)
		p.CFrame = body.CFrame * CFrame.new(offset) * CFrame.Angles(0, 0, tilt)
		p.Parent = figure
	end
	local listener = kind == "Listener"
	body.Size = Vector3.new(1.7, 4.6, 1.3)
	limb(Vector3.new(0, 2.4, 0), Vector3.new(2, 1.4, 1.8), "1D2328", 0.16)
	for _, d in { -1, 1 } do
		limb(
			Vector3.new(d * 1.52, 0, 0),
			Vector3.new(0.42, if listener then 5.8 else 4, 0.74),
			"1A1D22",
			d * 0.19
		)
		limb(Vector3.new(d * 0.54, -2.35, 0), Vector3.new(0.55, 1.3, 0.8), "151A1E", 0)
		limb(
			Vector3.new(d * 1.15, 2.4, 0),
			Vector3.new(0.3, if listener then 2.4 else 0.65, 0.5),
			if listener then "2A474A" else "4D2D24",
			d * -0.21
		)
	end
	local light = Instance.new("PointLight")
	light.Color = eye.Color
	light.Range = 9
	light.Brightness = 0.85
	light.Shadows = true
	light.Parent = eye
	local path = Path:CreatePath({
		AgentRadius = 2,
		AgentHeight = 5,
		AgentCanJump = false,
		WaypointSpacing = 5,
	})
	task.spawn(function()
		local last = 0
		local generation = run.serial
		local waypoints = {}
		local wpIndex = 2
		local lastGoal = nil
		local nextRepath = 0
		local lastDiverted = false
		while body.Parent and run.night and not run.ended and generation == run.serial do
			if run.clock < run.stunnedUntil then
				light.Enabled = false
				task.wait(0.2)
				continue
			end
			light.Enabled = true
			local target, dist = nil, math.huge
			local diverted = run.lureUntil > run.clock
			for _, pl in Players:GetPlayers() do
				local hr = pl.Character and pl.Character:FindFirstChild("HumanoidRootPart")
				local p = run.players[pl.UserId]
				if not hr or not p or p.down or p.evacuated then
					continue
				end
				local d = (hr.Position - body.Position).Magnitude
				if
					kind == "Listener"
					and hr.AssemblyLinearVelocity.Magnitude < 2
					and d > 9
					and not inBase(hr.Position)
				then
					continue
				end
				if d < dist then
					target, dist = hr, d
				end
			end
			if target or diverted then
				local goal = if diverted
					then run.map.nodes.dock + Vector3.new(0, 3, 0)
					else target.Position
				local inside = not diverted and inBase(goal)
				if inside and run.armor > 0 then
					goal = Vector3.new(0, 3, 37)
				end
				local goalDist = (goal - body.Position).Magnitude
				local anomaly = run.anomaly
				local speedMult = if anomaly then anomaly.speedMult else 1
				local shutterDmg = if anomaly then anomaly.shutterDamage else 25
				if goalDist < 5 and os.clock() - last > 2 then
					last = os.clock()
					if diverted then
						task.wait(0.18)
						continue
					end
					if inside and run.armor > 0 then
						run.armor = math.max(0, run.armor - shutterDmg)
					elseif target then
						local owner = Players:GetPlayerFromCharacter(target.Parent)
						if owner then
							local params = RaycastParams.new()
							params.FilterType = Enum.RaycastFilterType.Exclude
							params.FilterDescendantsInstances = { figure, owner.Character }
							params.RespectCanCollide = true
							if
								not workspace:Raycast(body.Position, goal - body.Position, params)
							then
								light.Brightness = 2.4
								task.wait(0.45)
								light.Brightness = 0.85
								if
									body.Parent
									and target.Parent
									and (target.Position - body.Position).Magnitude <= 5.5
									and run.night
									and run.serial == generation
									and run.clock >= run.stunnedUntil
									and run.clock >= run.lureUntil
									and not run.ended
									and not workspace:Raycast(
										body.Position,
										target.Position - body.Position,
										params
									)
								then
									hit(target, spec.damage)
								end
							end
						end
					end
				else
					local now = os.clock()
					local goalMoved = not lastGoal or (goal - lastGoal).Magnitude > 10
					if
						diverted ~= lastDiverted
						or goalMoved
						or now >= nextRepath
						or wpIndex > #waypoints
					then
						lastDiverted = diverted
						lastGoal = goal
						-- Adaptive repath interval reduces CPU thrash on long wing routes.
						local interval = math.clamp(0.75 + goalDist / 160, 0.85, 2.2)
						local ok = pcall(function()
							path:ComputeAsync(body.Position, goal)
						end)
						if ok and path.Status == Enum.PathStatus.Success then
							waypoints = path:GetWaypoints()
							wpIndex = 2
							nextRepath = now + interval
						else
							nextRepath = now + 0.5
						end
					end
					local stepUntil = os.clock() + 0.35
					while
						wpIndex <= #waypoints
						and body.Parent
						and run.night
						and not run.ended
						and generation == run.serial
						and os.clock() < stepUntil
						and run.clock >= run.stunnedUntil
						and (run.lureUntil > run.clock) == diverted
					do
						local nextPos = waypoints[wpIndex].Position + Vector3.new(0, 3, 0)
						local diff = nextPos - body.Position
						if diff.Magnitude < 0.85 then
							wpIndex += 1
							continue
						end
						local dest = body.Position
							+ diff.Unit
								* math.min(diff.Magnitude, spec.speed * speedMult * 0.05)
						local dir = Vector3.new(diff.X, 0, diff.Z)
						figure:PivotTo(
							if dir.Magnitude > 0.01
								then CFrame.lookAt(dest, dest + dir)
								else CFrame.new(dest)
						)
						task.wait(0.05)
					end
				end
			end
			task.wait(0.08)
		end
		figure:Destroy()
	end)
end
return function(world, run, hit)
	for _, w in C.waves do
		if run.day >= w.from then
			spawnEnemy(world, run, w.kind, hit)
		end
	end
end
