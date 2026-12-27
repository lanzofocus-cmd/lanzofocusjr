-- SALVAGE ISLES: audit + script backup. Changes nothing in the world or in your scripts.
-- Stop the game, paste ALL of this into the Command Bar, press Enter.
-- It adds to ServerStorage: SI_AUDIT (the report) and SI_Backup_<time> (copies of the game scripts).
local ServerStorage = game:GetService("ServerStorage")
local out = {}
local function add(text) table.insert(out, text) end
local function round(n) return math.floor(n + 0.5) end
local function vec(v) return round(v.X) .. "," .. round(v.Y) .. "," .. round(v.Z) end

local old = ServerStorage:FindFirstChild("SI_AUDIT")
if old then old:Destroy() end

local function isBackup(item)
	local node = item
	while node and node ~= game do
		if string.sub(node.Name, 1, 9) == "SI_Backup" then return true end
		node = node.Parent
	end
	return false
end

-- 1. Scripts
local places = {
	game:GetService("ServerScriptService"), game:GetService("StarterPlayer"),
	game:GetService("StarterGui"), game:GetService("StarterPack"),
	game:GetService("ReplicatedStorage"), game:GetService("ReplicatedFirst"),
	ServerStorage, workspace,
}
local scripts, nameCount = {}, {}
for _, place in ipairs(places) do
	for _, item in ipairs(place:GetDescendants()) do
		if item:IsA("LuaSourceContainer") and not isBackup(item) then
			table.insert(scripts, item)
			nameCount[item.Name] = (nameCount[item.Name] or 0) + 1
		end
	end
