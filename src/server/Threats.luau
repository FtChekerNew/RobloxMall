--!nonstrict
local C = require(script.Parent.Catalog)
local Players = game:GetService("Players")
local Path = game:GetService("PathfindingService")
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
	eye.Size = if kind == "Listener" then Vector3.new(0.3, 4, 2.2) else Vector3.new(2.8, 0.4, 2.2)
	eye.Parent = body
	eye.Position = body.Position + Vector3.new(0, 1.3, 0)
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
	limb(Vector3.new(0, 2.4, 0), Vector3.new(2, 1.4, 1.8), "252D32", 0.16)
	for _, d in { -1, 1 } do
		limb(
			Vector3.new(d * 1.52, 0, 0),
			Vector3.new(0.42, if listener then 5.8 else 4, 0.74),
			"23242B",
			d * 0.19
		)
		limb(Vector3.new(d * 0.54, -2.35, 0), Vector3.new(0.55, 1.3, 0.8), "1B2327", 0)
		limb(
			Vector3.new(d * 1.15, 2.4, 0),
			Vector3.new(0.35, if listener then 2.8 else 0.8, 0.65),
			spec.color,
			d * -0.21
		)
	end
	local light = Instance.new("PointLight")
	light.Color = eye.Color
	light.Range = 15
	light.Brightness = 2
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
					and hr.Position.Z < 40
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
				local inside = goal.Z > 40 and goal.Y < 14
				if inside and run.armor > 0 then
					goal = Vector3.new(0, 3, 37)
				end
				if (goal - body.Position).Magnitude < 5 and os.clock() - last > 2 then
					last = os.clock()
					if diverted then
						task.wait(0.18)
						continue
					end
					if inside and run.armor > 0 then
						run.armor = math.max(0, run.armor - 25)
					else
						local owner = Players:GetPlayerFromCharacter(target.Parent)
						if owner then
							local params = RaycastParams.new()
							params.FilterType = Enum.RaycastFilterType.Exclude
							params.FilterDescendantsInstances = { figure, owner.Character }
							params.RespectCanCollide = true
							if
								not workspace:Raycast(body.Position, goal - body.Position, params)
							then
								light.Brightness = 6
								task.wait(0.45)
								light.Brightness = 2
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
				elseif
					pcall(function()
						path:ComputeAsync(body.Position, goal)
					end) and path.Status == Enum.PathStatus.Success
				then
					local untilTime = os.clock() + 0.85
					for i, w in path:GetWaypoints() do
						if i == 1 then
							continue
						end
						local nextPos = w.Position + Vector3.new(0, 3, 0)
						while
							body.Parent
							and run.night
							and os.clock() < untilTime
							and run.clock >= run.stunnedUntil
						do
							local diff = nextPos - body.Position
							if diff.Magnitude < 0.55 then
								break
							end
							local dest = body.Position
								+ diff.Unit * math.min(diff.Magnitude, spec.speed * 0.05)
							local dir = Vector3.new(diff.X, 0, diff.Z)
							figure:PivotTo(
								if dir.Magnitude > 0.01
									then CFrame.lookAt(dest, dest + dir)
									else CFrame.new(dest)
							)
							task.wait(0.05)
						end
						if os.clock() >= untilTime then
							break
						end
					end
				end
			end
			task.wait(0.18)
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
