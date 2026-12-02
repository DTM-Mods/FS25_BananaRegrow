"""Spec tests: finding the plantations and their plants (docs/specs/plants.md, PLANT-).

Usage: python tests/run_plants_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402


def test_vine_system():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    local all = function() return true end
    eq(#BananaRegrow.collectPlants(all), 2, "PLANT-001 the plants are the nodes of the vine system")
    local saved = g_currentMission.vineSystem
    g_currentMission.vineSystem = nil
    check(BananaRegrow.collectPlants(all) == nil, "PLANT-001 without a vine system the map has no banana plantations")
    g_currentMission.vineSystem = {nodes = "none"}
    check(BananaRegrow.collectPlants(all) == nil, "PLANT-001 a vine system whose nodes isn't a table counts as none")
    BananaRegrow.addCorner(0, 100, 0); BananaRegrow.addCorner(5, 100, 5)
    check(BananaRegrow.preview.noVineSystem == true and BananaRegrow.preview.numPlants == 0,
        "PLANT-001 an area on such a map is marked as having no banana plantations")
    g_currentMission.vineSystem = saved
    """)


def test_banana_plantations_only():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    local G = newOrchard("Grapes.xml", 1, 0, 10, 2, {S.harvested, S.harvested})
    G.getVineFruitTypeIndex = function() return 3 end
    local V = newOrchard("V.xml", 1, 0, 20, 1, {S.harvested})
    V.getVineFruitTypeIndex = nil                     -- only the plant spec's fruitType.index says banana
    local all = function() return true end
    local plants = BananaRegrow.collectPlants(all)
    local by = {}
    for _, p in ipairs(plants) do by[p.placeable] = (by[p.placeable] or 0) + 1 end
    eq(by[A], 2, "PLANT-002 a plantation whose getVineFruitTypeIndex() is the banana index counts")
    eq(by[G], nil, "PLANT-002 a plantation of another fruit doesn't count")
    eq(by[V], 1, "PLANT-002 without getVineFruitTypeIndex the plant spec's fruitType.index decides")
    G.getVineFruitTypeIndex = function() return BANANA.index end
    plants = BananaRegrow.collectPlants(all)
    by = {}
    for _, p in ipairs(plants) do by[p.placeable] = true end
    check(by[G] == nil, "PLANT-002 the answer is kept per plantation")
    LISTENER:deleteMap(); loadAll()
    plants = BananaRegrow.collectPlants(all)
    by = {}
    for _, p in ipairs(plants) do by[p.placeable] = true end
    check(by[G] == true, "PLANT-002 until the next map load")
    NODES[A.nodes[1]] = nil
    eq(#BananaRegrow.collectPlants(function(p) return p == A end), 1, "PLANT-002 plant nodes that no longer exist are skipped")
    g_fruitTypeManager.getFruitTypeByName = function() return nil end
    BananaRegrow.fruit = nil
    local none = BananaRegrow.collectPlants(all)
    check(none ~= nil and #none == 0, "PLANT-002 without the banana fruit type no plant is found")
    """)


def test_plant_spec():
    lua = new_lua()
    lua.execute(r"""
    local vine = {spec_vine = {name = "vine"}, spec_other = {nodes = {}}}
    eq(BananaRegrow.findPlantSpec(vine).name, "vine", "PLANT-003 spec_vine is the plant spec")
    local orchard = {spec_a = {nodes = {}, name = "a"}, ["spec_pdlc_beansAndAlpacasPack.orchard"] = {name = "orchard"}}
    eq(BananaRegrow.findPlantSpec(orchard).name, "orchard", "PLANT-003 else a spec_ whose name contains orchard")
    eq(BananaRegrow.findPlantSpec({spec_bigOrchard = {name = "O"}}).name, "O", "PLANT-003 Orchard with a capital counts too")
    eq(BananaRegrow.findPlantSpec({spec_myVineRows = {name = "V"}}).name, "V", "PLANT-003 Vine with a capital counts too")
    eq(BananaRegrow.findPlantSpec({spec_rows = {nodes = {}, name = "rows"}, spec_x = {}}).name, "rows",
        "PLANT-003 else a spec_ table that has a nodes table")
    check(BananaRegrow.findPlantSpec({spec_x = {}, notSpec = {nodes = {}}}) == nil, "PLANT-003 else there is no plant spec")
    """)


def test_node_data_from_spec_and_fence():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local n1, n2, n3, n4 = newNode(0, 0), newNode(3, 0), newNode(6, 0), newNode(9, 0)
    local fromSpec = {sections = {{0, 0, 0, 1, 1, 0}}}
    local p = {spec_vine = {nodes = {[n1] = fromSpec}}}
    local segment = {vineNodes = {[n1] = {sections = {{9, 9, 9, 9, 9, 9}}}, [n2] = {sections = {{3, 0, 3, 1, 4, 0}}}}}
    p.getFence = function() return {segments = {segment}} end
    check(BananaRegrow.getNodeData(p, n1) == fromSpec, "PLANT-004 the plant spec wins when both have the node")
    eq(BananaRegrow.getNodeData(p, n2).sections[1][1], 3, "PLANT-004 a node of a fence segment's vineNodes is found")
    local q = {spec_newFence = {segments = {{vineNodes = {[n3] = {tag = "newFence"}}}}}, spec_fence = {segments = {{vineNodes = {[n3] = {tag = "fence"}}}}}}
    eq(BananaRegrow.getNodeData(q, n3).tag, "newFence", "PLANT-004 without getFence() the spec_newFence is read")
    local r = {spec_fence = {segments = {{vineNodes = {[n3] = {tag = "fence"}}}}}}
    eq(BananaRegrow.getNodeData(r, n3).tag, "fence", "PLANT-004 else spec_fence")
    local s = {getFence = function() return nil end, spec_fence = {segments = {{vineNodes = {[n3] = {tag = "fallback"}}}}}}
    eq(BananaRegrow.getNodeData(s, n3).tag, "fallback", "PLANT-004 a getFence() without a table falls back to the specs")
    -- kept per plantation, read again when a node is missing
    p.spec_vine.nodes[n1] = {sections = {{5, 5, 5, 6, 6, 5}}}
    check(BananaRegrow.getNodeData(p, n1) == fromSpec, "PLANT-004 the data is kept per plantation")
    segment.vineNodes[n4] = {tag = "new"}
    eq(BananaRegrow.getNodeData(p, n4).tag, "new", "PLANT-004 a node missing from it reads the data again")
    eq(BananaRegrow.getNodeData(p, n1).sections[1][1], 5, "PLANT-004 and the new read has the new data")
    """)


def test_plant_areas():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local n = newNode(10, 20)
    local function plantation(data) return {spec_vine = {nodes = {[n] = data}}} end
    local sec = {1, 2, 3, 4, 5, 6}
    local list, source = BananaRegrow.getNodeSections(plantation({sections = {sec, sec}}), n)
    check(#list == 2 and list[1] == sec and source == "sections", "PLANT-010 the stored sections are the plant's areas")
    list = BananaRegrow.getNodeSections(plantation({sections = {{1, 2}}, areas = {sec}}), n)
    check(list[1] == sec, "PLANT-010 a section needs six numbers; else the areas")
    list = BananaRegrow.getNodeSections(plantation({sectionAreas = {sec}}), n)
    check(list[1] == sec, "PLANT-010 else the sectionAreas")
    list = BananaRegrow.getNodeSections(plantation({area = sec}), n)
    check(#list == 1 and list[1] == sec, "PLANT-010 else the single area")
    local api = plantation({})
    api.getVineAreaByNode = function(self, node) if node == n then return 1, 1, 1, 2, 2, 1 end end
    list, source = BananaRegrow.getNodeSections(api, n)
    check(source == "api" and list[1][4] == 2 and list[1][5] == 2, "PLANT-011 without stored areas getVineAreaByNode gives the area")
    api.getVineAreaByNode = function() return nil end
    list, source = BananaRegrow.getNodeSections(api, n)
    eq(source, "computed", "PLANT-011 a getVineAreaByNode without an area falls back")
    """)


def test_computed_area():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local n = newNode(10, 20)
    local function area(spec)
        local list, source = BananaRegrow.getNodeSections({spec_vine = spec}, n)
        eq(source, "computed", "PLANT-012 computed from the node")
        return list[1]
    end
    -- the stub's node points along world x: the area starts at the node, runs along x, and is centered across it on z
    local a = area({nodes = {}, width = 4, length = 6})
    check(a[1] == 10 and a[2] == 18 and a[3] == 10 and a[4] == 22 and a[5] == 16 and a[6] == 18,
        "PLANT-012 width 4 centered across the node, length 6 along it: " .. table.concat(a, " "))
    a = area({nodes = {}, rowWidth = 2, plantLength = 5})
    check(a[2] == 19 and a[4] == 21 and a[5] == 15, "PLANT-012 rowWidth and plantLength")
    a = area({nodes = {}, plantWidth = 6, spacing = 1})
    check(a[2] == 17 and a[4] == 23 and a[5] == 11, "PLANT-012 plantWidth and spacing")
    a = area({nodes = {}})
    check(a[2] == 19 and a[4] == 21 and a[5] == 13, "PLANT-012 defaults: width 2 m, length 3 m")
    """)


def test_plant_position():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local x, z = BananaRegrow.getSectionsCenter({{0, 0, 0, 2, 4, 0}, {10, 10, 10, 12, 14, 10}})
    check(x == 7 and z == 6, "PLANT-013 the position is the mean of the areas' centers: " .. x .. " " .. z)
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    NODES[A.nodes[1]].y = 105
    local plant = BananaRegrow.collectPlants(function() return true end)[1]
    check(plant.x == 1.5 and plant.z == 0, "PLANT-013 a plant's position comes from its areas")
    eq(plant.y, 105, "PLANT-013 its height is the node's")
    """)


def test_inside_rectangle():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})        -- the plant stands at 1.5, 0
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {1.5001, -1, 5, 1}, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], S.harvested, "PLANT-014 a plant outside the rectangle isn't in the area")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {-5, -1, 1.4999, 1}, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], S.harvested, "PLANT-014 a plant past the far edge isn't in the area")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {1.5, 0, 1.5, 0}, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], S.cutDownFully, "PLANT-014 a plant on the edges is inside")
    """)


def test_plantation_near():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 3, {S.harvested, S.harvested, S.harvested})   -- plants at 1.5, 4.5, 7.5
    local B = newOrchard("B.xml", 1, 0, 20, 2, {S.harvested, S.harvested})               -- plants at 1.5, 4.5 (z 20)
    local best, count = BananaRegrow.findPlantationNear(1.5, 9)
    check(best == A and count == 3, "PLANT-020 the plantation with a plant less than 15 m away, with its number of plant nodes")
    best = BananaRegrow.findPlantationNear(1.5, 11)
    check(best == B, "PLANT-020 the closest plant wins")
    best = BananaRegrow.findPlantationNear(1.5, -15)
    check(best == nil, "PLANT-020 a plant exactly 15 m away is out of reach")
    best = BananaRegrow.findPlantationNear(1.5, -14.9)
    check(best == A, "PLANT-020 14.9 m is in reach")
    g_currentMission.vineSystem = nil
    check(BananaRegrow.findPlantationNear(0, 0) == false, "PLANT-020 without a vine system the answer says so")
    """)


def test_farm_access():
    lua = new_lua()
    lua.execute(r"""
    local p = {getOwnerFarmId = function() return 2 end}
    g_currentMission.accessHandler = {canFarmAccess = function(_, farm) return farm == 1 end}
    eq(BananaRegrow.canFarmAccess(1, p), true, "PLANT-030 the access handler allows")
    eq(BananaRegrow.canFarmAccess(2, p), false, "PLANT-030 the access handler refuses, also for the owner")
    g_currentMission.accessHandler = {canFarmAccess = function() return nil end}
    eq(BananaRegrow.canFarmAccess(2, p), true, "PLANT-030 without a yes or no the owner farm may")
    eq(BananaRegrow.canFarmAccess(1, p), false, "PLANT-030 without a yes or no another farm may not")
    g_currentMission.accessHandler = nil
    eq(BananaRegrow.canFarmAccess(2, p), true, "PLANT-030 without an access handler the owner farm may")
    eq(BananaRegrow.canFarmAccess(2, {}), false, "PLANT-030 otherwise not")
    """)


def test_refresh_plant():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local n = newNode(0, 0)
    local calls = {}
    local function plantation(names)
        local p = {}
        for _, name in ipairs(names) do p[name] = function(self, node, flag) calls[#calls + 1] = {name, self, node, flag} end end
        return p
    end
    local p = plantation({"updateVineNode", "updateOrchardNode", "updateNode"})
    BananaRegrow.refreshNode(p, n)
    check(#calls == 1 and calls[1][1] == "updateVineNode" and calls[1][2] == p and calls[1][3] == n and calls[1][4] == false,
        "PLANT-031 updateVineNode(node, false) first")
    calls = {}
    BananaRegrow.refreshNode(plantation({"updateOrchardNode", "updateNode"}), n)
    check(#calls == 1 and calls[1][1] == "updateOrchardNode", "PLANT-031 else updateOrchardNode")
    calls = {}
    BananaRegrow.refreshNode(plantation({"updateNode"}), n)
    check(#calls == 1 and calls[1][1] == "updateNode" and calls[1][4] == false, "PLANT-031 else updateNode")
    calls = {}
    LOG = {}
    local gone = newNode(1, 1); NODES[gone] = nil
    BananaRegrow.refreshNode(plantation({"updateVineNode"}), gone)
    check(#calls == 0 and logged("W [BananaRegrow] updateVineNode skipped: plant node"),
        "PLANT-031 a node that no longer exists is skipped with a warning")
    g_currentMission.vineSystem.dirtyNodes = {}
    BananaRegrow.refreshNode({}, n)
    eq(g_currentMission.vineSystem.dirtyNodes[n], true, "PLANT-031 without these functions the node is marked dirty in the vine system")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
