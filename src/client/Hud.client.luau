--!nonstrict
-- Meridian 0.5 HUD — ported directly from Figma "Meridian — HUD & Wayfinding".
local pl = game:GetService("Players").LocalPlayer
local Players = game:GetService("Players")

local DARK_GLASS = Color3.fromHex("16242B")
local MALL_TEAL = Color3.fromHex("176A70")
local WARM_CHALK = Color3.fromHex("E3DAC5")
local AMBER = Color3.fromHex("FFAC48")
local BRONZE = Color3.fromHex("B5814B")
local THREAT_RED = Color3.fromHex("FF4826")
local PULSE_CYAN = Color3.fromHex("78FFEE")

local gui = Instance.new("ScreenGui")
gui.Name = "Meridian"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
gui.Parent = pl:WaitForChild("PlayerGui")

local function addStroke(parent, color, thickness, transparency)
	local s = Instance.new("UIStroke")
	s.Color = color
	s.Thickness = thickness
	s.Transparency = transparency or 0
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

local function addCorner(parent, radius)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius)
	c.Parent = parent
end

local function addPad(parent, top, bot, left, right)
	local p = Instance.new("UIPadding")
	p.PaddingTop = UDim.new(0, top)
	p.PaddingBottom = UDim.new(0, bot)
	p.PaddingLeft = UDim.new(0, left)
	p.PaddingRight = UDim.new(0, right)
	p.Parent = parent
end

-- TopHUD unified dark glass panel (status line + contextual goal/hint).
local topPanel = Instance.new("Frame")
topPanel.Name = "TopHUD"
topPanel.AnchorPoint = Vector2.new(0.5, 0)
topPanel.Position = UDim2.new(0.5, 0, 0, 8)
topPanel.Size = UDim2.new(0.94, 0, 0, 52)
topPanel.BackgroundColor3 = DARK_GLASS
topPanel.BackgroundTransparency = 0.12
topPanel.BorderSizePixel = 0
topPanel.Parent = gui
addCorner(topPanel, 4)
addStroke(topPanel, BRONZE, 1, 0.55)
addPad(topPanel, 5, 5, 14, 14)
local topSize = Instance.new("UISizeConstraint")
topSize.MaxSize = Vector2.new(440, 56)
topSize.Parent = topPanel
local topList = Instance.new("UIListLayout")
topList.HorizontalAlignment = Enum.HorizontalAlignment.Center
topList.VerticalAlignment = Enum.VerticalAlignment.Center
topList.Padding = UDim.new(0, 2)
topList.SortOrder = Enum.SortOrder.LayoutOrder
topList.Parent = topPanel

local function makeTopLine(order, color, font)
	local t = Instance.new("TextLabel")
	t.LayoutOrder = order
	t.Size = UDim2.new(1, 0, 0, 20)
	t.BackgroundTransparency = 1
	t.Font = font
	t.TextScaled = true
	t.TextColor3 = color
	local ts = Instance.new("UITextSizeConstraint")
	ts.MaxTextSize = 14
	ts.Parent = t
	t.Text = ""
	t.Parent = topPanel
	return t
end

local bar = makeTopLine(1, WARM_CHALK, Enum.Font.GothamMedium)
local hint = makeTopLine(2, AMBER, Enum.Font.GothamBold)

-- Compact Threat / Pulse AlertPill under TopHUD (shown only when active).
local alertPill = Instance.new("Frame")
alertPill.Name = "AlertPill"
alertPill.AnchorPoint = Vector2.new(0.5, 0)
alertPill.Position = UDim2.new(0.5, 0, 0, 68)
alertPill.Size = UDim2.new(0.68, 0, 0, 28)
alertPill.BackgroundColor3 = DARK_GLASS
alertPill.BackgroundTransparency = 0.08
alertPill.BorderSizePixel = 0
alertPill.Visible = false
alertPill.Parent = gui
addCorner(alertPill, 4)
local alertStroke = addStroke(alertPill, THREAT_RED, 1.5, 0.25)
addPad(alertPill, 0, 0, 12, 12)
local alertSize = Instance.new("UISizeConstraint")
alertSize.MaxSize = Vector2.new(340, 30)
alertSize.Parent = alertPill
local alertLayout = Instance.new("UIListLayout")
alertLayout.FillDirection = Enum.FillDirection.Horizontal
alertLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
alertLayout.VerticalAlignment = Enum.VerticalAlignment.Center
alertLayout.Padding = UDim.new(0, 8)
alertLayout.Parent = alertPill
local alertDot = Instance.new("Frame")
alertDot.Size = UDim2.fromOffset(7, 7)
alertDot.BackgroundColor3 = THREAT_RED
alertDot.BorderSizePixel = 0
alertDot.Parent = alertPill
addCorner(alertDot, 4)
local alertText = Instance.new("TextLabel")
alertText.Size = UDim2.new(1, -18, 1, 0)
alertText.BackgroundTransparency = 1
alertText.Font = Enum.Font.GothamBold
alertText.TextScaled = true
alertText.TextColor3 = THREAT_RED
local ats = Instance.new("UITextSizeConstraint")
ats.MaxTextSize = 13
ats.Parent = alertText
alertText.Text = ""
alertText.Parent = alertPill

