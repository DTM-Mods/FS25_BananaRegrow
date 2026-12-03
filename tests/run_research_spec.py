"""Spec tests: the research tools brProbe, brTrace, brMenu, server requests and relayed lines
(docs/specs/research.md, RES-).

Usage: python tests/run_research_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

# a stand-in for the Beans & Alpacas script environment and its live objects
DLC = r"""
loadAll()
P = BananaRegrowProbe
BananaRailSystem = {}
local railMt = Class(BananaRailSystem)
function BananaRailSystem:addBunch(liters) self.n = (self.n or 0) + 1; return self.n, liters end
function BananaRailSystem:getNumBunches() return self.n or 0 end
function BananaRailSystem:update(dt) end
BananaRailSystem.MAX_BUNCHES = 40
pdlc_beansAndAlpacasPack = {
    BananaRailSystem = BananaRailSystem,
    HandToolBananaKnife = {harvest = function(self, a) return a * 2 end, draw = function() end},
    BananaBunchSpawnEvent = {readStream = function() end, writeStream = function() end, new = function() end},
    Tractor = {drive = function() end},
    secretValue = 5,
}
RAIL = setmetatable({workerManager = {maxNumWorkers = 20, hire = function(self) return true end}}, railMt)
g_currentMission.bananaRailSystem = RAIL
g_currentMission.vineSystem.getVineNode = function() return 1 end
ORCHARD = {typeName = "pdlc_beansAndAlpacasPack.orchard", ["spec_pdlc_beansAndAlpacasPack.orchard"] = {rows = 3},
           grow = function() return "grown" end}
