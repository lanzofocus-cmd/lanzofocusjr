-- SALVAGE ISLES WorldLife_v10: living world, visual layer only.
-- Stop the game, paste ALL of this into the Command Bar, press Enter, then Play.
-- Adds one script: StarterPlayerScripts > SalvageIsles_Life. Delete it to remove everything except the wind/wave settings.
local SOURCE = [==[
-- SalvageIsles_Life v10: client-only effects. Never changes coins, items or tools.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")
local UIS = game:GetService("UserInputService")
local player = Players.LocalPlayer
local rng = Random.new()

local MOBILE = UIS.TouchEnabled and not UIS.KeyboardEnabled
local SCHOOLS = MOBILE and 2 or 4
local FISH_PER_SCHOOL = MOBILE and 6 or 9
local BIRDS = MOBILE and 4 or 7
local MAX_SWAY = MOBILE and 40 or 110
local SWAY_RANGE = 130

local folder = Instance.new("Folder")
folder.Name = "SI_LifeEffects"
folder.Parent = workspace

local function inWater(p)
	local low = Vector3.new(math.floor(p.X / 4) * 4, math.floor(p.Y / 4) * 4, math.floor(p.Z / 4) * 4)
	local mats, occ = workspace.Terrain:ReadVoxels(Region3.new(low, low + Vector3.new(4, 4, 4)), 4)
	return mats[1][1][1] == Enum.Material.Water and (p.Y - low.Y) / 4 <= occ[1][1][1]
end

local surfaceParams = RaycastParams.new()
surfaceParams.FilterType = Enum.RaycastFilterType.Include
surfaceParams.FilterDescendantsInstances = { workspace.Terrain }
surfaceParams.IgnoreWater = false
local function waterSurface(p, up)
	local hit = workspace:Raycast(p + Vector3.new(0, up, 0), Vector3.new(0, -up - 60, 0), surfaceParams)
	if hit and hit.Material == Enum.Material.Water then return hit.Position.Y end
	return nil
end

local function makePart(name, size, color)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.Color = color
	p.Material = Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	return p
end

local function makeEmitter(parent, props)
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	for key, value in pairs(props) do (e :: any)[key] = value end
	e.Parent = parent
	return e
end

local function fade(peak)
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, peak),
		NumberSequenceKeypoint.new(0.8, peak), NumberSequenceKeypoint.new(1, 1),
	})
end

-- Anchors that hold particles
local around = makePart("Around", Vector3.new(50, 30, 50), Color3.new(1, 1, 1))
around.Transparency = 1
around.Parent = folder
local drift = makeEmitter(around, {
	Rate = MOBILE and 12 or 30, Lifetime = NumberRange.new(5, 8), Speed = NumberRange.new(0.2, 0.8),
	SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new(0.09), Transparency = fade(0.5),
	Color = ColorSequence.new(Color3.fromRGB(205, 240, 240)), LightEmission = 0.3,
})
local pollen = makeEmitter(around, {
	Rate = MOBILE and 3 or 7, Lifetime = NumberRange.new(5, 8), Speed = NumberRange.new(0.3, 1),
	SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new(0.08), Transparency = fade(0.4),
	Color = ColorSequence.new(Color3.fromRGB(255, 236, 170)), LightEmission = 0.5,
})
local point = makePart("Point", Vector3.new(1, 1, 1), Color3.new(1, 1, 1))
point.Transparency = 1
point.Parent = folder
local breath = makeEmitter(point, {
	Lifetime = NumberRange.new(1.5, 2.5), Speed = NumberRange.new(2, 4), SpreadAngle = Vector2.new(20, 20),
	Size = NumberSequence.new(0.15, 0.4), Transparency = fade(0.35), Acceleration = Vector3.new(0, 2, 0),
	Color = ColorSequence.new(Color3.fromRGB(220, 250, 255)),
})
local splash = makeEmitter(point, {
	Lifetime = NumberRange.new(0.5, 0.9), Speed = NumberRange.new(10, 18), SpreadAngle = Vector2.new(45, 45),
	Size = NumberSequence.new(0.5, 0.1), Transparency = fade(0.2), Acceleration = Vector3.new(0, -45, 0),
	Color = ColorSequence.new(Color3.fromRGB(235, 252, 255)),
})
local reward = makeEmitter(point, {
	Lifetime = NumberRange.new(0.6, 1.2), Speed = NumberRange.new(5, 10), SpreadAngle = Vector2.new(180, 180),
	Size = NumberSequence.new(0.35, 0), LightEmission = 0.8, Drag = 3,
})
local wakePart = makePart("Wake", Vector3.new(6, 0.5, 2), Color3.new(1, 1, 1))
wakePart.Transparency = 1
wakePart.Parent = folder
local wake = makeEmitter(wakePart, {
	Rate = MOBILE and 15 or 35, Lifetime = NumberRange.new(1.2, 2.2), Speed = NumberRange.new(1, 3),
	SpreadAngle = Vector2.new(60, 10), Size = NumberSequence.new(1, 3.5), Transparency = fade(0.55),
	Color = ColorSequence.new(Color3.fromRGB(240, 253, 255)),
})

