"""Spec tests: cutting back and the network events (docs/specs/cut.md CUT-, multiplayer.md MP-).

Usage: python tests/run_cut_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

# a client: requests go to SENT instead of the server; RESULTS gets what a connection receives
CLIENT = r"""
SENT, RESULTS = {}, {}
SERVER_CONN = {sendEvent = function(self, event) SENT[#SENT + 1] = event end}
function asClient() g_server = nil; g_client = {getServerConnection = function() return SERVER_CONN end} end
function asServer() g_server = {}; g_client = nil end
function newConnection(farmId)
    local c = {farmId = farmId, got = {}}
    function c:sendEvent(event) self.got[#self.got + 1] = event end
    return c
end
"""


def test_request_with_area():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    asClient()
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    BananaRegrow.requestCut(500, 500)
    eq(#SENT, 1, "CUT-002 with an area marked the request is sent")
    local r = SENT[1].request
    eq(r.mode, BananaRegrowCutEvent.MODE_RECT, "CUT-002 the request is for the rectangle")
    check(r.rect[1] == -1.5 and r.rect[2] == -1.5 and r.rect[3] == 5.5 and r.rect[4] == 1.5, "CUT-002 the marked rectangle")
    check(r.rect ~= BananaRegrow.rect, "CUT-002 a copy of it")
    -- an area on a map without banana plantations
    BananaRegrow.preview.noVineSystem = true
    SENT, NOTES = {}, {}
    BananaRegrow.requestCut()
    check(#SENT == 0 and NOTES[1] == TEXTS.bananaRegrow_noDlc, "CUT-002 counts saying no banana plantations: bananaRegrow_noDlc, nothing sent")
    BananaRegrow.preview.noVineSystem = nil
    BananaRegrow.preview.numPlants = 0
    NOTES = {}
    BananaRegrow.requestCut()
    check(#SENT == 0 and NOTES[1] == TEXTS.bananaRegrow_noPlants, "CUT-002 counts saying no plant: bananaRegrow_noPlants, nothing sent")
    """)


def test_request_whole_plantation():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 4, {S.harvested, S.harvested, S.harvested, S.harvested})
    local B = newOrchard("B.xml", 1, 0, 100, 2, {S.harvested, S.harvested})
    asClient()
    movePlayer(0, 100)
    NOTES = {}
    BananaRegrow.requestCut(3, 2)
    eq(SENT[1].request.mode, BananaRegrowCutEvent.MODE_ORCHARD, "CUT-003 without an area the request is for a plantation")
    check(SENT[1].request.placeable == A, "CUT-003 the plantation next to the given position")
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_wholeOrchard, 4), "CUT-003 the player is told bananaRegrow_wholeOrchard with its plants")
    BananaRegrow.requestCut()
    check(SENT[2].request.placeable == B, "CUT-003 else the player's position")
    NOTES = {}
    movePlayer(500, 500)
    BananaRegrow.requestCut()
    check(#SENT == 2 and NOTES[1] == TEXTS.bananaRegrow_noOrchard, "CUT-003 no plantation in reach: bananaRegrow_noOrchard")
    local saved = g_currentMission.vineSystem
    g_currentMission.vineSystem = nil
    NOTES = {}
    BananaRegrow.requestCut()
    check(#SENT == 2 and NOTES[1] == TEXTS.bananaRegrow_noDlc, "CUT-003 a map without banana plantations: bananaRegrow_noDlc")
    g_currentMission.vineSystem = saved
    local player = g_localPlayer
    g_localPlayer = nil
    NOTES = {}
    BananaRegrow.requestCut()
    check(#SENT == 2 and #NOTES == 0, "CUT-003 without a position nothing happens")
    g_localPlayer = player
    """)


def test_request_contents():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    asClient()
    g_localPlayer.farmId = 3
    BananaRegrow.requestCut(0, 0)
    eq(SENT[1].request.farmId, 3, "CUT-004 the local player's farm")
    eq(SENT[1].request.cutAll, false, "CUT-004 cut-all off")
    eq(SENT[1].request.harvest, true, "CUT-004 the wish to harvest first")
    g_localPlayer.farmId = nil
    g_currentMission.getFarmId = function() return 5 end
    CONSOLE.brCutAll()
    BananaRegrow.requestCut(0, 0)
    eq(SENT[2].request.farmId, 5, "CUT-004 else the mission's farm")
    eq(SENT[2].request.cutAll, true, "CUT-004 whether cut-all mode is on")
    g_currentMission.getFarmId = nil
    BananaRegrow.requestCut(0, 0)
    eq(SENT[3].request.farmId, 1, "CUT-004 else farm 1")
    """)
    # without the harvest script there is no harvest to ask for
    lua = new_lua(CLIENT, scripts=["scripts/events/BananaRegrowCutEvent.lua", "scripts/events/BananaRegrowResultEvent.lua",
                                   "scripts/BananaRegrow.lua"])
    lua.execute(r"""
    loadAll()
    newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    asClient()
    BananaRegrow.requestCut(0, 0)
    eq(SENT[1].request.harvest, false, "CUT-004 no harvest wish without the harvest script")
    """)


def test_server_or_client():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    asServer()
    BananaRegrow.requestCut(0, 0)
    check(#SENT == 0 and plantStates(A, 1)[1] == S.cutDownFully, "CUT-005 on the server the request is worked on at once")
    setPlant(A.spec_vine.nodes[A.nodes[1]].sections, S.harvested)
    asClient()
    BananaRegrow.requestCut(0, 0)
    check(#SENT == 1 and getmetatable(SENT[1]).__index == BananaRegrowCutEvent, "CUT-005 on a client it goes to the server as a BananaRegrowCutEvent")
    eq(plantStates(A, 1)[1], S.harvested, "CUT-005 the client changes nothing itself")
    """)


def test_server_farm_from_connection():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    local B = newOrchard("B.xml", 2, 0, 50, 1, {S.harvested})
    local conn = newConnection(2)
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, conn)
    eq(plantStates(A, 1)[1], S.harvested, "CUT-010 the farm comes from the connection's player (farm 2), not the request (farm 1)")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = B, farmId = 1}, conn)
    eq(plantStates(B, 1)[1], S.cutDownFully, "CUT-010 the connection's player's farm may cut its own plants")
    g_localPlayer.farmId = 2
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], S.cutDownFully, "CUT-010 for the local player the request's farm is used")
    """)


def test_server_farm_fallback():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    local B = newOrchard("B.xml", 2, 0, 50, 1, {S.harvested})
    g_currentMission.playerSystem = {getPlayerByConnection = function() return nil end}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, newConnection(2))
    eq(plantStates(A, 1)[1], S.cutDownFully, "CUT-010 no player for the connection: the farm the request names is used")
    g_currentMission.playerSystem = {getPlayerByConnection = function() return {} end}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = B, farmId = 2}, newConnection(1))
    eq(plantStates(B, 1)[1], S.cutDownFully, "CUT-010 a player without a farm: the farm the request names is used")
    """)


def test_loaded_log_line():
    for pre, want in (("g_dedicatedServer = {}", "dedicated server"), ("g_server = {}", "server"), ("g_server = nil", "client")):
        lua = new_lua(pre)
        lua.execute(r"""
        LOG = {}
        loadAll()
        check(logged("I [BananaRegrow] loaded (%s)"), "MP-030 loading a map logs the role: %s")
        """ % (want, want))


def test_server_uses_connection_players_machete():
    lua = new_lua(CLIENT, harvest=True)
    lua.execute(r"""
    loadAll()
    local A = newDlcOrchard("A.xml", 1, 0, 0, 1, {S.harvestReady}, true)
    local remote = {farmId = 1}
    g_currentMission.playerSystem = {getPlayerByConnection = function() return remote end}
    setupHarvest(remote, {A}, 30)
    local localKnife = newKnife(g_localPlayer)
    localKnife.executeHarvest = KNIFE.executeHarvest
    table.insert(g_currentMission.handToolSystem.handTools, 1, localKnife)
    g_currentMission.placeableSystem = {placeables = {newStation("S", 1, 0, 10)}}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1, harvest = true}, newConnection(1))
    eq(BananaRegrowHarvest.queue.knife, KNIFE, "CUT-010 the requesting player's machete is used for the harvest")
    BananaRegrowHarvest.finish("test")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1, harvest = true}, nil)
    eq(BananaRegrowHarvest.queue.knife, localKnife, "CUT-010 for the local player the local player's machete")
    """)


def test_empty_result():
    for name, pre, request in [
        ("unresolved states", "BANANA.terrainDataPlaneId = nil", "{mode = 2, placeable = A, farmId = 1}"),
        ("no modifier", "DensityMapFilter.new = function() return nil end", "{mode = 2, placeable = A, farmId = 1}"),
        ("no rectangle", "", "{mode = 1, farmId = 1}"),
        ("no plantation", "", "{mode = 2, farmId = 1}"),
        ("no mode", "", "{farmId = 1, rect = {-5, -5, 50, 5}}"),
    ]:
        lua = new_lua(CLIENT + pre)
        lua.execute(r"""
        loadAll()
        A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
        local conn = newConnection(1)
        BananaRegrow.serverCut(%s, conn)
        local r = conn.got[1] and conn.got[1].result
        check(r ~= nil and r.numChecked == 0 and r.numCut == 0, "CUT-011 %s: the answer is an empty result")
        eq(plantStates(A, 1)[1], S.harvested, "CUT-011 %s: nothing cut")
        """ % (request, name, name))


def test_harvest_then_cut():
    lua = new_lua(CLIENT, harvest=True)
    lua.execute(r"""
    loadAll()
    local A = newDlcOrchard("A.xml", 1, 0, 0, 3, {S.harvestReady, S.harvestReady, S.withered}, true)
    setupHarvest(g_localPlayer, {A}, 26)
    g_currentMission.placeableSystem = {placeables = {newStation("S", 1, 0, 10)}}
    local conn = newConnection(1)
    g_currentMission.playerSystem = {getPlayerByConnection = function() return g_localPlayer end}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1, harvest = true}, conn)
    eq(#conn.got, 0, "CUT-012 the cut waits for the harvest")
    eq(dlcPlantStates(A, 3)[1], S.withered, "CUT-012 nothing is cut while the harvest runs")
    harvestFrames(2)
    local r = conn.got[1].result
    eq(r.harvested, 2, "CUT-012 the result carries the plants harvested")
    eq(r.liters, 52, "CUT-012 and the liters")
    eq(r.harvestReason, BananaRegrow.HARVEST_DONE, "CUT-012 a finished harvest is 1")
    eq(BananaRegrow.HARVEST_DONE, 1, "CUT-012 finished = 1")
    eq(r.numCut, 3, "CUT-012 the cut follows when the harvest has finished (the harvested plants are cut too)")
    -- stopped early: no room in the station
    setPlant(A.sectionsByPlant[1], S.harvestReady)
    g_currentMission.placeableSystem = {placeables = {newStation("small", 1, 0, 10, 5)}}
    conn = newConnection(1)
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1, harvest = true}, conn)
    harvestFrames(2)
    r = conn.got[1].result
    eq(r.harvestReason, 2, "CUT-012 a harvest that stopped early is 2")
    """)


def test_harvest_cannot_start():
    cases = [
        ("no machete", "g_currentMission.handToolSystem = {handTools = {}}", 3, 1),
        ("no washing station", "g_currentMission.placeableSystem = {placeables = {}}", 4, 1),
        ("another harvest running", "BananaRegrowHarvest.queue = {plants = {}, index = 0, stations = {}}", 5, 0),
        ("nothing ripe", "setPlant(A.sectionsByPlant[1], S.noFruits)", 0, 0),
    ]
    for name, pre, reason, ripe in cases:
        lua = new_lua(CLIENT, harvest=True)
        lua.execute(r"""
        loadAll()
        A = newDlcOrchard("A.xml", 1, 0, 0, 2, {S.harvestReady, S.withered}, true)
        setupHarvest(g_localPlayer, {A}, 26)
        g_currentMission.placeableSystem = {placeables = {newStation("S", 1, 0, 10)}}
        g_currentMission.playerSystem = {getPlayerByConnection = function() return g_localPlayer end}
        %s
        local conn = newConnection(1)
        BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1, harvest = true}, conn)
        local r = conn.got[1] and conn.got[1].result
        check(r ~= nil, "CUT-012 %s: the cut follows at once")
        eq(r.harvestReason, %d, "CUT-012 %s: the result carries why")
        eq(r.numRipe, %d, "CUT-012 %s: and how many plants were ripe")
        eq(dlcPlantStates(A, 2)[1], S.cutDownFully, "CUT-012 %s: the plants are cut")
        """ % (pre, name, reason, name, ripe, name, name))


def test_server_cut_counts():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    -- A (farm 1): harvested, half cut and ripe; B (farm 2): harvested
    local A = newOrchard("A.xml", 1, 0, 0, 4, {S.harvested, {S.noFruits, S.cutDownHalf, S.noFruits}, S.harvestReady, S.regrowSmall})
    local B = newOrchard("B.xml", 2, 0, 3, 2, {S.harvested, S.harvested})
    local conn = newConnection(1)
    LOG = {}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {-5, -1, 20, 4}, farmId = 1, cutAll = false}, conn)
    local r = conn.got[1].result
    eq(r.numChecked, 6, "CUT-013 every plant of the request counts as checked")
    eq(r.numDenied, 2, "CUT-013 plants the farm may not work count as denied")
    eq(plantStates(B, 1)[1], S.harvested, "CUT-013 and stay as they are")
    eq(r.numCut, 2, "CUT-013 a plant with any changed pixel counts as cut")
    local st2 = plantStates(A, 2)
    check(st2[1] == S.noFruits and st2[2] == S.cutDownFully and st2[3] == S.noFruits, "CUT-013 only the pixels in the cut states are set to the target")
    eq(plantStates(A, 3)[1], S.harvestReady, "CUT-013 a ripe plant isn't cut")
    eq(r.mode, BananaRegrowCutEvent.MODE_RECT, "CUT-017 the result names the mode")
    eq(UPDATED[A.nodes[1]], 1, "CUT-014 each plant that was cut is refreshed once")
    eq(UPDATED[A.nodes[2]], 1, "CUT-014 also one with only one section cut")
    check(UPDATED[A.nodes[3]] == nil and UPDATED[A.nodes[4]] == nil and UPDATED[B.nodes[1]] == nil, "CUT-014 plants that didn't change aren't")
    check(logged("I [BananaRegrow] cut back 2 of 6 banana plants for farm 1 (2 on other farms' land, mode 1, cutAll false)"),
        "CUT-016 the server logs what it cut")
    conn = newConnection(1)
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {-5, -1, 20, 1}, farmId = 1, cutAll = true}, conn)
    eq(conn.got[1].result.numCut, 2, "CUT-013 in cut-all mode the cut-all states are cut (the ripe plant, the growing sections)")
    eq(plantStates(A, 2)[1], S.cutDownFully, "CUT-013 the growing section is now cut down")
    eq(plantStates(A, 3)[1], S.cutDownFully, "CUT-013 the ripe plant is now cut down")
    eq(plantStates(A, 4)[1], S.regrowSmall, "CUT-013 the regrowing plant stays")
    """)


