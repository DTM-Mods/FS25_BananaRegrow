"""Spec tests: harvesting into the washing station and collecting loose bunches (docs/specs/harvest.md, HARV-).

Usage: python tests/run_harvest_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

# a farm-1 orchard T with plants at x 1.5, 4.5, 7.5, ... (z 0), a station next to it, the player's machete
SCENE = r"""
loadAll()
H = BananaRegrowHarvest
function scene(states, liters)
    T = newDlcOrchard("T.xml", 1, 0, 0, #states, states, true)
    setupHarvest(g_localPlayer, {T}, liters or 25)
    STATION = newStation("Station", 1, 0, 10)
    g_currentMission.placeableSystem = {placeables = {STATION}}
end
function all() return true end
"""


def test_ripe_states():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local ranges = H.getRipeRanges()
    check(#ranges == 1 and ranges[1][1] == S.harvestReady and ranges[1][2] == S.harvestReadySick2,
        "HARV-001 the ripe states are harvestReady, harvestReady2, harvestReadySick and harvestReadySick2")
    BANANA.nameToGrowthState.HARVESTREADY2 = nil; BANANA.growthStateToName[S.harvestReady2] = "x"
    ranges = H.getRipeRanges()
    check(#ranges == 2 and ranges[1][2] == S.harvestReady and ranges[2][1] == S.harvestReadySick, "HARV-001 resolved by name")
    for _, n in ipairs({"HARVESTREADY", "HARVESTREADYSICK", "HARVESTREADYSICK2"}) do BANANA.nameToGrowthState[n] = nil end
    for _, i in ipairs({8, 10, 11}) do BANANA.growthStateToName[i] = "x" .. i end
    check(H.getRipeRanges() == nil, "HARV-001 when none of them is known nothing counts as ripe")
    """)
    lua = new_lua("BANANA.terrainDataPlaneId = nil", harvest=True)
    lua.execute(SCENE + r"""
    check(H.getRipeRanges() == nil, "HARV-001 without resolved banana states nothing counts as ripe")
    """)


def test_ripe_plant():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local plant = {sections = {{0, 0, 0, 1, 1, 0}, {5, 0, 5, 1, 6, 0}}}
    local ranges = H.getRipeRanges()
    PIXELS[sectionKey(plant.sections[1])] = {[S.harvestReady] = 10, [S.noFruits] = 10}
    PIXELS[sectionKey(plant.sections[2])] = {[S.harvestReadySick] = 10, [S.harvested] = 10}
    eq(H.isRipe(plant, ranges), true, "HARV-002 half of all banana pixels ripe: ripe")
    PIXELS[sectionKey(plant.sections[2])] = {[S.harvestReadySick] = 9, [S.harvested] = 11}
    eq(H.isRipe(plant, ranges), false, "HARV-002 less than half ripe: not ripe")
    PIXELS[sectionKey(plant.sections[1])] = {}
    PIXELS[sectionKey(plant.sections[2])] = {}
    eq(H.isRipe(plant, ranges), false, "HARV-002 a plant without ripe pixels isn't ripe")
    """)


def test_start_reasons():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.noFruits})
    local B = newDlcOrchard("B.xml", 2, 0, 20, 1, {S.harvestReady}, true)
    local ok, why, n = H.begin(function(p) return p == B end, "x")
    check(ok == false and why == "noRipe" and n == 0, "HARV-010 ripe plants only on another farm's land: noRipe")
    setupHarvest(g_localPlayer, {T, B}, 25)
    ok, why, n = H.begin(function(p) return p == T end, "x")
    check(ok == true and why == 2, "HARV-010 with ripe plants, a machete and a station the harvest starts")
    ok, why = H.begin(all, "x")
    check(ok == false and why == "busy", "HARV-010 not while another is running")
    H.queue = nil
    g_currentMission.handToolSystem = {handTools = {}}
    g_currentMission.placeableSystem = {placeables = {}}
    ok, why, n = H.begin(function(p) return p == T end, "x")
    check(ok == false and why == "noMachete" and n == 2, "HARV-010 no machete (checked before the station), with the ripe plants")
    setupHarvest(g_localPlayer, {T}, 25)
    ok, why, n = H.begin(function(p) return p == T end, "x")
    check(ok == false and why == "noStation" and n == 2, "HARV-010 no washing station at all, with the ripe plants")
    local saved = g_currentMission.vineSystem
    g_currentMission.vineSystem = nil
    ok, why = H.begin(all, "x")
    check(ok == false and why == "noVineSystem", "HARV-010 no vine system")
    g_currentMission.vineSystem = saved
    """)
    lua = new_lua("BANANA.terrainDataPlaneId = nil", harvest=True)
    lua.execute(SCENE + r"""
    local ok, why = H.begin(all, "x")
    check(ok == false and why == "noStates", "HARV-010 no ripe states")
    """)