end
add("SALVAGE ISLES AUDIT")
add("Streaming: " .. tostring(workspace.StreamingEnabled))
add("")
add("== SCRIPTS (" .. #scripts .. ") ==")
for _, s in ipairs(scripts) do
	local note = ""
	if s:IsA("BaseScript") and not s.Enabled then note = note .. "  DISABLED" end
	if nameCount[s.Name] > 1 then note = note .. "  SAME NAME x" .. nameCount[s.Name] end
	add(s.ClassName .. "  " .. s:GetFullName() .. "  chars=" .. #s.Source .. note)
end

-- 2. Remotes
add("")
add("== REMOTES ==")
for _, item in ipairs(game:GetService("ReplicatedStorage"):GetDescendants()) do
	if item:IsA("RemoteEvent") or item:IsA("RemoteFunction") or item:IsA("BindableEvent") then
		add(item.ClassName .. "  " .. item:GetFullName())
	end
end

-- 3. World objects
add("")
add("== WORKSPACE TOP LEVEL ==")
for _, item in ipairs(workspace:GetChildren()) do
	local line = item.ClassName .. "  " .. item.Name
	if item:IsA("Model") then
		local cf, size = item:GetBoundingBox()
		line = line .. "  pos=" .. vec(cf.Position) .. " size=" .. vec(size)
	elseif item:IsA("BasePart") and not item:IsA("Terrain") then
		line = line .. "  pos=" .. vec(item.Position) .. " size=" .. vec(item.Size)
	end
	add(line .. "  children=" .. #item:GetChildren())
end

add("")
add("== SI OBJECT CONTENTS ==")
for _, item in ipairs(workspace:GetChildren()) do
	if string.sub(item.Name, 1, 3) == "SI_" then
		add("[" .. item.Name .. "]")
		local shown = 0
		for _, child in ipairs(item:GetChildren()) do
			shown = shown + 1
			if shown > 40 then add("  ...more") break end
			local line = "  " .. child.ClassName .. "  " .. child.Name
			if child:IsA("PVInstance") then line = line .. "  pos=" .. vec(child:GetPivot().Position) end
			for key, value in pairs(child:GetAttributes()) do
				line = line .. "  " .. key .. "=" .. tostring(value)
			end
			add(line)
		end
	end
end

-- 4. Collision, floating and naming problems
local parts, loose, solidLeaves = 0, 0, 0
local groundOnly = RaycastParams.new()
groundOnly.FilterType = Enum.RaycastFilterType.Include
groundOnly.FilterDescendantsInstances = { workspace.Terrain }
groundOnly.IgnoreWater = true
local partNames, floating = {}, {}
for _, item in ipairs(workspace:GetDescendants()) do
	if item:IsA("BasePart") and not item:IsA("Terrain") then
		parts = parts + 1
		if not item.Anchored then loose = loose + 1 end
		partNames[item.Name] = (partNames[item.Name] or 0) + 1
		local n = string.lower(item.Name)
		if item.CanCollide and (string.find(n, "leaf") or string.find(n, "leaves") or string.find(n, "frond")) then
			solidLeaves = solidLeaves + 1
		end
	elseif item:IsA("Model") then
		local n = string.lower(item.Name)
		if string.find(n, "tree") or string.find(n, "palm") or string.find(n, "rock") or string.find(n, "bush") then
			local cf, size = item:GetBoundingBox()
			local hit = workspace:Raycast(cf.Position + Vector3.new(0, size.Y / 2, 0), Vector3.new(0, -1000, 0), groundOnly)
			local gap = hit and (cf.Position.Y - size.Y / 2 - hit.Position.Y)
			if not gap or gap > 1.5 then
				table.insert(floating, item.Name .. " at " .. vec(cf.Position) .. " gap=" .. (gap and round(gap) or "no ground"))
			end
		end
	end
end
add("")
add("== PARTS ==")
add("parts=" .. parts .. " unanchored=" .. loose .. " solid leaf parts=" .. solidLeaves)
add("Possibly floating plants/rocks: " .. #floating)
for i = 1, math.min(#floating, 40) do add("  " .. floating[i]) end
local names = {}
for name, count in pairs(partNames) do table.insert(names, { name, count }) end
table.sort(names, function(a, b) return a[2] > b[2] end)
add("Most common part names:")
for i = 1, math.min(#names, 60) do add("  " .. names[i][1] .. " x" .. names[i][2]) end

-- 5. Terrain map
local withWater = RaycastParams.new()
withWater.FilterType = Enum.RaycastFilterType.Include
withWater.FilterDescendantsInstances = { workspace.Terrain }
withWater.IgnoreWater = false
local RANGE, STEP = 4096, 128
local levels, rows = {}, {}
local landCount, waterCount, lowest, highest = 0, 0, math.huge, -math.huge
local landMin, landMax = Vector3.new(math.huge, 0, math.huge), Vector3.new(-math.huge, 0, -math.huge)
local waterMin, waterMax = landMin, landMax
for z = -RANGE, RANGE, STEP do
	local row = {}
	for x = -RANGE, RANGE, STEP do
		local from = Vector3.new(x, 2000, z)
		local top = workspace:Raycast(from, Vector3.new(0, -4000, 0), withWater)
		local floor = workspace:Raycast(from, Vector3.new(0, -4000, 0), groundOnly)
		local mark = " "
		if floor then
			lowest = math.min(lowest, floor.Position.Y)
			highest = math.max(highest, floor.Position.Y)
		end
		if top and top.Material == Enum.Material.Water then
			waterCount = waterCount + 1
			local y = round(top.Position.Y)
			levels[y] = (levels[y] or 0) + 1
			waterMin = Vector3.new(math.min(waterMin.X, x), 0, math.min(waterMin.Z, z))
			waterMax = Vector3.new(math.max(waterMax.X, x), 0, math.max(waterMax.Z, z))
			local depth = floor and (top.Position.Y - floor.Position.Y) or math.huge
			mark = depth == math.huge and "?" or depth < 40 and "." or depth < 120 and "-" or depth < 300 and "=" or "#"
		elseif top then
			landCount = landCount + 1
			landMin = Vector3.new(math.min(landMin.X, x), 0, math.min(landMin.Z, z))
			landMax = Vector3.new(math.max(landMax.X, x), 0, math.max(landMax.Z, z))
			mark = "L"
		end
		table.insert(row, mark)
	end
	table.insert(rows, table.concat(row))
end
local sea, best = "none", 0
for y, count in pairs(levels) do
	if count > best then sea, best = tostring(y), count end
end
add("")
add("== TERRAIN (sampled every " .. STEP .. " studs, +-" .. RANGE .. ") ==")
add("sea level Y=" .. sea)
if landCount > 0 then add("land x/z from " .. vec(landMin) .. " to " .. vec(landMax) .. " samples=" .. landCount) end
if waterCount > 0 then add("water x/z from " .. vec(waterMin) .. " to " .. vec(waterMax) .. " samples=" .. waterCount) end
if highest > -math.huge then add("ground lowest Y=" .. round(lowest) .. " highest Y=" .. round(highest)) end
add("Map: L land, . under 40 deep, - under 120, = under 300, # deeper, ? no floor")
for _, row in ipairs(rows) do add(row) end

-- 6. Lighting
add("")
add("== LIGHTING ==")
for _, item in ipairs(game:GetService("Lighting"):GetChildren()) do add(item.ClassName .. "  " .. item.Name) end

-- 7. Full source of the game's scripts
for _, s in ipairs(scripts) do
	add("")
	add("######## " .. s:GetFullName() .. " ########")
	add(s.Source)
end

-- Save the report, split so each page stays under Studio's script size limit
local folder = Instance.new("Folder")
folder.Name = "SI_AUDIT"
local page, pageSize, pageNumber = {}, 0, 0
local function flush()
	if #page == 0 then return end
	pageNumber = pageNumber + 1
	local m = Instance.new("ModuleScript")
	m.Name = "Report_" .. pageNumber
	m.Source = table.concat(page, "\n")
	m.Parent = folder
	page, pageSize = {}, 0
end
for _, line in ipairs(string.split(table.concat(out, "\n"), "\n")) do
	if pageSize + #line + 1 > 150000 then flush() end
	table.insert(page, line)
	pageSize = pageSize + #line + 1
end
flush()
folder.Parent = ServerStorage

-- Backup copies. Scripts do not run inside ServerStorage.
local backup = Instance.new("Folder")
backup.Name = "SI_Backup_" .. os.date("%Y%m%d_%H%M%S")
for _, s in ipairs(scripts) do
	local copy = Instance.new(s.ClassName)
	copy.Name = s.Name
	copy.Source = s.Source
	copy:SetAttribute("OriginalPath", s:GetFullName())
	copy.Parent = backup
end
backup.Parent = ServerStorage
game:GetService("ChangeHistoryService"):SetWaypoint("Salvage Isles audit")
print("AUDIT DONE. Open ServerStorage > SI_AUDIT, then copy each Report page (" .. pageNumber .. ") into the chat.")
print("Backed up " .. #scripts .. " scripts to ServerStorage > " .. backup.Name)
