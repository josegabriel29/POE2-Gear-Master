-- POE2 Market Gear Master - Path of Building headless comparison bridge
-- Run from PathOfBuilding-PoE2/src with LuaJIT:
-- luajit.exe <path-to-this-file> build.xml candidate.txt "Weapon 1" result.json

local function readFile(path)
    local file, err = io.open(path, "rb")
    if not file then error("Cannot read " .. tostring(path) .. ": " .. tostring(err)) end
    local value = file:read("*a")
    file:close()
    return value
end

local function writeFile(path, value)
    local file, err = io.open(path, "wb")
    if not file then error("Cannot write " .. tostring(path) .. ": " .. tostring(err)) end
    file:write(value)
    file:close()
end

local function number(value)
    return tonumber(value) or 0
end

local function snapshot()
    local out = build.calcsTab.mainOutput or {}
    return {
        CombinedDPS = number(out.CombinedDPS),
        FullDPS = number(out.FullDPS),
        Life = number(out.Life),
        LifeUnreserved = number(out.LifeUnreserved),
        EnergyShield = number(out.EnergyShield),
        Armour = number(out.Armour),
        Evasion = number(out.Evasion),
        FireResist = number(out.FireResist),
        ColdResist = number(out.ColdResist),
        LightningResist = number(out.LightningResist),
        ChaosResist = number(out.ChaosResist)
    }
end

local xmlPath, candidatePath, slotName, outputPath = arg[1], arg[2], arg[3], arg[4]
if not xmlPath or not candidatePath or not slotName or not outputPath then
    error("Usage: runner.lua build.xml candidate.txt slot result.json")
end

-- HeadlessWrapper and the Path of Building source tree are maintained by the PoB project.
dofile("HeadlessWrapper.lua")
local xmlText = readFile(xmlPath)
loadBuildFromXML(xmlText, "POE2 Market Gear Master comparison")
build = __mainObject__.main.modes["BUILD"]
if not build or not build.calcsTab or not build.calcsTab.mainOutput then
    error("Path of Building did not produce calculation output for this build.")
end

local before = snapshot()
local candidateRaw = readFile(candidatePath)
local item = new("Item"):Item(candidateRaw)
if not item.base then
    error("Path of Building could not parse the candidate item text. Use the full in-game Ctrl+C item text.")
end

local itemsTab = build.itemsTab
local itemSet = itemsTab.activeItemSet
if not itemSet or not itemSet[slotName] then
    error("The selected equipment slot is not available in this build: " .. slotName)
end
if not itemsTab:IsItemValidForSlot(item, slotName, itemSet) then
    error("This candidate item cannot be equipped in the selected slot: " .. slotName)
end

itemsTab:AddItem(item, true)
itemSet[slotName].selItemId = item.id
itemsTab:PopulateSlots()
build.calcsTab:BuildOutput()
local after = snapshot()
local delta = after.CombinedDPS - before.CombinedDPS
local percent = before.CombinedDPS ~= 0 and (delta / before.CombinedDPS * 100) or 0
local dkjson = require("dkjson")
local result = {
    slot = slotName,
    candidate = item.name or item.baseName or "Candidate item",
    before = before,
    after = after,
    dps_delta = delta,
    dps_percent = percent
}
writeFile(outputPath, dkjson.encode(result, { indent = true }))