def test_machete():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    local knife, held = H.findKnife(g_localPlayer)
    check(knife == KNIFE and held == true, "HARV-011 the machete the player holds")
    HOLD(HANDS)
    knife, held = H.findKnife(g_localPlayer)
    check(knife == KNIFE and held == false, "HARV-011 a machete in the backpack counts too")
    local other = {}
    KNIFE.getCarryingPlayer = function() return other end
    check(H.findKnife(g_localPlayer) == nil, "HARV-011 another player's machete doesn't count")
    KNIFE.getCarryingPlayer = nil
    KNIFE.carryingPlayer = g_localPlayer
    check(H.findKnife(g_localPlayer) == KNIFE, "HARV-011 the carrying player also from the carryingPlayer field")
    KNIFE.typeName = "pdlc_beansAndAlpacasPack.shovel"
    check(H.findKnife(g_localPlayer) == nil, "HARV-011 the type name must contain bananaKnife")
    KNIFE.typeName = "pdlc_beansAndAlpacasPack.bananaKnife"
    local harvest = KNIFE.executeHarvest
    KNIFE.executeHarvest = nil
    check(H.findKnife(g_localPlayer) == nil, "HARV-011 the machete must be able to harvest")
    KNIFE.executeHarvest = harvest
    """)


def test_start_log():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.noFruits, S.harvestReady2})
    local ok = H.begin(all, "within 20 m")
    check(ok == true and printed("[BananaRegrow:harvest] start: 3 plants within 20 m, 2 of them ripe"), "HARV-013 a started harvest logs what it found")
    check(not printed("not started"), "HARV-013 a started harvest has no 'not started' line")
    H.queue = nil
    g_currentMission.handToolSystem = {handTools = {}}
    PRINTED = {}
    local why
    ok, why = H.begin(all, "near")
    check(ok == false and why == "noMachete" and printed("[BananaRegrow:harvest] not started (noMachete): 3 plants near, 2 of them ripe"),
        "HARV-013 when the harvest doesn't start, the line says why (no machete)")
    check(not printed("start:"), "HARV-013 and no 'start:' line then")
    PRINTED = {}
    ok, why = H.begin(function() return false end, "nowhere")
    check(ok == false and why == "noRipe" and printed("[BananaRegrow:harvest] not started (noRipe): 0 plants nowhere, 0 of them ripe"),
        "HARV-013 and when nothing is ripe")
    setupHarvest(g_localPlayer, {T}, 25)
    g_currentMission.placeableSystem = {placeables = {}}
    PRINTED = {}
    ok, why = H.begin(all, "here")
    check(ok == false and why == "noStation" and printed("[BananaRegrow:harvest] not started (noStation): 3 plants here, 2 of them ripe")
        and not printed("start:"), "HARV-013 and without a washing station")
    H.queue = {plants = {}}
    PRINTED = {}
    ok, why = H.begin(all, "busy")
    check(ok == false and why == "busy" and #PRINTED == 0, "HARV-013 not while another harvest runs")
    """)