-- TeamDirection compass pill (meeting beacon or downed ally).
local marker = Instance.new("TextLabel")
marker.Name = "TeamDirection"
marker.AnchorPoint = Vector2.new(0.5, 0)
marker.Position = UDim2.new(0.5, 0, 0, 104)
marker.Size = UDim2.new(0.5, 0, 0, 28)
marker.BackgroundColor3 = MALL_TEAL
marker.BackgroundTransparency = 0.12
marker.BorderSizePixel = 0
marker.Font = Enum.Font.GothamBold
marker.TextScaled = true
marker.TextColor3 = WARM_CHALK
marker.Visible = false
marker.Parent = gui
addCorner(marker, 4)
addStroke(marker, BRONZE, 1, 0.5)
local mSize = Instance.new("UISizeConstraint")
mSize.MaxSize = Vector2.new(280, 30)
mSize.Parent = marker
local mts = Instance.new("UITextSizeConstraint")
mts.MaxTextSize = 13
mts.Parent = marker

-- Minimal center crosshair dot.
local crosshair = Instance.new("Frame")
crosshair.Name = "Crosshair"
crosshair.AnchorPoint = Vector2.new(0.5, 0.5)
crosshair.Position = UDim2.fromScale(0.5, 0.5)
crosshair.Size = UDim2.fromOffset(4, 4)
crosshair.BackgroundColor3 = WARM_CHALK
crosshair.BackgroundTransparency = 0.35
crosshair.BorderSizePixel = 0
crosshair.Parent = gui
addCorner(crosshair, 2)

-- BottomBag action bar (cycles selected item or self-revives with kit).
local bag = Instance.new("TextButton")
bag.Name = "BottomBag"
bag.AnchorPoint = Vector2.new(0.5, 1)
bag.Position = UDim2.new(0.5, 0, 1, -18)
bag.Size = UDim2.new(0.58, 0, 0, 38)
bag.BackgroundColor3 = DARK_GLASS
bag.BackgroundTransparency = 0.10
bag.BorderSizePixel = 0
bag.Font = Enum.Font.GothamMedium
bag.TextScaled = true
bag.TextColor3 = WARM_CHALK
bag.AutoButtonColor = true
bag.Text = ""
bag.Parent = gui
addCorner(bag, 4)
local bagStroke = addStroke(bag, MALL_TEAL, 1.3, 0.25)
addPad(bag, 4, 4, 16, 16)
local bSize = Instance.new("UISizeConstraint")
bSize.MaxSize = Vector2.new(340, 42)
bSize.Parent = bag
local bts = Instance.new("UITextSizeConstraint")
bts.MaxTextSize = 14
bts.Parent = bag
bag.Activated:Connect(function()
	game.ReplicatedStorage:WaitForChild("Bag"):FireServer()
end)