local function sound(id, volume, speed)
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.PlaybackSpeed = speed
	s.Parent = folder
	return s
end
local splashSound = sound("rbxasset://sounds/impact_water.mp3", 0.4, 1)
local collectSound = sound("rbxasset://sounds/electronicpingshort.wav", 0.35, 1.2)

-- Color by depth
local grade = Instance.new("ColorCorrectionEffect")
grade.Name = "SI_LifeGrade"
grade.Parent = Lighting
local GRADES = {
	{ depth = 0, tint = Color3.fromRGB(225, 255, 250), sat = 0.08, contrast = 0.03, bright = 0.02 },
	{ depth = 40, tint = Color3.fromRGB(205, 240, 255), sat = 0.05, contrast = 0.05, bright = 0 },
	{ depth = 100, tint = Color3.fromRGB(175, 215, 250), sat = -0.08, contrast = 0.08, bright = -0.03 },
	{ depth = 200, tint = Color3.fromRGB(145, 185, 235), sat = -0.18, contrast = 0.12, bright = -0.06 },
	{ depth = 350, tint = Color3.fromRGB(125, 155, 215), sat = -0.25, contrast = 0.18, bright = -0.08 },
}
local currentGrade = -1
local function setGrade(index)
	if index == currentGrade then return end
	currentGrade = index
	local g = GRADES[index] or { tint = Color3.new(1, 1, 1), sat = 0, contrast = 0, bright = 0 }
	TweenService:Create(grade, TweenInfo.new(index == 0 and 0.4 or 1.5), {
		TintColor = g.tint, Saturation = g.sat, Contrast = g.contrast, Brightness = g.bright,
	}):Play()
end