def test_machete_into_hand():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    HOLD(HANDS)
    H.begin(all, "x")
    harvestFrames(1)
    check(EQUIP_ARGS[1] == KNIFE and EQUIP_ARGS[2] == false, "HARV-020 the machete is put into the player's hand")
    check(#CALLS == 1 and CALLS[1].held == true, "HARV-020 before the plant is harvested")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady})
    g_localPlayer.setCurrentHandTool = function() end     -- the tool never shows as held
    HOLD(HANDS)
    H.begin(all, "x")
    harvestFrames(1)
    eq(#CALLS, 0, "HARV-020 not shown as held: waits one frame")
    harvestFrames(1)
    eq(#CALLS, 0, "HARV-020 and a second one")
    harvestFrames(1)
    check(#CALLS >= 1, "HARV-020 then harvests anyway")
    local n = 0
    for _, l in ipairs(PRINTED) do if string.find(l, "machete not shown as held (server side), harvesting anyway", 1, true) then n = n + 1 end end
    eq(n, 1, "HARV-020 and logs it once")
    """)


def test_execute_harvest_call():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    NODES[T.nodes[1]].y = 100
    H.begin(all, "x")
    harvestFrames(1)
    check(CALLS[1].x == 1.5 and CALLS[1].z == 0, "HARV-021 at the plant's position")
    near(CALLS[1].y, 101.9, "HARV-021 1.9 m above the plant node")
    eq(CALLS[1].noEventSend, false, "HARV-021 with events sent")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady})
    H.begin(all, "x")
    KNIFE.isDeleted = true
    harvestFrames(1)
    check(H.queue == nil and #CALLS == 0, "HARV-021 a machete that is gone stops the harvest")
    check(printed("[BananaRegrow:harvest] the machete is gone: 0 plants harvested"), "HARV-021 with 'the machete is gone'")
    """)


def test_bunch_lookup():
    # in the hands
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    H.begin(all, "x")
    harvestFrames(1)
    check(printed("bunch true (found in the hands, 30 l)"), "HARV-022 the bunch in the player's hands")
    """)
    # registered with the mission during the call (a dedicated server: nothing in the hands)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    local MissionClass = {addNodeObject = function(self, node, object) self.registered = object end}
    setmetatable(g_currentMission, {__index = MissionClass})
    local harvest = KNIFE.executeHarvest
    function KNIFE:executeHarvest(x, y, z, noEventSend)
        harvest(self, x, y, z, noEventSend)
        HANDS.spec_hands.heldItemNode = nil
        g_currentMission:addNodeObject(newNode(x, z), {name = "lamp"})
        local bunch = {className = "pdlc_beansAndAlpacasPack.BananaBunch", fillLevel = 30, fillType = 222}
        function bunch:delete() self.deleted = true end
        g_currentMission:addNodeObject(newNode(x, z), bunch)
        g_currentMission:addNodeObject(newNode(x, z), {className = "BananaBunch", fillLevel = 99})
    end
    H.begin(all, "x")
    harvestFrames(1)
    check(printed("bunch true (found in the new objects, 30 l)"), "HARV-022 else the first banana bunch registered with the mission")
    eq(storageOf(STATION).fillLevels[222], 30, "HARV-022 that bunch is delivered")
    eq(rawget(g_currentMission, "addNodeObject"), nil, "HARV-022 the mission's registration function is put back after the call")
    """)
    # new in the rail system's list
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    local old = {fillLevel = 5}
    g_currentMission.bananaRailSystem = {activeBunches = {old}}
    local harvest = KNIFE.executeHarvest
    function KNIFE:executeHarvest(x, y, z, noEventSend)
        harvest(self, x, y, z, noEventSend)
        HANDS.spec_hands.heldItemNode = nil
        local b = {fillLevel = 30, fillType = 222}
        function b:delete() self.deleted = true end
        table.insert(g_currentMission.bananaRailSystem.activeBunches, b)
    end
    H.begin(all, "x")
    harvestFrames(1)
    check(printed("bunch true (found in the rail list, 30 l)"), "HARV-022 else a bunch that is new in the rail system's list")
    eq(storageOf(STATION).fillLevels[222], 30, "HARV-022 the new one, not the old one")
    """)


def test_bunch_held_before_the_call():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    -- the hands already hold a bunch; the machete then harvests without making a new one
    local oldNode = newNode(0, 0)
    local old = {fillLevel = 12, fillType = 222, delete = function(b) b.deleted = true end}
    BUNCHES[oldNode] = old
    HANDS.spec_hands.heldItemNode = oldNode
    function KNIFE:executeHarvest(x) CALLS[#CALLS + 1] = {x = x} end
    H.begin(all, "x")
    harvestFrames(1)
    eq(#CALLS, 1, "HARV-022 the plant is harvested")
    check(printed("plant at 1.5 0.0 gave no bunch"), "HARV-022 a bunch already held before the harvest call doesn't count as the plant's")
    check(not old.deleted and HANDS.dropped == nil, "HARV-022 the old bunch stays in the hands")
    eq(storageOf(STATION).fillLevels[222], 0, "HARV-022 and nothing goes into the station")
    """)


def test_room_for_the_bunch_fill_type():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local st = newStation("Station", 1, 0, 10)
    -- room only for fill type 333, none for the station's banana fill type 222
    storageOf(st).getFreeCapacity = function(self, ft) if ft == 333 then return 100 end return 0 end
    g_currentMission.placeableSystem = {placeables = {st}}
    local bunch = {fillLevel = 10, fillType = 333, delete = function(b) b.deleted = true end}
    local liters, station = H.deliverBunch(bunch, 0, 0, 1)
    check(liters == 10 and station ~= nil and bunch.deleted, "HARV-027 the room is the free capacity for the bunch's fill type")
    eq(storageOf(st).sets[1][2], 333, "HARV-025 the fill level of the bunch's fill type grows")
    local plain = {fillLevel = 10, delete = function(b) b.deleted = true end}
    liters = H.deliverBunch(plain, 0, 0, 1)
    check(liters == nil and not plain.deleted, "HARV-027 a bunch without a fill type: the room for the station's banana fill type (none here)")
    storageOf(st).getFreeCapacity = function(self, ft) if ft == 222 then return 100 end return 0 end
    local other = {fillLevel = 10, fillType = 333, delete = function(b) b.deleted = true end}
    liters = H.deliverBunch(other, 0, 0, 1)
    check(liters == nil and not other.deleted, "HARV-027 room for the station's banana fill type doesn't count for another fill type")
    """)


def test_registration_restored():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local own = function() end
    g_currentMission.addNodeObject = own
    local ok = pcall(H.callCapturingBunch, function() error("boom") end)
    check(not ok and g_currentMission.addNodeObject ~= own, "HARV-022 an error inside the call leaves the capture in place")
    H.callCapturingBunch(function() end)
    eq(g_currentMission.addNodeObject, own, "HARV-022 put back after the next call")
    pcall(H.callCapturingBunch, function() error("boom") end)
    H.finish("x")
    eq(g_currentMission.addNodeObject, own, "HARV-022 put back at the end of a harvest")
    pcall(H.callCapturingBunch, function() error("boom") end)
    H:deleteMap()
    eq(g_currentMission.addNodeObject, own, "HARV-022 put back when the map is left")
    """)


