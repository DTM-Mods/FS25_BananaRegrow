"""Spec tests: the console commands (docs/specs/console.md, CMD-).

Usage: python tests/run_console_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

SCENE = r"""
loadAll()
H = BananaRegrowHarvest
-- T (farm 1): plants at x 1.5, 4.5, 7.5, 10.5, 13.5 (z 0); a station; the player at 0, 0 with the machete
function scene(states)
    T = newDlcOrchard("T.xml", 1, 0, 0, #states, states, true)
    setupHarvest(g_localPlayer, {T}, 25)
    STATION = newStation("Station", 1, 0, 10)
    g_currentMission.placeableSystem = {placeables = {STATION}}
    movePlayer(0, 0)
end
SENT = {}
SERVER_CONN = {sendEvent = function(self, event) SENT[#SENT + 1] = event end}
function asClient() g_server = nil; g_client = {getServerConnection = function() return SERVER_CONN end} end
"""


def test_registration():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local names = {"brDebug", "brCutAll", "brInfo", "brHarvest", "brProbe", "brMenu", "brTrace", "brCollect", "brRipen"}
    for _, name in ipairs(names) do
        check(CONSOLE[name] ~= nil, "CMD-001 " .. name .. " is added when a map loads")
        eq(string.sub(CONSOLE_DESC[name], 1, 13), "Banana Regrow", "CMD-001 " .. name .. "'s description starts with Banana Regrow")
    end
    eq(countKeys(CONSOLE), 9, "CMD-001 nine commands")
    for _, l in ipairs(LISTENERS) do if l.deleteMap then l:deleteMap() end end
    eq(countKeys(CONSOLE), 0, "CMD-001 leaving the map removes all of them")
    """)


def test_debug():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    eq(CONSOLE.brDebug(), "[BananaRegrow] debug ON", "CMD-010 brDebug switches debug logging on")
    LOG = {}
    BananaRegrow.addCorner(3, 100, 4)
    check(logged("I [BananaRegrow] corner 1 at 3.0 4.0"), "CMD-010 debug lines are logged while it is on")
    eq(CONSOLE.brDebug(), "[BananaRegrow] debug OFF", "CMD-010 and off again")
    LOG = {}
    BananaRegrow.addCorner(3, 100, 4)
    check(not logged("corner 2 at"), "CMD-010 no debug lines while it is off")
    """)


def test_cut_all():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.greenBig})
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    eq(BananaRegrow.preview.numNeedCut, 1, "CMD-011 normally the growing plant isn't counted")
    eq(CONSOLE.brCutAll(), "[BananaRegrow] cut ALL plants (also ripe and growing): ON", "CMD-011 brCutAll switches cut-all mode on")
    eq(BananaRegrow.cutAll, true, "CMD-011 cut-all mode is on")
    eq(BananaRegrow.preview.numNeedCut, 2, "CMD-011 a marked area is counted again")
    BananaRegrow.requestCut()
    eq(plantStates(A, 2)[1], S.cutDownFully, "CMD-011 requests made in cut-all mode cut the cut-all states")
    eq(CONSOLE.brCutAll(), "[BananaRegrow] cut ALL plants (also ripe and growing): OFF (only harvested, half-cut and withered)",
        "CMD-011 and off again")
    eq(BananaRegrow.cutAll, false, "CMD-011 cut-all mode is off")
    """)


def test_info():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    eq(CONSOLE.brInfo(), "[BananaRegrow] no banana plantation found, see log", "CMD-012 no banana plantation: says so")
    local A = newOrchard("Near.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    local B = newOrchard("Far.xml", 1, 0, 100, 1, {S.harvested})
    local G = newOrchard("Grapes.xml", 1, 0, 3, 1, {S.harvested}); G.getVineFruitTypeIndex = function() return 3 end
    movePlayer(0, 90)
    LOG = {}
    eq(CONSOLE.brInfo(), "[BananaRegrow] details written to log.txt", "CMD-012 brInfo answers")
    check(logged("I [BananaRegrow] fruit banana index 7 dataPlane 42 channels 0+4 states: 1=regrowSmall 2=regrowMiddle"),
        "CMD-012 the banana fruit type with its states is written to the log")
    check(logged("I [BananaRegrow] vine nodes on map: 4, banana nodes: 3"), "CMD-012 the vine and banana plant nodes are counted")
    check(logged("I [BananaRegrow] plantation type=vineOrchard cfg=Far.xml"), "CMD-012 the plantation with the plant nearest to the player")
    check(not logged("cfg=Near.xml"), "CMD-012 only that one")
    check(logged("I [BananaRegrow] deep probe: node"), "CMD-012 with its details")
    g_currentMission.vineSystem = nil
    eq(CONSOLE.brInfo(), "[BananaRegrow] no vine system on this map", "CMD-012 no vine system: says so")
    g_fruitTypeManager.getFruitTypeByName = function() return nil end
    BananaRegrow.fruit = nil
    eq(CONSOLE.brInfo(), "[BananaRegrow] fruit type BANANA not found", "CMD-012 no fruit type: says so")
    """)


def test_harvest_radius():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady})
    -- plants at 1.5 ... 13.5 m from the player
    eq(CONSOLE.brHarvest("5"), "[BananaRegrow] harvesting 2 ripe plants", "CMD-020 a number: the ripe plants at most that many meters away")
    check(printed("start: 2 plants within 5 m, 2 of them ripe"), "CMD-020 within the radius")
    harvestFrames(1)
    eq(dlcPlantStates(T, 1)[1], S.harvested, "CMD-020 it harvests")
    eq(dlcPlantStates(T, 3)[1], S.harvestReady, "CMD-020 not past the radius")
    eq(dlcPlantStates(T, 1)[1], S.harvested, "CMD-020 it doesn't cut back")
    PRINTED = {}
    eq(CONSOLE.brHarvest(), "[BananaRegrow] harvesting 1 ripe plants", "CMD-020 default 10 m (the plant 7.5 m away, not the one at 10.5 m)")
    check(printed("within 10 m"), "CMD-020 without a value: 10 m")
    harvestFrames(1)
    PRINTED = {}
    CONSOLE.brHarvest("x"); H.finish("t")
    check(printed("within 10 m"), "CMD-020 something that isn't a number: 10 m")
    PRINTED = {}
    CONSOLE.brHarvest("500"); H.finish("t")
    check(printed("within 100 m"), "CMD-020 kept at most 100")
    PRINTED = {}
    CONSOLE.brHarvest("0.2")
    check(printed("within 1 m"), "CMD-020 kept at least 1")
    """)
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady, S.harvestReady})
    movePlayer(-10, 0)
    eq(CONSOLE.brHarvest("ALL"), "[BananaRegrow] harvesting 5 ripe plants", "CMD-020 brHarvest all (any case): the plantation next to the player")
    check(printed("start: 5 plants in the plantation"), "CMD-020 in the plantation")
    """)


def test_harvest_answers():
    cases = [
        ("", "setPlant(T.sectionsByPlant[1], S.noFruits)", "no ripe plants found"),
        ("", "g_currentMission.handToolSystem = {handTools = {}}", "carry the machete first"),
        ("", "g_currentMission.placeableSystem = {placeables = {}}", "no washing station on the map"),
        ("BANANA.terrainDataPlaneId = nil", "", "banana states not available"),
        ("", "g_currentMission.vineSystem = nil", "no vine system on this map"),
        ("", "g_localPlayer = nil", "no player position"),
    ]
    for pre, change, answer in cases:
        lua = new_lua(pre, harvest=True)
        lua.execute(SCENE + r"""
        scene({S.harvestReady})
        %s
        eq(CONSOLE.brHarvest("20"), "[BananaRegrow] %s", "CMD-021 %s")
        """ % (change, answer, answer))
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    movePlayer(500, 500)
    eq(CONSOLE.brHarvest("all"), "[BananaRegrow] no banana plantation next to you", "CMD-021 all: no banana plantation next to you")
    """)