-- Fish
local FISH_COLORS = {
	Color3.fromRGB(255, 160, 60), Color3.fromRGB(80, 200, 225),
	Color3.fromRGB(250, 215, 90), Color3.fromRGB(170, 190, 215),
}
local schools = {}
for i = 1, SCHOOLS do
	local school = { fish = {}, center = nil, heading = Vector3.new(1, 0, 0), nextTurn = 0, scare = 0, nextTry = 0 }
	for j = 1, FISH_PER_SCHOOL do
		local size = rng:NextNumber(0.7, 1.3)
		local body = makePart("Fish", Vector3.new(0.35, 0.8, 1.8) * size, FISH_COLORS[(i - 1) % #FISH_COLORS + 1])
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = body
		local tail = makePart("Tail", Vector3.new(0.1, 0.7, 0.6) * size, body.Color:Lerp(Color3.new(1, 1, 1), 0.3))
		body.Transparency, tail.Transparency = 1, 1
		body.Parent, tail.Parent = folder, folder
		table.insert(school.fish, {
			body = body, tail = tail, size = size, phase = rng:NextNumber(0, 6), pos = nil,
			offset = Vector3.new(rng:NextNumber(-6, 6), rng:NextNumber(-3, 3), rng:NextNumber(-6, 6)),
		})
	end
	schools[i] = school
end

local function showSchool(school, visible)
	for _, f in ipairs(school.fish) do
		f.body.Transparency = visible and 0 or 1
		f.tail.Transparency = visible and 0 or 1
	end
end

local function randomHeading()
	local a = rng:NextNumber(0, math.pi * 2)
	return Vector3.new(math.cos(a), 0, math.sin(a))
end

local moveParts, moveFrames = {}, {}
local function queueMove(part, cf)
	table.insert(moveParts, part)
	table.insert(moveFrames, cf)
end

local function updateSchool(school, now, dt, eye, diver, underwater)
	if school.center and (not underwater or (school.center - eye).Magnitude > 150) then
		school.center = nil
		showSchool(school, false)
	end
	if not school.center then
		if not underwater or now < school.nextTry then return end
		school.nextTry = now + 0.5
		local spot = eye + randomHeading() * rng:NextNumber(45, 90) + Vector3.new(0, rng:NextNumber(-15, 10), 0)
		if not (inWater(spot) and inWater(spot + Vector3.new(0, 6, 0)) and inWater(spot - Vector3.new(0, 6, 0))) then return end
		school.center = spot
		school.heading = randomHeading()
		for _, f in ipairs(school.fish) do f.pos = spot + f.offset end
		showSchool(school, true)
	end
	if diver then
		local away = school.center - diver
		if away.Magnitude < 16 then
			school.scare = now + 1.5
			local flat = Vector3.new(away.X, 0, away.Z)
			school.heading = flat.Magnitude > 0.1 and flat.Unit or randomHeading()
		end
	end
	if now > school.nextTurn and now > school.scare then
		school.nextTurn = now + rng:NextNumber(3, 6)
		school.heading = (school.heading + randomHeading() * 0.8 + Vector3.new(0, rng:NextNumber(-0.15, 0.15), 0)).Unit
	end
	local speed = now < school.scare and 24 or 6
	local ahead = school.center + school.heading * 9
	if inWater(ahead) and inWater(ahead + Vector3.new(0, 4, 0)) then
		school.center = school.center + school.heading * speed * dt
	else
		school.heading = randomHeading()
	end
	for _, f in ipairs(school.fish) do
		local target = school.center + f.offset + Vector3.new(0, math.sin(now * 0.8 + f.phase) * 0.8, 0)
		local step = (target - f.pos) * math.min(1, dt * 3)
		f.pos = f.pos + step
		local swing = math.sin(now * (now < school.scare and 22 or 9) + f.phase)
		local cf = CFrame.lookAt(f.pos, f.pos + school.heading) * CFrame.Angles(0, swing * 0.12, 0)
		queueMove(f.body, cf)
		queueMove(f.tail, cf * CFrame.new(0, 0, 1.05 * f.size) * CFrame.Angles(0, swing * 0.5, 0))
	end
end

-- Birds circle the starting area
local birds = {}
for i = 1, BIRDS do
	local body = makePart("Bird", Vector3.new(0.6, 0.5, 2), Color3.fromRGB(245, 245, 245))
	local left = makePart("Wing", Vector3.new(2.4, 0.12, 0.9), Color3.fromRGB(225, 230, 235))
	local right = makePart("Wing", Vector3.new(2.4, 0.12, 0.9), Color3.fromRGB(225, 230, 235))
	body.Parent, left.Parent, right.Parent = folder, folder, folder
	birds[i] = {
		body = body, left = left, right = right, radius = rng:NextNumber(70, 190), height = rng:NextNumber(75, 120),
		speed = rng:NextNumber(0.07, 0.13), phase = rng:NextNumber(0, 6.28),
	}
end
local home = nil
local function updateBirds(now)
	if not home then return end
	for _, b in ipairs(birds) do
		local a = now * b.speed + b.phase
		local p = home + Vector3.new(math.cos(a) * b.radius, b.height + math.sin(now * 0.4 + b.phase) * 5, math.sin(a) * b.radius)
		local cf = CFrame.lookAt(p, p + Vector3.new(-math.sin(a), 0, math.cos(a))) * CFrame.Angles(0, 0, -0.2)
		-- flap for a while, then glide
		local flap = math.sin(now * 0.7 + b.phase) > 0 and math.sin(now * 9 + b.phase) * 0.6 or 0.12
		queueMove(b.body, cf)
		queueMove(b.left, cf * CFrame.new(-0.3, 0.1, 0) * CFrame.Angles(0, 0, -flap) * CFrame.new(-1.2, 0, 0))
		queueMove(b.right, cf * CFrame.new(0.3, 0.1, 0) * CFrame.Angles(0, 0, flap) * CFrame.new(1.2, 0, 0))
	end
end

-- Swaying plants: only small anchored decorations you cannot collide with
local LEAF_WORDS = { "leaf", "leaves", "frond", "grass", "fern", "bush" }
local SEA_WORDS = { "seaweed", "kelp", "seagrass" }
local plants = {}
local function hasWord(name, words)
	for _, word in ipairs(words) do
		if string.find(name, word, 1, true) then return true end
	end
	return false
end
local function considerPlant(item)
	if not item:IsA("BasePart") or item:IsA("Terrain") or item:IsDescendantOf(folder) then return end
	local name = string.lower(item.Name)
	local sea = hasWord(name, SEA_WORDS)
	if not sea and not hasWord(name, LEAF_WORDS) then return end
	if not item.Anchored or item.CanCollide or item.Size.Magnitude > 40 then return end
	if item:FindFirstChildWhichIsA("ProximityPrompt", true) or item:FindFirstChildWhichIsA("ClickDetector", true) then return end
	plants[item] = { base = item.CFrame, sea = sea, phase = item.Position.X * 0.13 + item.Position.Z * 0.17, active = false }
end
for index, item in ipairs(workspace:GetDescendants()) do
	considerPlant(item)
	if index % 2000 == 0 then task.wait() end
end
workspace.DescendantAdded:Connect(function(item)
	if item:IsA("BasePart") then task.defer(considerPlant, item) end
end)
workspace.DescendantRemoving:Connect(function(item) plants[item] = nil end)

local swaying = {}
local function choosePlants(eye)
	local near = {}
	for part, data in pairs(plants) do
		local distance = (data.base.Position - eye).Magnitude
		if distance < SWAY_RANGE then table.insert(near, { part, distance }) end
	end
	table.sort(near, function(a, b) return a[2] < b[2] end)
	local chosen = {}
	for i = 1, math.min(#near, MAX_SWAY) do chosen[near[i][1]] = true end
	for part in pairs(swaying) do
		if not chosen[part] and plants[part] then part.CFrame = plants[part].base end
	end
	swaying = chosen
end
local function updatePlants(now, feet)
	for part in pairs(swaying) do
		local data = plants[part]
		if data then
			local amount = data.sea and 0.13 or 0.045
			local rate = data.sea and 1 or 1.6
			local lean = math.sin(now * rate + data.phase) * amount
			if feet and (data.base.Position - feet).Magnitude < 5 then
				lean = lean + math.sin(now * 12) * 0.1
			end
			-- swing around the lower end so roots stay planted
			local foot = data.base.Position - Vector3.new(0, data.sea and part.Size.Y / 2 or 0, 0)
			local pivot = CFrame.new(foot)
			queueMove(part, pivot * CFrame.Angles(lean, 0, lean * 0.6) * pivot:Inverse() * data.base)
		end
	end
end

-- Collecting: sparkle when any Item_ count goes up
local function burst(position, color, count)
	point.Position = position
	reward.Color = ColorSequence.new(color)
	reward:Emit(count)
end
local counts = {}
for name, value in pairs(player:GetAttributes()) do
	if type(value) == "number" then counts[name] = value end
end
local readyAt = os.clock() + 4
player.AttributeChanged:Connect(function(name)
	if string.sub(name, 1, 5) ~= "Item_" then return end
	local value = player:GetAttribute(name)
	local count = type(value) == "number" and value or 0
	local before = counts[name] or 0
	counts[name] = count
	if count <= before or os.clock() < readyAt then return end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		burst(root.Position + root.CFrame.LookVector * 3, Color3.fromRGB(110, 235, 140), 24)
		collectSound:Play()
	end
end)

local wasInWater, nextBreath, nextSlow, nextPlants, surfaceY = false, 0, 0, 0, nil
local eyeUnder, wakeOn, wakeSurface = false, false, nil

RunService.Heartbeat:Connect(function(dt)
	local camera = workspace.CurrentCamera
	if not camera then return end
	dt = math.min(dt, 0.1)
	local now = os.clock()
	local eye = camera.CFrame.Position
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local head = character and character:FindFirstChild("Head")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local rootPos = root and root:IsA("BasePart") and root.Position or nil
	local seat = humanoid and humanoid.SeatPart

	if now >= nextSlow then
		nextSlow = now + 0.15
		eyeUnder = inWater(eye)
		if eyeUnder then
			surfaceY = waterSurface(eye, 1000)
			local depth = surfaceY and surfaceY - eye.Y or 0
			local index = 1
			for i, g in ipairs(GRADES) do
				if depth >= g.depth then index = i end
			end
			setGrade(index)
		else
			setGrade(0)
		end
		drift.Enabled = eyeUnder
		pollen.Enabled = not eyeUnder

		if not home then
			local spawnPoint = workspace:FindFirstChild("SI_BoatSpawn", true) or workspace:FindFirstChildWhichIsA("SpawnLocation", true)
			if spawnPoint and spawnPoint:IsA("PVInstance") then
				home = spawnPoint:GetPivot().Position
			elseif rootPos then
				home = rootPos
			end
		end

		if rootPos then
			local wet = inWater(rootPos)
			if wet and not wasInWater and not seat then
				local y = waterSurface(rootPos, 20)
				point.Position = Vector3.new(rootPos.X, y or rootPos.Y, rootPos.Z)
				splash:Emit(MOBILE and 14 or 28)
				splashSound:Play()
			end
			wasInWater = wet
		end
		if seat then wakeSurface = waterSurface(seat.Position, 15) end
	end

	if head and head:IsA("BasePart") and now >= nextBreath then
		nextBreath = now + rng:NextNumber(2.5, 4)
		if inWater(head.Position + Vector3.new(0, 0.5, 0)) then
			point.Position = head.Position + head.CFrame.LookVector
			breath:Emit(5)
		end
	end

	wakeOn = false
	if seat and wakeSurface then
		local v = seat.AssemblyLinearVelocity
		local flat = Vector3.new(v.X, 0, v.Z)
		if flat.Magnitude > 6 then
			local p = seat.Position - flat.Unit * 8
			local at = Vector3.new(p.X, wakeSurface + 0.2, p.Z)
			wakePart.CFrame = CFrame.lookAt(at, at + flat)
			wakeOn = true
		end
	end
	wake.Enabled = wakeOn

	table.clear(moveParts)
	table.clear(moveFrames)
	queueMove(around, CFrame.new(eye + camera.CFrame.LookVector * 12))
	for _, school in ipairs(schools) do
		updateSchool(school, now, dt, eye, rootPos, eyeUnder)
	end
	if not eyeUnder then updateBirds(now) end
	if now >= nextPlants then
		nextPlants = now + 1
		choosePlants(eye)
	end
	updatePlants(now, rootPos)
	workspace:BulkMoveTo(moveParts, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
end)
]==]

local starter = game:GetService("StarterPlayer"):WaitForChild("StarterPlayerScripts")
local old = starter:FindFirstChild("SalvageIsles_Life")
if old then old:Destroy() end
local s = Instance.new("LocalScript")
s.Name = "SalvageIsles_Life"
s.Source = SOURCE
s.Parent = starter

local terrain = workspace.Terrain
print(string.format("Old settings: wave size %.2f, wave speed %.1f, wind %s", terrain.WaterWaveSize, terrain.WaterWaveSpeed, tostring(workspace.GlobalWind)))
terrain.WaterWaveSize = 0.18
terrain.WaterWaveSpeed = 11
workspace.GlobalWind = Vector3.new(8, 0, 4)
game:GetService("ChangeHistoryService"):SetWaypoint("Salvage Isles v10 world life")
print("Salvage Isles v10 world life installed. Press Play.")