def test_is_bunch():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    eq(H.isBunch({className = "pdlc_beansAndAlpacasPack.BananaBunch"}), true, "HARV-023 a class name with BananaBunch")
    eq(H.isBunch({typeName = "BananaBunchX"}), true, "HARV-023 a type name with BananaBunch")
    local obj = {}
    ClassUtil = {getClassNameByObject = function(o) if o == obj then return "BananaBunch" end end}
    eq(H.isBunch(obj), true, "HARV-023 the class name the game knows")
    ClassUtil = nil
    eq(H.isBunch({fillLevel = 3, fillType = 1, hook = 0}), true, "HARV-023 its own number fillLevel, a fillType and a hook")
    eq(H.isBunch({fillLevel = 3, fillType = 1}), false, "HARV-023 without a hook it isn't one")
    eq(H.isBunch({fillLevel = "3", fillType = 1, hook = 0}), false, "HARV-023 the fillLevel must be a number")
    eq(H.isBunch(setmetatable({}, {__index = {fillLevel = 3, fillType = 1, hook = 0}})), false, "HARV-023 its own fields, not inherited")
    eq(H.isBunch("BananaBunch"), false, "HARV-023 only objects")
    """)


def test_plants_without_bunch():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady})
    local harvest = KNIFE.executeHarvest
    local give = {[1] = false, [2] = false, [3] = false, [4] = false, [5] = true}
    local i = 0
    function KNIFE:executeHarvest(x, y, z, noEventSend)
        i = i + 1
        if give[i] == false then CALLS[#CALLS + 1] = {x = x}; return end
        harvest(self, x, y, z, noEventSend)
    end
    H.begin(all, "x")
    harvestFrames(1)
    check(printed("plant at 1.5 0.0 gave no bunch (harvestReady:20), skipped"), "HARV-024 a plant without a bunch is logged with its pixels by state")
    eq(i, 7, "HARV-024 four misses and a bunch: the count starts again, all plants are tried")
    eq(H.queue, nil, "HARV-024 the harvest ran to the end")
    check(printed("done: 3 plants harvested"), "HARV-024 the skipped plants aren't counted")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady})
    function KNIFE:executeHarvest(x) CALLS[#CALLS + 1] = {x = x} end
    H.begin(all, "x")
    harvestFrames(1)
    eq(#CALLS, 5, "HARV-024 five plants in a row without a bunch")
    check(printed("[BananaRegrow:harvest] the machete stopped harvesting: 0 plants"), "HARV-024 stop the harvest")
    """)