def test_diagnose_once():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.regrowSmall, S.regrowSmall})
    local B = newOrchard("B.xml", 2, 0, 50, 1, {S.regrowSmall})
    LOG = {}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = B, farmId = 1}, nil)
    check(not logged("none had banana pixels"), "CUT-018 plants the farm may not work don't count")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    check(logged("W [BananaRegrow] found 2 plants but none had banana pixels in the cut states"),
        "CUT-018 plants found but none cut: the log gets a warning")
    check(logged("I [BananaRegrow] plantation type=vineOrchard cfg=A.xml owner=1"), "CUT-018 and the details of the plantation")
    LOG = {}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    check(not logged("none had banana pixels") and not logged("plantation type="), "CUT-018 once per loaded map")
    loadAll()
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    check(logged("W [BananaRegrow] found 2 plants but none had banana pixels"), "CUT-018 a map load starts over")
    """)
    # the first plant found is on another farm's land: the plantation the farm may work is described
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local B = newOrchard("B.xml", 2, 0, 0, 1, {S.regrowSmall})
    local A = newOrchard("A.xml", 1, 3, 0, 1, {S.regrowSmall})
    LOG = {}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {-5, -1, 20, 4}, farmId = 1, cutAll = false}, nil)
    check(logged("W [BananaRegrow] found 2 plants but none had banana pixels"), "CUT-018 a denied and an allowed plant, none cut: warning")
    check(logged("plantation type=vineOrchard cfg=A.xml owner=1") and not logged("cfg=B.xml"),
        "CUT-018 the details of the first plant the farm may work, not of a denied plant")
    """)