def test_harvest_stop():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    scene({S.harvestReady})
    CONSOLE.brHarvest("20")
    eq(CONSOLE.brHarvest("20"), "[BananaRegrow] harvest stopped", "CMD-022 brHarvest while a harvest runs stops it")
    eq(H.queue, nil, "CMD-022 the harvest is over")
    check(printed("[BananaRegrow:harvest] stopped by brHarvest: 0 plants harvested"), "CMD-022 with 'stopped by brHarvest'")
    eq(#CALLS, 0, "CMD-022 nothing was harvested")
    """)


def test_collect_command():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    STATION = newStation("Station", 1, 0, 10)
    g_currentMission.placeableSystem = {placeables = {STATION}}
    g_currentMission.nodeToObject = {}
    local function bunch(x, z)
        local node = newNode(x, z)
        local b = {className = "BananaBunch", fillLevel = 5, fillType = 222, delete = function(self) self.deleted = true end}
        g_currentMission.nodeToObject[node] = b
        return b
    end
    local near, mid, far = bunch(20, 0), bunch(60, 0), bunch(150, 0)
    eq(CONSOLE.brCollect(), "[BananaRegrow] collect done, see log.txt", "CMD-030 on the server it runs at once")
    check(near.deleted and not mid.deleted, "CMD-030 30 m by default")
    check(printed("within 30 m"), "CMD-030 radius 30")
    CONSOLE.brCollect("500")
    check(mid.deleted and not far.deleted and printed("within 100 m"), "CMD-030 kept at most 100 m")
    PRINTED = {}
    CONSOLE.brCollect("0")
    check(printed("within 1 m"), "CMD-030 kept at least 1 m")
    asClient()
    local answer = CONSOLE.brCollect("12")
    check(string.find(answer, "[BananaRegrow] collect sent to the server (admins only); ", 1, true) == 1,
        "CMD-030 on a client it asks the server: " .. answer)
    check(#SENT == 1 and SENT[1].action == BananaRegrowResearchEvent.ACTION_COLLECT and SENT[1].data.radius == 12
        and SENT[1].data.x == 0 and SENT[1].data.z == 0, "CMD-030 with the player's position and the radius")
    """)