def test_delivery():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady}, 26.5)
    local far = newStation("Far", 1, 0, 400)
    local other = newStation("Other farm", 2, 0, 1)
    g_currentMission.placeableSystem = {placeables = {far, STATION, other}}
    storageOf(STATION).fillLevels[222] = 100
    H.begin(all, "x")
    harvestFrames(1)
    eq(HANDS.dropped, 2, "HARV-025 the bunch in the hands is let go first")
    eq(HANDS.dropArg, false, "HARV-025 with dropHeldItem(false)")
    eq(DELETED, 2, "HARV-025 the bunch is deleted")
    eq(storageOf(STATION).fillLevels[222], 153, "HARV-025 the farm's nearest station's fill level grows by the liters")
    eq(storageOf(STATION).sets[1][2], 222, "HARV-025 for the bunch's fill type")
    eq(#storageOf(far).sets + #storageOf(other).sets, 0, "HARV-025 not a farther station, not another farm's")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    local full = newStation("Full", 1, 0, 2, 10)
    g_currentMission.placeableSystem = {placeables = {full, STATION}}
    local bunch = {fillLevel = 20, delete = function() end}
    local liters, station = H.deliverBunch(bunch, 0, 0, 1)
    check(liters == 20 and station.placeable == STATION, "HARV-025 the nearest station that has room for the liters")
    eq(storageOf(STATION).sets[1][2], 222, "HARV-025 a bunch without a fill type: the station's banana fill type")
    """)


def test_delivery_fails():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady}, 30)
    g_currentMission.placeableSystem = {placeables = {newStation("Small", 1, 0, 10, 20), newStation("Other farm", 2, 0, 1)}}
    H.begin(all, "x")
    harvestFrames(1)
    eq(H.queue, nil, "HARV-026 no station of the farm with room stops the harvest")
    check(printed("no washing station of your farm has room (the last bunch lies on the ground): 0 plants harvested"),
        "HARV-026 with 'no washing station of your farm has room (the last bunch lies on the ground)'")
    eq(DELETED, 0, "HARV-026 the bunch stays")
    local undeletable = {fillLevel = 5}
    local liters, _, reason = H.deliverBunch(undeletable, 0, 0, 1)
    check(liters == nil and reason == "could not remove the bunch object (it lies on the ground)",
        "HARV-026 a bunch that can't be deleted: 'could not remove the bunch object (it lies on the ground)'")
    eq(storageOf(g_currentMission.placeableSystem.placeables[1]).sets[1], nil, "HARV-026 and nothing is added")
    undeletable.delete = function() end
    undeletable.isDeleted = true
    liters = H.deliverBunch(undeletable, 0, 0, 1)
    eq(liters, nil, "HARV-026 a deleted bunch can't be delivered again")
    """)


