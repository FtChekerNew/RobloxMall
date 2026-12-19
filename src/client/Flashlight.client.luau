--!strict
-- Local tactical flashlight for night exploration (A Dusty Trip / 99 Nights inspired).
-- Automatically turns on at nightfall, off at dawn; toggle anytime with [F].
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")

local pl = Players.LocalPlayer
local enabled = workspace:GetAttribute("Night") == true
local userOverride: boolean? = nil

local holder = Instance.new("Part")
holder.Name = "MeridianFlashlightRig"
holder.Size = Vector3.new(0.2, 0.2, 0.2)
holder.Transparency = 1
holder.Anchored = true
holder.CanCollide = false
holder.CanTouch = false
holder.CanQuery = false
holder.Parent = workspace

local beam = Instance.new("SpotLight")
beam.Face = Enum.NormalId.Front
beam.Angle = 54
beam.Range = 48
beam.Brightness = 2.8
beam.Color = Color3.fromHex("FFF0D2")
beam.Shadows = true
beam.Enabled = enabled
beam.Parent = holder

-- Soft short-range fill around player so close props stay readable inside pitch-black haze.
local closeFill = Instance.new("PointLight")
closeFill.Range = 14
closeFill.Brightness = 0.38
closeFill.Color = Color3.fromHex("D6E2EC")
closeFill.Shadows = false
closeFill.Enabled = enabled
closeFill.Parent = holder

local function syncState()
	local night = workspace:GetAttribute("Night") == true
	local evacuated = pl:GetAttribute("Evacuated") == true
	local want = if evacuated then false elseif userOverride ~= nil then userOverride else night
	enabled = want
	beam.Enabled = want
	closeFill.Enabled = want
end

workspace:GetAttributeChangedSignal("Night"):Connect(function()
	userOverride = nil
	syncState()
end)
pl:GetAttributeChangedSignal("Evacuated"):Connect(syncState)

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.KeyCode == Enum.KeyCode.F then
		userOverride = not enabled
		syncState()
	end
end)

RunService.RenderStepped:Connect(function()
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	holder.CFrame = cam.CFrame
end)

syncState()