TRUCK = {typeName = "truck", drive = function() end}
g_currentMission.placeableSystem = {placeables = {ORCHARD, TRUCK}}
MACHETE = {typeName = "pdlc_beansAndAlpacasPack.bananaKnife", spec_knife = {sharp = true}, swing = function() return 1 end}
g_currentMission.handToolSystem = {handTools = {MACHETE}}
g_localPlayer.getHeldHandTool = function() return MACHETE end
FSDensityMapUtil = {updateVineCutArea = function() return 7 end, updateFruitArea = function() end}
"""

# client and server in one Lua state: events are written and read through a stream
MP = r"""
USERS = {}
g_currentMission.userManager = {getUserByUserId = function(_, id)
    local u = USERS[id]
    if u ~= nil then return {getIsMasterUser = function() return u end} end
end}
g_currentMission.playerSystem = {getPlayerByConnection = function(_, conn) return conn.player end}
function newConn(farmId, userId)
    local c = {player = {farmId = farmId, userId = userId}, got = {}}
    function c:sendEvent(event) self.got[#self.got + 1] = event end
    return c
end
-- what a connection got, as the client would print it
function deliverTo(conn)
    PRINTED = {}
    for _, event in ipairs(conn.got) do
        STREAMS[9] = {}
        event:writeStream(9, conn)
        local copy = BananaRegrowResearchEvent.emptyNew()
        g_server = nil
        copy:readStream(9, conn)
        g_server = {}
    end
    conn.got = {}
end
function flushAll() for _ = 1, 100 do P:update(16) end end
"""


def test_probe_contents():
    lua = new_lua()
    lua.execute(DLC + r"""
    PRINTED = {}
    eq(CONSOLE.brProbe(), "[BananaRegrow] probe written to log.txt", "RES-001 brProbe answers")
    check(printed("[BananaRegrow:probe] script environments: FS25_BananaRegrow") == nil, "RES-001 (only real environments)")
    local envs = printed("[BananaRegrow:probe] script environments: ")
    check(envs and string.find(envs, "pdlc_beansAndAlpacasPack", 1, true), "RES-001 the script environments")
    local own = printed("[BananaRegrow:probe] pdlc_beansAndAlpacasPack own names (")
    check(own and string.find(own, "secretValue:number", 1, true), "RES-001 the DLC environment and its own names")
    check(printed("[BananaRegrow:probe] class BananaRailSystem (4 functions): addBunch, getNumBunches, superClass, update"),
        "RES-001 every class with a banana, rail ... word with its functions")
    check(printed("[BananaRegrow:probe]   constants: MAX_BUNCHES=40"), "RES-001 and its constants")
    check(printed("class BananaBunchSpawnEvent [EVENT] ("), "RES-001 events marked [EVENT]")
    check(not printed("class Tractor"), "RES-001 not a class without those words")
    check(printed("[BananaRegrow:probe] bananaRailSystem functions: addBunch, getNumBunches, superClass, update"), "RES-001 the live rail system")
    check(printed("[BananaRegrow:probe] workerManager functions: hire"), "RES-001 with its worker manager")
    check(printed("[BananaRegrow:probe] vineSystem functions: getVineNode"), "RES-001 the vine system")
    check(printed("[BananaRegrow:probe] placeable pdlc_beansAndAlpacasPack.orchard functions: grow"), "RES-001 a placeable of each banana type")
    check(printed("placeable pdlc_beansAndAlpacasPack.orchard spec_pdlc_beansAndAlpacasPack.orchard: rows=3"), "RES-001 with its specs")
    check(not printed("placeable truck"), "RES-001 not other placeables")
    check(printed("[BananaRegrow:probe] handTool pdlc_beansAndAlpacasPack.bananaKnife functions: swing"), "RES-001 the hand tool the player holds")
    check(printed("[BananaRegrow:probe] handTool spec_knife: sharp=true"), "RES-001 with its specs")
    check(string.find(PRINTED[#PRINTED], "[BananaRegrow:probe] ===== probe end (", 1, true), "RES-001 it ends with probe end")
    check(not printed("npcWorkerSystem: class="), "RES-001 a mission system that doesn't exist isn't written")
    g_currentMission.npcWorkerSystem = {numWorkers = 2, hire = function() end}
    g_currentMission.orchardBuildManager = {build = function() end}
    g_currentMission.bananaCutDownEffectPool = {size = 4}
    g_localPlayer.getHeldHandTool = nil
    g_currentMission.handToolSystem = {handTools = {{typeName = "shovel"}, {typeName = "pdlc_beansAndAlpacasPack.bananaBunchHolder", hold = function() end}}}
    PRINTED = {}
    CONSOLE.brProbe()
    check(printed("[BananaRegrow:probe] npcWorkerSystem functions: hire") and printed("[BananaRegrow:probe] orchardBuildManager functions: build")
        and printed("[BananaRegrow:probe] bananaCutDownEffectPool fields: size=4"),
        "RES-001 the mission's bananaCutDownEffectPool, npcWorkerSystem and orchardBuildManager when they exist")
    check(printed("[BananaRegrow:probe] handTool pdlc_beansAndAlpacasPack.bananaBunchHolder functions: hold"),
        "RES-001 without a held tool, a carried tool with one of the words")
    g_currentMission.handToolSystem = {handTools = {{typeName = "shovel"}}}
    PRINTED = {}
    CONSOLE.brProbe()
    check(printed("[BananaRegrow:probe] no machete found: hold the machete while running brProbe"), "RES-001 else the no machete line")
    """)
    lua = new_lua(r"""FS25_beansAndAlpacasCopy = {BananaTree = {grow = function() end}}""")
    lua.execute(r"""
    loadAll()
    PRINTED = {}
    CONSOLE.brProbe()
    check(printed("[BananaRegrow:probe] FS25_beansAndAlpacasCopy own names"), "RES-001 or another global whose name contains beansAndAlpacas")
    FS25_beansAndAlpacasCopy = nil
    PRINTED = {}
    CONSOLE.brProbe()
    check(printed("[BananaRegrow:probe] DLC environment pdlc_beansAndAlpacasPack not found"), "RES-001 without it the probe says so")
    """)


def test_probe_on_client():
    lua = new_lua()
    lua.execute(DLC + r"""
    local sent = {}
    g_server = nil
    g_client = {getServerConnection = function() return {sendEvent = function(_, e) sent[#sent + 1] = e end} end}
    eq(CONSOLE.brProbe(), "[BananaRegrow] probe written to log.txt (the server's probe follows as [server] lines)",
        "RES-002 on a client brProbe adds that the server's probe follows")
    check(#sent == 1 and sent[1].action == BananaRegrowResearchEvent.ACTION_PROBE, "RES-002 and asks the server for its probe")
    g_server = {}
    sent = {}
    eq(CONSOLE.brProbe(), "[BananaRegrow] probe written to log.txt", "RES-002 not on the server")
    eq(#sent, 0, "RES-002 nothing sent on the server")
    """)


def test_probe_lines():
    lua = new_lua()
    lua.execute(DLC + r"""
    for i = 1, 3500 do pdlc_beansAndAlpacasPack["BananaClass" .. i] = {f = function() end} end
    PRINTED = {}
    CONSOLE.brProbe()
    eq(#PRINTED, 3000, "RES-003 at most 3000 lines per probe")
    for _, l in ipairs(PRINTED) do check(string.sub(l, 1, 21) == "[BananaRegrow:probe] ", "RES-003 probe lines start with [BananaRegrow:probe]") end
    PRINTED = {}
    CONSOLE.brProbe()
    eq(#PRINTED, 3000, "RES-003 per probe: the next probe writes again")
    """)


def test_trace_on():
    lua = new_lua()
    lua.execute(DLC + r"""
    local orig = {
        addBunch = BananaRailSystem.addBunch, update = BananaRailSystem.update, knife = pdlc_beansAndAlpacasPack.HandToolBananaKnife.harvest,
        draw = pdlc_beansAndAlpacasPack.HandToolBananaKnife.draw, hire = RAIL.workerManager.hire, vine = g_currentMission.vineSystem.getVineNode,
        grow = ORCHARD.grow, drive = TRUCK.drive, swing = MACHETE.swing, cut = FSDensityMapUtil.updateVineCutArea,
        fruit = FSDensityMapUtil.updateFruitArea, own = BananaRegrow.addCorner, harvest = BananaRegrowHarvest.begin,
        tractor = pdlc_beansAndAlpacasPack.Tractor.drive,
    }
    local answer = CONSOLE.brTrace()
    check(string.find(answer, "[BananaRegrow] trace ON (", 1, true) == 1, "RES-010 brTrace answers trace ON: " .. answer)
    check(BananaRailSystem.addBunch ~= orig.addBunch and pdlc_beansAndAlpacasPack.HandToolBananaKnife.harvest ~= orig.knife,
        "RES-010 the functions of the classes found by the probe are wrapped")
    check(rawget(RAIL.workerManager, "hire") ~= orig.hire, "RES-010 the rail system's worker manager")
    check(g_currentMission.vineSystem.getVineNode ~= orig.vine, "RES-010 the vine system")
    check(ORCHARD.grow ~= orig.grow and TRUCK.drive == orig.drive, "RES-010 every banana placeable, not others")
    check(MACHETE.swing ~= orig.swing, "RES-010 the banana hand tools")
    check(FSDensityMapUtil.updateVineCutArea ~= orig.cut and FSDensityMapUtil.updateFruitArea == orig.fruit,
        "RES-010 the vine functions of FSDensityMapUtil")
    check(BananaRailSystem.update == orig.update and pdlc_beansAndAlpacasPack.HandToolBananaKnife.draw == orig.draw,
        "RES-010 frame functions such as update and draw are left alone")
    check(BananaRegrow.addCorner == orig.own and BananaRegrowHarvest.begin == orig.harvest, "RES-010 not the mod's own")
    check(pdlc_beansAndAlpacasPack.Tractor.drive == orig.tractor, "RES-010 not classes the probe doesn't list")
    local n = tonumber(string.match(answer, "trace ON %((%d+) functions%)"))
    eq(n, #P.wrapped, "RES-010 the answer counts the wrapped functions")
    """)


def test_trace_calls():
    lua = new_lua()
    lua.execute(DLC + r"""
    CONSOLE.brTrace()
    PRINTED = {}
    for i = 1, 6 do
        local a, b = RAIL:addBunch(2.5)
        eq(a, i, "RES-011 every call still goes to the original")
        eq(b, 2.5, "RES-011 and returns its results")
    end
    local calls, results = 0, 0
    for _, l in ipairs(PRINTED) do
        check(string.sub(l, 1, 21) == "[BananaRegrow:trace] ", "RES-011 trace lines start with [BananaRegrow:trace]")
        if string.find(l, "-> BananaRailSystem.addBunch(", 1, true) then calls = calls + 1 end
        if string.find(l, "<- BananaRailSystem.addBunch = ", 1, true) then results = results + 1 end
    end
    check(calls == 4 and results == 4, "RES-011 the first 4 calls of each function are logged")
    local callLine = printed("[BananaRegrow:trace] -> BananaRailSystem.addBunch(")
    check(callLine and string.find(callLine, ", 2.500)", 1, true), "RES-011 with their arguments")
    check(printed("[BananaRegrow:trace] <- BananaRailSystem.addBunch = 1, 2.500"), "RES-011 and their results")
    -- at most 1500 trace lines
    local many = {}
    for i = 1, 400 do many["f" .. i] = function() return i end end
    CONSOLE.brTrace()
    pdlc_beansAndAlpacasPack.BananaMany = many
    CONSOLE.brTrace()
    PRINTED = {}
    for _ = 1, 4 do for i = 1, 400 do many["f" .. i]() end end
    eq(#PRINTED, 1500 - 1, "RES-011 at most 1500 trace lines (one was the trace ON line)")
    """)


def test_new_hand_tools():
    lua = new_lua()
    lua.execute(DLC + r"""
    CONSOLE.brTrace()
    P:update(16)
    local bunch = {typeName = "pdlc_beansAndAlpacasPack.bananaBunch", hang = function() return "hung" end}
    local original = bunch.hang
    table.insert(g_currentMission.handToolSystem.handTools, bunch)
    P:update(200)
    eq(bunch.hang, original, "RES-012 not before 250 ms")
    P:update(50)
    check(bunch.hang ~= original, "RES-012 banana hand tools that appear are wrapped too, checked every 250 ms")
    eq(bunch.hang(), "hung", "RES-012 and still work")
    """)


def test_trace_off():
    lua = new_lua()
    lua.execute(DLC + r"""
    local addBunch, harvest = BananaRailSystem.addBunch, pdlc_beansAndAlpacasPack.HandToolBananaKnife.harvest
    CONSOLE.brTrace()
    local n = #P.wrapped
    for _ = 1, 6 do RAIL:addBunch(1) end
    local replaced = function() end
    pdlc_beansAndAlpacasPack.HandToolBananaKnife.harvest = replaced
    PRINTED = {}
    eq(CONSOLE.brTrace(), "[BananaRegrow] trace OFF, see log.txt", "RES-013 brTrace again switches it off")
    eq(BananaRailSystem.addBunch, addBunch, "RES-013 a wrapped function gets its original back")
    eq(pdlc_beansAndAlpacasPack.HandToolBananaKnife.harvest, replaced, "RES-013 only when it is still the wrapper")
    local line = printed("[BananaRegrow:trace] trace OFF: " .. n .. " functions restored. Calls while on: ")
    check(line and string.find(line, "BananaRailSystem.addBunch x6", 1, true), "RES-013 the log gets the calls while on")
    eq(P.tracing, false, "RES-013 the trace is off")
    """)


def test_trace_on_client():
    lua = new_lua()
    lua.execute(DLC + MP + r"""
    local sent = {}
    g_server = nil
    g_client = {getServerConnection = function() return {sendEvent = function(_, e) sent[#sent + 1] = e end} end}
    CONSOLE.brTrace()
    CONSOLE.brTrace()
    check(#sent == 2 and sent[1].action == BananaRegrowResearchEvent.ACTION_TRACE and sent[1].data.on == true
        and sent[2].data.on == false, "RES-014 on a client brTrace also switches the server's trace on and off")
    g_server = {}; g_client = nil
    USERS[7] = true
    local conn = newConn(1, 7)
    P.serverAction(BananaRegrowResearchEvent.ACTION_TRACE, {on = true}, conn)
    check(P.tracing and P.traceConnection == conn, "RES-014 the server traces for that client")
    RAIL:addBunch(1)
    flushAll()
    deliverTo(conn)
    check(printed("[server] [BananaRegrow:trace] -> BananaRailSystem.addBunch("), "RES-014 the trace lines go to that client")
    P.serverAction(BananaRegrowResearchEvent.ACTION_TRACE, {on = false}, conn)
    check(not P.tracing and P.traceConnection == nil and #P.wrapped == 0, "RES-014 and it switches off again")
    """)


def test_trace_off_on_map_leave():
    lua = new_lua()
    lua.execute(DLC + r"""
    local addBunch = BananaRailSystem.addBunch
    CONSOLE.brTrace()
    P.relay("waiting line", {})
    P:deleteMap()
    eq(BananaRailSystem.addBunch, addBunch, "RES-015 leaving the map switches a running trace off")
    eq(P.tracing, false, "RES-015 the trace is off")
    eq(#P.relayQueue, 0, "RES-015 lines not yet relayed are dropped")
    """)


def test_admin_only():
    lua = new_lua()
    lua.execute(DLC + MP + r"""
    local R = newDlcOrchard("R.xml", 1, 0, 0, 1, {S.noFruits}, true)
    local conn = newConn(1, 7)
    USERS[7] = false
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, conn)
    eq(dlcPlantStates(R, 1)[1], S.noFruits, "RES-020 a request of a player who isn't admin does nothing")
    flushAll(); deliverTo(conn)
    check(printed("[server] [BananaRegrow:probe] server: brRipen refused - log in as admin first (Esc > admin login)"),
        "RES-020 the player gets the line that it was refused")
    for action, name in pairs({[1] = "brProbe", [2] = "brTrace", [5] = "brCollect"}) do
        P.serverAction(action, {on = true, x = 0, z = 0}, conn)
        flushAll(); deliverTo(conn)
        check(printed("server: " .. name .. " refused"), "RES-020 refused: " .. name)
    end
    eq(P.tracing, false, "RES-020 a refused trace stays off")
    local unknown = newConn(1, 99)
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, unknown)
    eq(dlcPlantStates(R, 1)[1], S.noFruits, "RES-020 a player whose user isn't known is no admin")
    flushAll(); deliverTo(unknown)
    check(printed("server: brRipen refused"), "RES-020 and is refused")
    USERS[8] = "yes"
    local vague = newConn(1, 8)
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, vague)
    eq(dlcPlantStates(R, 1)[1], S.noFruits, "RES-020 only a master user flag of true makes an admin")
    flushAll(); deliverTo(vague)
    check(printed("server: brRipen refused"), "RES-020 anything else is refused")
    USERS[7] = true
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, conn)
    eq(dlcPlantStates(R, 1)[1], S.harvestReady, "RES-020 an admin's request is done (master user of the player's user)")
    setPlant(R.sectionsByPlant[1], S.noFruits)
    local viaConn = newConn(1, nil)
    g_currentMission.userManager.getUserByConnection = function(_, c) if c == viaConn then return {getIsMasterUser = function() return true end} end end
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, viaConn)
    eq(dlcPlantStates(R, 1)[1], S.harvestReady, "RES-020 or the master user of the connection")
    setPlant(R.sectionsByPlant[1], S.noFruits)
    g_currentMission.userManager = nil
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, nil)
    eq(dlcPlantStates(R, 1)[1], S.harvestReady, "RES-020 a request without a connection is always allowed")
    local B = newDlcOrchard("B.xml", 2, 0, 20, 1, {S.noFruits}, true)
    g_localPlayer.farmId = 1
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 20, radius = 5}, nil)
    eq(dlcPlantStates(B, 1)[1], S.noFruits, "RES-020 for the local farm")
    """)


def test_request_farm():
    lua = new_lua()
    lua.execute(DLC + MP + r"""
    USERS[7] = true
    local A = newDlcOrchard("A.xml", 1, 0, 0, 1, {S.noFruits}, true)
    local B = newDlcOrchard("B.xml", 2, 0, 3, 1, {S.noFruits}, true)
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 1.5, z = 1.5, radius = 5}, newConn(2, 7))
    eq(dlcPlantStates(B, 1)[1], S.harvestReady, "RES-021 the farm of a server request is the connection's player's farm")
    eq(dlcPlantStates(A, 1)[1], S.noFruits, "RES-021 not another farm")
    """)


def test_ripen():
    lua = new_lua()
    lua.execute(DLC + r"""
    local A = newOrchard("A.xml", 1, 0, 0, 3, {{S.harvested, S.harvestReady, S.withered}, S.harvestReady, S.noFruits})
    local B = newOrchard("B.xml", 2, 0, 1, 1, {S.noFruits})
    PRINTED = {}
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 5}, nil)
    local st = plantStates(A, 1)
    check(st[1] == S.harvestReady and st[2] == S.harvestReady and st[3] == S.harvestReady,
        "RES-022 every banana pixel that isn't harvestReady is set to harvestReady")
    eq(plantStates(A, 3)[1], S.noFruits, "RES-022 only within the radius")
    eq(plantStates(B, 1)[1], S.noFruits, "RES-022 only the farm's plants")
    eq(UPDATED[A.nodes[1]], 1, "RES-022 plants that changed are refreshed")
    eq(UPDATED[A.nodes[2]], nil, "RES-022 plants already ripe aren't")
    check(printed("[BananaRegrow:probe] ripen: 1 of 3 banana plants within 5.0 m of 0.0 0.0 made ripe (farm 1)"), "RES-022 the log line")
    """)


def test_ripen_and_collect_failures():
    cases = [
        ("BANANA.terrainDataPlaneId = nil", "{x = 0, z = 0, radius = 3}", "ripen: banana fruit type or density map not available"),
        ("DensityMapFilter.new = function() return nil end", "{x = 0, z = 0, radius = 3}", "ripen: banana fruit type or density map not available"),
        ("BANANA.nameToGrowthState.HARVESTREADY = nil; BANANA.growthStateToName[8] = 'x'", "{x = 0, z = 0, radius = 3}", "ripen: state harvestReady not found"),
        ("", "{radius = 3}", "ripen: no position given"),
    ]
    for pre, data, line in cases:
        lua = new_lua(pre)
        lua.execute(DLC + r"""
        local A = newOrchard("A.xml", 1, 0, 0, 1, {S.noFruits})
        PRINTED = {}
        P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, %s, nil)
        check(printed("[BananaRegrow:probe] %s"), "RES-023 %s")
        eq(plantStates(A, 1)[1], S.noFruits, "RES-023 and changes nothing (%s)")
        """ % (data, line, line, line))
    lua = new_lua()
    lua.execute(DLC + r"""
    g_currentMission.vineSystem = nil
    PRINTED = {}
    P.serverAction(BananaRegrowResearchEvent.ACTION_RIPEN, {x = 0, z = 0, radius = 3}, nil)
    check(printed("[BananaRegrow:probe] ripen: no vine system on this map"), "RES-023 ripen without a vine system")
    PRINTED = {}
    P.serverAction(BananaRegrowResearchEvent.ACTION_COLLECT, {radius = 3}, nil)
    check(printed("[BananaRegrow:probe] collect: no position given"), "RES-023 collect without a position")
    """)


def test_relay():
    lua = new_lua()
    lua.execute(DLC + MP + r"""
    local conn = newConn(1, 7)
    P.relay(string.rep("a", 2500), conn)
    eq(#P.relayQueue, 3, "RES-030 a line is split into pieces of at most 1000 characters")
    check(#P.relayQueue[1].text == 1000 and #P.relayQueue[3].text == 500, "RES-030 1000, 1000, 500")
    for i = 1, 20 do P.relay(string.rep("b", 400), conn) end
    P:update(16)
    eq(#conn.got, 3, "RES-030 at most 3 messages per frame")
    for _, e in ipairs(conn.got) do check(#e.data.text < 1800, "RES-030 each message under 1800 characters") end
    eq(#conn.got[1].data.text, 1000, "RES-030 two 1000 pieces don't fit in one message")
    eq(#conn.got[3].data.text, 4 * 400 + 3, "RES-030 short pieces are joined with line breaks while under 1800")
    flushAll()
    local total = 0
    for _, e in ipairs(conn.got) do for _ in string.gmatch(e.data.text .. "\n", "([^\n]*)\n") do total = total + 1 end end
    eq(total, 23, "RES-030 nothing is lost")
    local closed = newConn(1, 7)
    closed.isConnected = false
    P.relay("bye", closed)
    flushAll()
    eq(#closed.got, 0, "RES-030 a connection that closed gets nothing")
    eq(#P.relayQueue, 0, "RES-030 and its lines are dropped")
    -- the limit: a joined message stays below 1800 characters (pieces + line breaks)
    local c2 = newConn(1, 7)
    P.relay(string.rep("x", 1000), c2); P.relay(string.rep("y", 798), c2)
    flushAll()
    check(#c2.got == 1 and #c2.got[1].data.text == 1799, "RES-030 1000 + line break + 798 = 1799 characters: one message")
    local c3 = newConn(1, 7)
    P.relay(string.rep("x", 1000), c3); P.relay(string.rep("y", 799), c3)
    flushAll()
    check(#c3.got == 2 and #c3.got[1].data.text == 1000, "RES-030 1800 characters would not be less than 1800: two messages")
    -- lines for different connections are never joined
    local c4, c5 = newConn(1, 7), newConn(1, 7)
    P.relay("for four", c4); P.relay("for five", c5); P.relay("four again", c4)
    flushAll()
    check(#c4.got == 2 and c4.got[1].data.text == "for four" and c4.got[2].data.text == "four again"
        and #c5.got == 1 and c5.got[1].data.text == "for five", "RES-030 each connection gets only its own lines")
    """)


def test_server_lines_on_client():
    lua = new_lua()
    lua.execute(DLC + r"""
    PRINTED = {}
    P.onServerLog("first\n\nsecond")
    eq(#PRINTED, 2, "RES-031 empty lines are skipped")
    eq(PRINTED[1], "[server] first", "RES-031 each received line is written as [server] <line>")
    eq(PRINTED[2], "[server] second", "RES-031 in order")
    """)


def test_research_event_stream():
    lua = new_lua()
    lua.execute(DLC + r"""
    local E = BananaRegrowResearchEvent
    check(E.ACTION_PROBE == 1 and E.ACTION_TRACE == 2 and E.ACTION_RIPEN == 3 and E.ACTION_LOG == 4 and E.ACTION_COLLECT == 5,
        "RES-040 probe 1, trace 2, ripen 3, log 4, collect 5")
    local function written(action, data)
        STREAMS[1] = {}; WRITES = {}
        E.new(action, data):writeStream(1)
        return WRITES
    end
    local w = written(E.ACTION_PROBE)
    check(#w == 1 and w[1][1] == "uint" and w[1][2] == 1 and w[1][3] == 3, "RES-040 the action in 3 bits")
    w = written(E.ACTION_TRACE, {on = true})
    check(#w == 2 and w[2][1] == "bool" and w[2][2] == true, "RES-040 for trace whether it is on")
    for _, action in ipairs({E.ACTION_RIPEN, E.ACTION_COLLECT}) do
        w = written(action, {x = 1.5, z = 2.5, radius = 3})
        check(#w == 4 and w[2][1] == "float" and w[2][2] == 1.5 and w[3][2] == 2.5 and w[4][2] == 3,
            "RES-040 for ripen and collect x, z and radius as floats")
    end
    w = written(E.ACTION_LOG, {text = "a\nb"})
    check(#w == 2 and w[2][1] == "string" and w[2][2] == "a\nb", "RES-040 for log the text")
    -- read back
    local got
    P.serverAction = function(action, data, conn) got = {action, data, conn} end
    g_server = {}
    STREAMS[1] = {}
    E.new(E.ACTION_RIPEN, {x = 1.5, z = 2.5, radius = 3}):writeStream(1)
    local conn = {}
    E.emptyNew():readStream(1, conn)
    check(got[1] == E.ACTION_RIPEN and got[2].x == 1.5 and got[2].z == 2.5 and got[2].radius == 3 and got[3] == conn,
        "RES-040 reading gives back the action and its data")
    """)


def test_research_event_run():
    lua = new_lua()
    lua.execute(DLC + r"""
    local E = BananaRegrowResearchEvent
    local got = {}
    P.serverAction = function(action, data, conn) got[#got + 1] = {action, conn} end
    g_server = nil
    PRINTED = {}
    E.new(E.ACTION_LOG, {text = "hello"}):run({})
    eq(PRINTED[1], "[server] hello", "RES-041 a log event prints its lines on the client")
    E.new(E.ACTION_PROBE):run({})
    eq(#got, 0, "RES-041 other actions do nothing on a client")
    g_server = {}
    local conn = {}
    E.new(E.ACTION_PROBE):run(conn)
    check(#got == 1 and got[1][1] == E.ACTION_PROBE and got[1][2] == conn, "RES-041 on the server, for the connection it came from")
    """)


MENU = r"""
InputAction.MENU_EXTRA_1 = 101
InputAction.MENU_ACTIVATE = 102
InGameMenuProductionFrame = {POINTS_OWNED = 1, SOME_TEXT = "x"}
function InGameMenuProductionFrame:updateMenuButtons() self.menuButtonInfo = {self.visitButtonInfo} end
function InGameMenuProductionFrame:getSelectedProduction() return self.selectedProduction, self.selectedPoint end
local function dlcHook(frame) table.insert(frame.menuButtonInfo, frame.manageWorkersButtonInfo) end
InGameMenuProductionFrame.updateMenuButtons = Utils.appendedFunction(InGameMenuProductionFrame.updateMenuButtons, dlcHook)
WASHING = {typeName = "pdlc_beansAndAlpacasPack.bananaWashingStation", configFileNameClean = "bananaWashingStation",
           ownerFarmId = 5, ["spec_pdlc_beansAndAlpacasPack.bananaWashingStation"] = {numWorkers = 0}}
function WASHING:getIsBananaWashingStation() return true end
PAGE = setmetatable({
    visitButtonInfo = {inputAction = InputAction.MENU_ACTIVATE, text = "Visit", callback = function() end},
    manageWorkersButtonInfo = {inputAction = InputAction.MENU_EXTRA_1, text = "Manage workers", callback = function() end},
    selectedProduction = {id = "bananaWashing"},
    selectedPoint = {owningPlaceable = WASHING, capacity = 9},
    pointsSelector = {getState = function() return 1 end},
}, {__index = InGameMenuProductionFrame})
PAGE:updateMenuButtons()
"""


def test_menu_probe():
    lua = new_lua(MENU)
    lua.execute(r"""
    loadAll()
    g_inGameMenu = {pageProduction = PAGE}
    PRINTED = {}
    eq(CONSOLE.brMenu(), "[BananaRegrow] menu probe written to log.txt", "RES-050 brMenu answers")
    check(printed("[BananaRegrow:probe] InGameMenuProductionFrame functions (2): getSelectedProduction, updateMenuButtons"),
        "RES-050 the functions of InGameMenuProductionFrame")
    check(printed("[BananaRegrow:probe] InGameMenuProductionFrame constants: POINTS_OWNED=1 SOME_TEXT=\"x\""), "RES-050 and its constants")
    check(printed("[BananaRegrow:probe] InGameMenuProductionFrame.updateMenuButtons "), "RES-050 the hook chain behind its button functions")
    check(printed("upvalue oldFunc") and printed("upvalue newFunc"), "RES-050 through the hooks' closures")
    check(printed("[BananaRegrow:probe] button manageWorkersButtonInfo: text=\"Manage workers\" inputAction=MENU_EXTRA_1"),
        "RES-050 every button with its text and input action")
    check(printed("[BananaRegrow:probe] bottom bar now (2 buttons):") and printed("2. [manageWorkersButtonInfo]"),
        "RES-050 the buttons now in the bottom bar")
    check(printed("[BananaRegrow:probe] points selector state: 1 (owned = 1)"), "RES-050 the selector state")
    check(printed("[BananaRegrow:probe] selected production point fields: capacity=9"), "RES-050 the selected production point")
    check(printed("[BananaRegrow:probe] placeable pdlc_beansAndAlpacasPack.bananaWashingStation (bananaWashingStation) farm 5"),
        "RES-050 with its placeable")
    check(string.find(PRINTED[#PRINTED], "[BananaRegrow:probe] ===== menu probe end (", 1, true), "RES-050 it ends with menu probe end")
    -- the page found by its functions when it has another name
    g_inGameMenu = {somePage = PAGE}
    PRINTED = {}
    CONSOLE.brMenu()
    check(printed("[BananaRegrow:probe] production page: g_inGameMenu.somePage"), "RES-050 the production page under any name")
    """)


def test_menu_probe_missing():
    lua = new_lua(MENU)
    lua.execute(r"""
    loadAll()
    g_inGameMenu = {}
    eq(CONSOLE.brMenu(), "[BananaRegrow] menu probe: production page not found, see log.txt", "RES-051 without the page in the in-game menu")
    g_inGameMenu = nil
    eq(CONSOLE.brMenu(), "[BananaRegrow] menu probe: production page not found, see log.txt", "RES-051 without the in-game menu")
    InGameMenuProductionFrame = nil
    eq(CONSOLE.brMenu(), "[BananaRegrow] InGameMenuProductionFrame not found", "RES-051 without the page class")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
