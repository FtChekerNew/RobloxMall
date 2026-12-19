--!nonstrict
local pl = game:GetService("Players").LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "Meridian"
gui.ResetOnSpawn = false
gui.Parent = pl:WaitForChild("PlayerGui")
local function line(y, w, button)
	local t = Instance.new(if button then "TextButton" else "TextLabel")
	t.AnchorPoint = Vector2.new(0.5, 0)
	t.Position = UDim2.new(0.5, 0, 0, y)
	t.Size = UDim2.new(w, 0, 0, 32)
	t.BackgroundColor3 = Color3.fromRGB(13, 40, 44)
	t.BackgroundTransparency = 0.14
	t.Font = Enum.Font.GothamMedium
	t.TextScaled = true
	t.TextColor3 = Color3.fromRGB(255, 244, 218)
	local size = Instance.new("UITextSizeConstraint")
	size.MaxTextSize = 16
	size.Parent = t
	local limit = Instance.new("UISizeConstraint")
	limit.MaxSize = Vector2.new(420, 36)
	limit.Parent = t
	t.Text = ""
	t.Parent = gui
	return t
end
local bar = line(4, 0.95, false)
local hint = line(37, 0.94, false)
hint.TextColor3 = Color3.fromRGB(255, 190, 101)
local bag = line(0, 0.52, true)
bag.Position = UDim2.new(0.5, 0, 1, -52)
bag.Activated:Connect(function()
	game.ReplicatedStorage:WaitForChild("Bag"):FireServer()
end)
local function get(k)
	return workspace:GetAttribute(k) or 0
end
while task.wait(0.2) do
	local sec = get("Left")
	bar.Text = string.format(
		"%s %d   %d:%02d    •    Касса %d    •    Щит %d",
		if workspace:GetAttribute("Night") then "Ночь" else "День",
		get("Day"),
		sec // 60,
		sec % 60,
		get("Cash"),
		get("Armor")
	)
	local job = pl:GetAttribute("Job")
	bag.Text = if pl:GetAttribute("Down")
		then (if pl:GetAttribute("Med")
			then "Подняться · аптечка"
			else "Нужна помощь")
		else pl:GetAttribute("Item") or "Рюкзак"
	hint.Text = if pl:GetAttribute("Evacuated")
		then "Вы спаслись · команда ещё внутри"
		elseif
			workspace:GetServerTimeNow() - (pl:GetAttribute("Stamp") or 0) < 5
		then pl:GetAttribute("Notice") or ""
		elseif job then "Верстак · " .. job .. " с"
		elseif workspace:GetAttribute("Goal") then workspace:GetAttribute("Goal")
		elseif
			sec < 25 and not workspace:GetAttribute("Night")
		then "Закрытие · вернитесь к ставням"
		elseif pl:GetAttribute("Saved") and sec % 10 < 4 then "Сейф · " .. pl:GetAttribute(
			"Saved"
		)
		else "Торговец 02 · " .. get("Market") .. (if pl:GetAttribute("Lift")
			then "   /   Пропуск −1"
			else "")
end