def test_result_to_requester_only():
    lua = new_lua(CLIENT)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    local conn, other = newConnection(1), newConnection(1)
    NOTES = {}
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, conn)
    check(#conn.got == 1 and getmetatable(conn.got[1]).__index == BananaRegrowResultEvent,
        "CUT-017 the result goes back to the requesting connection as a BananaRegrowResultEvent")
    check(#other.got == 0 and #NOTES == 0, "CUT-017 only to it (the server's own screen shows nothing)")
    setPlant(A.spec_vine.nodes[A.nodes[1]].sections, S.harvested)
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_result_cut, 1), "CUT-017 for the local player the result is shown directly")
    """)


def test_result_messages():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local function show(r) NOTES = {}; BananaRegrow.messages = {}; BananaRegrow.onResult(r); return NOTES, BananaRegrow.messages end
    local n, m = show({numCut = 4, numChecked = 9, numDenied = 0, harvested = 3, liters = 79.6, harvestReason = 1})
    eq(n[1], string.format(TEXTS.bananaRegrow_result_harvested, 3, 80) .. "; " .. string.format(TEXTS.bananaRegrow_result_cutShort, 4),
        "CUT-020 harvested plants and whole liters, then '; ' and the plants cut")
    eq(m[1].isWarning, false, "CUT-020 a finished harvest isn't a warning")
    eq(#n, 1, "CUT-020 one message")
    n, m = show({numCut = 0, numChecked = 9, numDenied = 0, harvested = 2, liters = 50.4, harvestReason = 2})
    eq(n[1], string.format(TEXTS.bananaRegrow_result_harvested, 2, 50) .. " - " .. TEXTS.bananaRegrow_result_harvestStopped,
        "CUT-020 a harvest that stopped early adds ' - ' and bananaRegrow_result_harvestStopped")
    eq(m[1].isWarning, true, "CUT-020 shown as a warning")
    eq(#n, 1, "CUT-022 a harvest that stopped after the first plant adds nothing more")
    n, m = show({numCut = 5, numChecked = 9, numDenied = 0, harvested = 0, liters = 0, harvestReason = 0})
    eq(n[1], string.format(TEXTS.bananaRegrow_result_cut, 5), "CUT-021 without a harvest: bananaRegrow_result_cut")
    eq(m[1].isWarning, false, "CUT-021 not a warning")
    n, m = show({numCut = 0, numChecked = 9, numDenied = 0})
    eq(n[1], string.format(TEXTS.bananaRegrow_result_none, 9), "CUT-021 nothing cut: bananaRegrow_result_none with the plants checked")
    eq(m[1].isWarning, true, "CUT-021 as a warning")
    for reason, key in pairs({[3] = "bananaRegrow_harvest_needMachete", [4] = "bananaRegrow_harvest_noStation", [5] = "bananaRegrow_harvest_busy"}) do
        n, m = show({numCut = 1, numChecked = 9, numDenied = 0, harvestReason = reason, numRipe = 6})
        eq(n[2], string.format(TEXTS[key], 6), "CUT-022 a harvest that couldn't start (" .. reason .. ") adds " .. key)
        eq(m[2].isWarning, true, "CUT-022 as a warning")
    end
    n, m = show({numCut = 1, numChecked = 9, numDenied = 0, harvested = 0, harvestReason = 2})
    eq(n[2], TEXTS.bananaRegrow_result_harvestStopped, "CUT-022 a harvest that stopped before the first plant adds bananaRegrow_result_harvestStopped")
    eq(m[2].isWarning, true, "CUT-022 as a warning")
    n, m = show({numCut = 1, numChecked = 9, numDenied = 3})
    eq(n[2], string.format(TEXTS.bananaRegrow_result_denied, 3), "CUT-023 plants on other farms' land add bananaRegrow_result_denied")
    eq(m[2].isWarning, true, "CUT-023 as a warning")
    n = show({numCut = 1, numChecked = 9, numDenied = 0})
    eq(#n, 1, "CUT-023 none on other farms' land adds nothing")
    """)