def test_washing_stations():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local good = newStation("Good", 1, 0, 0)
    local noFn = newStation("NoFunction", 1, 0, 0); noFn.getIsBananaWashingStation = nil
    local noSpec = newStation("NoSpec", 1, 0, 0); noSpec["spec_pdlc_beansAndAlpacasPack.bananaWashingStation"] = nil
    noSpec.spec_other = {storage = newStorage(100)}
    local noSet = newStation("NoSet", 1, 0, 0); storageOf(noSet).setFillLevel = nil
    g_currentMission.placeableSystem = {placeables = {good, noFn, noSpec, noSet}}
    local list = H.getWashingStations()
    check(#list == 1 and list[1].placeable == good and list[1].fillTypeIndex == 222,
        "HARV-027 a station has getIsBananaWashingStation(), a bananaWashingStation spec and a storage that sets fill levels")
    local byField = newStation("ByField", 3, 0, 0); byField.getOwnerFarmId = nil
    local noRoot = newStation("NoRoot", 1, 0, 0); noRoot.rootNode = nil
    g_currentMission.placeableSystem = {placeables = {byField, noRoot}}
    check(H.findStation(0, 0, 3, 1).placeable == byField, "HARV-027 a station belongs to a farm by its ownerFarmId field")
    check(H.findStation(0, 0, 1, 1) == nil, "HARV-027 a station needs a root node")
    byField.getOwnerFarmId = function() return 4 end
    check(H.findStation(0, 0, 3, 1) == nil and H.findStation(0, 0, 4, 1) ~= nil, "HARV-027 getOwnerFarmId() comes first")
    storageOf(byField).fillLevels[222] = 9990
    check(H.findStation(0, 0, 4, 10) ~= nil and H.findStation(0, 0, 4, 10.5) == nil, "HARV-027 its room is the free capacity")
    storageOf(byField).getFreeCapacity = nil
    check(H.findStation(0, 0, 4, 1) == nil, "HARV-027 a storage that can't tell has no room")
    """)


def test_per_frame():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local states = {}
    for i = 1, 25 do states[i] = S.harvestReady end
    scene(states, 1)
    H.begin(all, "x")
    harvestFrames(1)
    eq(#CALLS, 20, "HARV-028 up to 20 plants per frame")
    harvestFrames(1)
    eq(#CALLS, 25, "HARV-028 the rest the next frame")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.harvestReady}, 1)
    H.begin(all, "x")
    setPlant(T.sectionsByPlant[2], S.harvested)
    harvestFrames(1)
    eq(#CALLS, 2, "HARV-028 a plant that is no longer ripe when its turn comes is skipped")
    check(CALLS[1].x == 1.5 and CALLS[2].x == 7.5 or CALLS[1].x == 7.5 and CALLS[2].x == 1.5, "HARV-028 the others are harvested")
    """)


def test_finish():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady}, 25.25)
    local B = newStation("Second", 1, 100, 0)
    g_currentMission.placeableSystem = {placeables = {STATION, B}}
    local T2 = newDlcOrchard("T2.xml", 1, 99, 0, 1, {S.harvestReady}, true)
    setupHarvest(g_localPlayer, {T, T2}, 25.25)
    HOLD(HANDS)
    NOTES = {}
    H.begin(all, "x")
    harvestFrames(1)
    eq(H.queue, nil, "HARV-030 at the end the harvest is cleared")
    check(EQUIP_ARGS[1] == KNIFE and KNIFE.isHeld, "HARV-030 the machete goes back into the hand")
    local line = printed("[BananaRegrow:harvest] done: 3 plants harvested, 75.8 l bananas (")
    check(line ~= nil, "HARV-030 the log gets the plants and liters, 'done' when every plant was worked through")
    check(string.find(line, "50 l to Station", 1, true) and string.find(line, "25 l to Second", 1, true), "HARV-030 with the liters per station")
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_result_harvested, 3, 76), "HARV-031 one started from the console tells the player")
    eq(BananaRegrow.lastMessage.isWarning, false, "HARV-031 a finished one isn't a warning")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady}, 30)
    g_currentMission.placeableSystem = {placeables = {newStation("Small", 1, 0, 10, 40)}}
    NOTES = {}
    H.begin(all, "x")
    harvestFrames(1)
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_result_harvested, 1, 30) .. " - " .. TEXTS.bananaRegrow_result_harvestStopped
        .. ": no washing station of your farm has room (the last bunch lies on the ground)", "HARV-031 stopped early: ' - harvest stopped: <reason>'")
    eq(BananaRegrow.lastMessage.isWarning, true, "HARV-031 as a warning")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    local got
    NOTES = {}
    H.begin(all, "for the cut", function(summary) got = summary end)
    harvestFrames(1)
    check(got ~= nil and got.harvested == 1 and got.liters == 30 and got.reason == "done",
        "HARV-031 a harvest started for a cut hands its summary to the cut")
    eq(#NOTES, 0, "HARV-031 and tells the player nothing itself")
    """)


def test_failed_step():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady}, 30)
    function KNIFE:executeHarvest() error("engine error") end
    H.begin(all, "x")
    local ok = pcall(H.update, H, 16)
    check(not ok and H.queue ~= nil, "HARV-032 a harvest step fails with an error")
    PRINTED = {}
    H:update(16)
    eq(H.queue, nil, "HARV-032 the next frame ends the harvest instead of repeating the step")
    check(printed("[BananaRegrow:harvest] error, see log.txt: 0 plants harvested"), "HARV-032 with the reason 'error, see log.txt'")
    """)