local function compass()
	local cam = workspace.CurrentCamera
	local pos = workspace:GetAttribute("Meeting")
	local caption = workspace:GetAttribute("MeetLabel")
	local hr = pl.Character and pl.Character:FindFirstChild("HumanoidRootPart")
	if not cam or not hr or pl:GetAttribute("Evacuated") then
		marker.Visible = false
		return
	end
	local nearest = math.huge
	for _, other in Players:GetPlayers() do
		if other ~= pl and other:GetAttribute("Down") then
			local root = other.Character and other.Character:FindFirstChild("HumanoidRootPart")
			if root and (root.Position - hr.Position).Magnitude < nearest then
				pos = root.Position
				nearest = (pos - hr.Position).Magnitude
				caption = "Помощь " .. (if pos.Y >= 14 then "02" else "01")
			end
		end
	end
	if not pos or not caption then
		marker.Visible = false
		return
	end
	local delta = pos - hr.Position
	local aim = cam.CFrame:VectorToObjectSpace(delta)
	local arrow = if delta.Magnitude < 5
		then "Здесь"
		elseif math.abs(aim.X) > math.abs(aim.Z) then (if aim.X > 0 then "→" else "←")
		elseif aim.Z > 0 then "↓"
		else "↑"
	marker.Text = arrow .. "   " .. caption .. "   " .. math.floor(delta.Magnitude * 0.28) .. " м"
	marker.BackgroundColor3 = if nearest < math.huge then THREAT_RED else MALL_TEAL
	marker.Visible = true
end

local function get(k)
	return workspace:GetAttribute(k) or 0
end

while task.wait(0.2) do
	compass()
	local sec = get("Left")
	local night = workspace:GetAttribute("Night") == true
	bar.Text = string.format(
		"%s %d   %d:%02d   ·   Касса %d   ·   Щит %d",
		if night then "Ночь" else "День",
		get("Day"),
		sec // 60,
		sec % 60,
		get("Cash"),
		get("Armor")
	)

	-- Bottom bag / downed state styling from Figma tokens.
	local down = pl:GetAttribute("Down") == true
	local hasMed = pl:GetAttribute("Med") == true
	if down then
		bag.Text = if hasMed
			then "Аптечка  ·  Нажми, чтобы встать"
			else "Нужна помощь"
		bagStroke.Color = if hasMed then PULSE_CYAN else THREAT_RED
		bag.TextColor3 = if hasMed then PULSE_CYAN else WARM_CHALK
	else
		bag.Text = pl:GetAttribute("Item") or "Рюкзак"
		bagStroke.Color = MALL_TEAL
		bag.TextColor3 = WARM_CHALK
	end

	-- AlertPill strictly for active Threat Radar or Pulse stun state.
	local radar = workspace:GetAttribute("Radar")
	local pulseOn = workspace:GetAttribute("PulseOn") == true
	if radar then
		alertPill.Visible = true
		alertDot.BackgroundColor3 = THREAT_RED
		alertStroke.Color = THREAT_RED
		alertText.TextColor3 = THREAT_RED
		alertText.Text = radar
	elseif pulseOn then
		alertPill.Visible = true
		alertDot.BackgroundColor3 = PULSE_CYAN
		alertStroke.Color = PULSE_CYAN
		alertText.TextColor3 = PULSE_CYAN
		alertText.Text = workspace:GetAttribute("Goal") or "Импульс активен"
	else
		alertPill.Visible = false
	end

	local job = pl:GetAttribute("Job")
	local halls = workspace:GetAttribute("Halls")
	local hallsTotal = workspace:GetAttribute("HallsTotal")
	hint.Text = if pl:GetAttribute("Evacuated")
		then "Вы спаслись · команда ещё внутри"
		elseif
			workspace:GetServerTimeNow() - (pl:GetAttribute("Stamp") or 0) < 5
		then pl:GetAttribute("Notice") or ""
		elseif job then "Верстак · " .. job .. " с"
		elseif workspace:GetAttribute("Goal") then workspace:GetAttribute("Goal")
		elseif
			sec < 25 and not night
		then "Закрытие · вернитесь к ставням"
		elseif halls and sec % 16 < 4 then "Крыло · " .. get("Halls") .. (if hallsTotal
			then "/" .. hallsTotal
			else "") .. (if workspace:GetAttribute("NextWing")
			then " · ночь " .. get("NextWing")
			else " · всё открыто")
		elseif
			sec % 16 < 7 and get("SharedWire") + get("SharedSteel") > 0
		then "Стройка · провод "
			.. get("SharedWire")
			.. " / сталь "
			.. get("SharedSteel")
		elseif pl:GetAttribute("Saved") and sec % 10 < 4 then "Сейф · " .. pl:GetAttribute(
			"Saved"
		)
		else "Торговец 02 · " .. get("Market") .. (if pl:GetAttribute("Lift")
			then "   /   Пропуск −1"
			else "")
	hint.TextColor3 = if pulseOn then PULSE_CYAN else AMBER
end