# ---------------------------------------------------------------------------------------------------------- MP
def test_cut_event_stream():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 1, {S.harvested})
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowCutEvent.new({farmId = 3, cutAll = true, harvest = false, mode = BananaRegrowCutEvent.MODE_RECT, rect = {1.5, 2.5, 3.5, 4.5}}):writeStream(1)
    local kinds = {}
    for i, w in ipairs(WRITES) do kinds[i] = w[1] end
    eq(table.concat(kinds, " "), "uint bool bool bool float float float float", "MP-001 farm, cut-all, harvest, rectangle?, then four floats")
    check(WRITES[1][2] == 3 and WRITES[1][3] == 4, "MP-001 the farm with the game's farm id bit count (4)")
    check(WRITES[2][2] == true and WRITES[3][2] == false and WRITES[4][2] == true, "MP-001 cut-all, harvest, rectangle")
    check(WRITES[5][2] == 1.5 and WRITES[6][2] == 2.5 and WRITES[7][2] == 3.5 and WRITES[8][2] == 4.5, "MP-001 min x, min z, max x, max z")
    local got
    local real = BananaRegrow.serverCut
    BananaRegrow.serverCut = function(request, conn) got = request end
    local copy = BananaRegrowCutEvent.emptyNew(); copy:readStream(1, {})
    check(got.farmId == 3 and got.cutAll == true and got.harvest == false and got.mode == BananaRegrowCutEvent.MODE_RECT
        and got.rect[1] == 1.5 and got.rect[4] == 4.5, "MP-001 reading gives back the same request, mode rectangle")
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowCutEvent.new({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A}):writeStream(1)
    kinds = {}
    for i, w in ipairs(WRITES) do kinds[i] = w[1] end
    eq(table.concat(kinds, " "), "uint bool bool bool object", "MP-001 a plantation is written as a network object")
    eq(WRITES[1][2], 0, "MP-001 0 when the request has no farm")
    check(WRITES[2][2] == false and WRITES[3][2] == false and WRITES[4][2] == false and WRITES[5][2] == A, "MP-001 the plantation itself")
    copy = BananaRegrowCutEvent.emptyNew(); copy:readStream(1, {})
    check(got.mode == BananaRegrowCutEvent.MODE_ORCHARD and got.placeable == A, "MP-001 reading gives back the plantation")
    BananaRegrow.serverCut = real
    """)
    lua = new_lua("FarmManager = {FARM_ID_SEND_NUM_BITS = 8}")
    lua.execute(r"""
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowCutEvent.new({farmId = 3, mode = 1, rect = {0, 0, 1, 1}}):writeStream(1)
    eq(WRITES[1][3], 8, "MP-001 the game's farm id bit count")
    """)
    lua = new_lua("FarmManager = nil")
    lua.execute(r"""
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowCutEvent.new({farmId = 3, mode = 1, rect = {0, 0, 1, 1}}):writeStream(1)
    eq(WRITES[1][3], 4, "MP-001 4 bits when the game doesn't give one")
    """)


def test_cut_event_only_on_server():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local calls = {}
    BananaRegrow.serverCut = function(request, conn) calls[#calls + 1] = conn end
    local conn = {}
    g_server = nil
    BananaRegrowCutEvent.new({mode = 1, rect = {0, 0, 1, 1}}):run(conn)
    eq(#calls, 0, "MP-002 the request does nothing on a client")
    g_server = {}
    BananaRegrowCutEvent.new({mode = 1, rect = {0, 0, 1, 1}}):run(conn)
    check(#calls == 1 and calls[1] == conn, "MP-002 the server works on it for the connection it came from")
    """)


