-- SALVAGE ISLES Fix_v9: stay still underwater (replaces SalvageIsles_Sink)
-- Stop the game, paste ALL of this into the Command Bar, press Enter, then Play.
local SOURCE = [==[
-- SalvageIsles_Sink v9: hover underwater
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")
local player = Players.LocalPlayer

local UP_SPEED = 14
local DOWN_SPEED = 14
local LOOK_DEADZONE = 0.3 -- small camera tilts do not move you up or down

local root, humanoid, head, mover

local function inWater(p)
	local terrain = workspace.Terrain
	local low = Vector3.new(math.floor(p.X / 4) * 4, math.floor(p.Y / 4) * 4, math.floor(p.Z / 4) * 4)
	local mats, occ = terrain:ReadVoxels(Region3.new(low, low + Vector3.new(4, 4, 4)), 4)
	return mats[1][1][1] == Enum.Material.Water and (p.Y - low.Y) / 4 <= occ[1][1][1]
end

local function setup(character)
	root, humanoid, head, mover = nil, nil, nil, nil
	local newRoot = character:WaitForChild("HumanoidRootPart", 15)
	local newHumanoid = character:WaitForChild("Humanoid", 15)
	local newHead = character:WaitForChild("Head", 15)
	if not (newRoot and newHumanoid and newHead) or player.Character ~= character then return end
	newHumanoid:SetStateEnabled(Enum.HumanoidStateType.Swimming, true)

	local attachment = Instance.new("Attachment")
	attachment.Name = "SI_HoverAttachment"
	attachment.Parent = newRoot

	local m = Instance.new("LinearVelocity")
	m.Name = "SI_Hover"
	m.Attachment0 = attachment
	m.RelativeTo = Enum.ActuatorRelativeTo.World
	m.VelocityConstraintMode = Enum.VelocityConstraintMode.Line
	m.LineDirection = Vector3.new(0, 1, 0)
	m.LineVelocity = 0
	m.MaxForce = 0
	m.Enabled = false
	m.Parent = newRoot
	root, humanoid, head, mover = newRoot, newHumanoid, newHead, m
end

-- Up/down speed the player is asking for. 0 means stay at this depth.
local function wantedSpeed()
	local typing = UIS:GetFocusedTextBox() ~= nil
	if humanoid.Jump or (not typing and UIS:IsKeyDown(Enum.KeyCode.Space)) then
		return UP_SPEED
	end
	if not typing and UIS:IsKeyDown(Enum.KeyCode.C) then
		return -DOWN_SPEED
	end
	local camera = workspace.CurrentCamera
	local move = humanoid.MoveDirection
	local flatMove = Vector3.new(move.X, 0, move.Z)
	if camera and flatMove.Magnitude > 0.05 then
		local look = camera.CFrame.LookVector
		local flatLook = Vector3.new(look.X, 0, look.Z)
		if math.abs(look.Y) > LOOK_DEADZONE and flatLook.Magnitude > 0.01 then
			return look.Y * flatMove.Unit:Dot(flatLook.Unit) * humanoid.WalkSpeed
		end
	end
	return 0
end

RunService.Stepped:Connect(function()
	if not (mover and mover.Parent and root.Parent and head.Parent) then return end
	if humanoid.Health <= 0 or humanoid.Sit then
		mover.Enabled = false
		return
	end
	local speed = wantedSpeed()
	local active = inWater(head.Position + Vector3.new(0, 0.5, 0))
	-- At the surface you float normally, unless you choose to dive.
	if not active and speed < 0 then
		active = inWater(root.Position)
	end
	if active then
		mover.MaxForce = root.AssemblyMass * 1000
		mover.LineVelocity = speed
	end
	mover.Enabled = active
end)

player.CharacterAdded:Connect(setup)
if player.Character then setup(player.Character) end
]==]

local starter = game:GetService("StarterPlayer")
local removed = 0
for _, item in ipairs(starter:GetDescendants()) do
	if item.Name == "SalvageIsles_Sink" then
		item:Destroy()
		removed = removed + 1
	end
end
local s = Instance.new("LocalScript")
s.Name = "SalvageIsles_Sink"
s.Source = SOURCE
s.Parent = starter:WaitForChild("StarterPlayerScripts")
game:GetService("ChangeHistoryService"):SetWaypoint("Salvage Isles v9 hover")
print("Salvage Isles v9 installed. Old sink scripts removed: " .. removed)