def test_log_lines_relayed():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady}, 30)
    local conn = {}
    PRINTED = {}
    H.begin(all, "x", function() end, g_localPlayer, 1, conn)
    harvestFrames(1)
    check(#PRINTED > 0, "HARV-034 the harvest logs")
    for _, l in ipairs(PRINTED) do check(string.sub(l, 1, 23) == "[BananaRegrow:harvest] ", "HARV-034 lines start with [BananaRegrow:harvest]: " .. l) end
    local relayed = {}
    for _, e in ipairs(BananaRegrowProbe.relayQueue) do
        if e.connection == conn then relayed[#relayed + 1] = e.text end
    end
    eq(#relayed, #PRINTED, "HARV-034 every line of the harvest also goes to the requesting player")
    check(string.find(relayed[1], "[BananaRegrow:harvest] start: 1 plants x", 1, true), "HARV-034 the start line is relayed")
    check(string.find(relayed[2], "[BananaRegrow:harvest] first plant:", 1, true), "HARV-034 the per-plant line is relayed")
    check(string.find(relayed[#relayed], "[BananaRegrow:harvest] done: 1 plants harvested, 30.0 l bananas", 1, true),
        "HARV-034 the summary line is relayed")
    BananaRegrowProbe.relayQueue = {}
    PRINTED = {}
    H.begin(all, "x", function() end, g_localPlayer, 1, conn)
    eq(#BananaRegrowProbe.relayQueue, 1, "HARV-034 a harvest that doesn't start: its line is relayed")
    check(BananaRegrowProbe.relayQueue[1].connection == conn and string.find(BananaRegrowProbe.relayQueue[1].text,
        "[BananaRegrow:harvest] not started (noRipe)", 1, true), "HARV-034 the 'not started' line to the requesting player")
    BananaRegrowProbe.relayQueue = {}
    setPlant(T.sectionsByPlant[1], S.harvestReady)
    H.begin(all, "x")
    harvestFrames(1)
    eq(#BananaRegrowProbe.relayQueue, 0, "HARV-034 without a requesting connection nothing is relayed")
    """)


def test_collect_loose():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    STATION = newStation("Station", 1, 0, 10)
    g_currentMission.placeableSystem = {placeables = {STATION}}
    g_currentMission.nodeToObject = {}
    local function bunch(x, z, liters, extra)
        local node = newNode(x, z)
        local b = {className = "BananaBunch", fillLevel = liters, fillType = 222}
        for k, v in pairs(extra or {}) do b[k] = v end
        function b:delete() self.deleted = true end
        g_currentMission.nodeToObject[node] = b
        return b
    end
    local a = bunch(1, 1, 10)
    local own = bunch(2, 2, 5, {ownerFarmId = 1})
    local nobody = bunch(3, 3, 4, {ownerFarmId = 0})
    local rail = bunch(4, 4, 7, {currentSegmentIndex = 2})
    local foreign = bunch(5, 5, 8, {ownerFarmId = 2})
    local far = bunch(50, 50, 9)
    g_currentMission.nodeToObject[newNode(0, 0)] = {name = "lamp"}
    PRINTED = {}
    local count, liters, skipped = H.collectLoose(0, 0, 20, 1)
    check(a.deleted and own.deleted and nobody.deleted, "HARV-040 loose bunches within the radius go into the station (own farm or no owner)")
    check(not rail.deleted and not foreign.deleted, "HARV-040 bunches on a rail and of another farm stay")
    check(not far.deleted, "HARV-040 bunches outside the radius stay")
    check(count == 3 and liters == 19 and skipped == 2, "HARV-040 3 collected, 19 l, 2 left")
    eq(storageOf(STATION).fillLevels[222], 19, "HARV-040 the liters are in the station")
    check(printed("[BananaRegrow:harvest] collect: 3 loose bunches within 20 m put into the washing station (19.0 l), 2 left (on a rail or another farm's)"),
        "HARV-041 collecting logs what it did")
    -- the first bunch that can't be delivered stops the collecting
    g_currentMission.nodeToObject = {}
    bunch(1, 1, 9000); bunch(1, 2, 9000)
    count = H.collectLoose(0, 0, 20, 1)
    eq(count, 1, "HARV-040 the first bunch that can't be delivered stops the collecting")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