def test_result_event_stream():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowResultEvent.new({numCut = 70000, numChecked = 2.7, numDenied = -3, mode = 5, harvested = 4, liters = 12.5,
        harvestReason = 9, numRipe = 6}):writeStream(1)
    local want = {{"uint", 65535, 16}, {"uint", 2, 16}, {"uint", 0, 16}, {"uint", 3, 2}, {"uint", 4, 16}, {"float", 12.5},
                  {"uint", 7, 3}, {"uint", 6, 16}}
    eq(#WRITES, #want, "MP-010 eight values")
    for i, w in ipairs(want) do
        check(WRITES[i][1] == w[1] and WRITES[i][2] == w[2] and WRITES[i][3] == w[3],
            "MP-010 value " .. i .. ": " .. tostring(WRITES[i][1]) .. " " .. tostring(WRITES[i][2]) .. " " .. tostring(WRITES[i][3]))
    end
    STREAMS[1] = {}; WRITES = {}
    BananaRegrowResultEvent.new({mode = -1, harvestReason = -2}):writeStream(1)
    check(WRITES[1][2] == 0 and WRITES[4][2] == 0 and WRITES[6][2] == 0 and WRITES[7][2] == 0, "MP-010 missing values are 0, kept within range")
    STREAMS[1] = {}
    BananaRegrowResultEvent.new({numCut = 2, numChecked = 5, numDenied = 1, mode = 1, harvested = 1, liters = 26, harvestReason = 1, numRipe = 1}):writeStream(1)
    NOTES = {}
    BananaRegrowResultEvent.emptyNew():readStream(1, {})
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_result_harvested, 1, 26) .. "; " .. string.format(TEXTS.bananaRegrow_result_cutShort, 2),
        "MP-011 on arrival the client shows the result's messages")
    eq(NOTES[2], string.format(TEXTS.bananaRegrow_result_denied, 1), "MP-011 all of them")
    """)


def test_messages_own_screen_only():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    BananaRegrow.notify("hello", true)
    eq(BananaRegrow.messages[1].text, "hello", "MP-020 a message appears on the player's own screen")
    check(INGAME_NOTIFICATIONS == nil, "MP-020 never in the game's notification list")
    g_dedicatedServer = {}
    LOG = {}; BananaRegrow.messages = {}
    BananaRegrow.notify("on the server")
    check(#BananaRegrow.messages == 0 and logged("I [BananaRegrow] on the server"), "MP-020 on a dedicated server only to the log")
    g_dedicatedServer = nil
    local m = g_currentMission
    g_currentMission = nil
    LOG = {}
    BananaRegrow.notify("no mission")
    check(#BananaRegrow.messages == 0 and logged("I [BananaRegrow] no mission"), "MP-020 without a mission only to the log")
    g_currentMission = m
    check(INGAME_NOTIFICATIONS == nil, "MP-020 still nothing in the notification list")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