def test_ripen_command():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local R = newDlcOrchard("R.xml", 1, 0, 0, 5, {S.noFruits, S.noFruits, S.noFruits, S.noFruits, S.noFruits}, true)
    movePlayer(0, 0)
    local answer = CONSOLE.brRipen()
    check(string.find(answer, "[BananaRegrow] ripen done, see log.txt ", 1, true) == 1, "CMD-031 on the server or in single player it runs at once: " .. answer)
    eq(dlcPlantStates(R, 1)[1], S.harvestReady, "CMD-031 the player's plants around them are ripe")
    eq(dlcPlantStates(R, 2)[1], S.noFruits, "CMD-031 3 m by default")
    CONSOLE.brRipen("50")
    eq(dlcPlantStates(R, 3)[1], S.harvestReady, "CMD-031 a larger radius (7.5 m away: ripe)")
    eq(dlcPlantStates(R, 4)[1], S.noFruits, "CMD-031 kept at most 10 m (10.5 m away: not)")
    PRINTED = {}
    CONSOLE.brRipen("0.1")
    check(printed("within 0.5 m"), "CMD-031 kept at least 0.5 m")
    asClient()
    answer = CONSOLE.brRipen("2")
    check(string.find(answer, "[BananaRegrow] ripen sent to the server (admins only); ", 1, true) == 1, "CMD-031 on a client it asks the server: " .. answer)
    check(#SENT == 1 and SENT[1].action == BananaRegrowResearchEvent.ACTION_RIPEN and SENT[1].data.radius == 2, "CMD-031 with the radius")
    """)


def test_collect_and_ripen_failures():
    lua = new_lua(harvest=True)
    lua.execute(SCENE + r"""
    local player = g_localPlayer
    g_localPlayer = nil
    eq(CONSOLE.brCollect(), "[BananaRegrow] no player position", "CMD-032 brCollect without a player position")
    eq(CONSOLE.brRipen(), "[BananaRegrow] no player position", "CMD-032 brRipen without a player position")
    g_localPlayer = player
    g_server = nil
    g_client = {getServerConnection = function() return nil end}
    eq(CONSOLE.brCollect(), "[BananaRegrow] could not reach the server", "CMD-032 brCollect on a client without a server connection")
    eq(CONSOLE.brRipen(), "[BananaRegrow] could not reach the server", "CMD-032 brRipen on a client without a server connection")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
