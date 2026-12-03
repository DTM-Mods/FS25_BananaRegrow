"""Spec tests: marking an area, drawing and messages, the on-foot keys
(docs/specs/area.md AREA-, hud.md HUD-, input.md KEY-).

Usage: python tests/run_area_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402


# ---------------------------------------------------------------------------------------------------------- AREA
def test_corners_and_rectangle():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    BananaRegrow.addCorner(4, 100, 6)
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == 4 and BananaRegrow.corners[1][3] == 6,
        "AREA-001 a corner is added at the given position")
    check(BananaRegrow.rect == nil, "AREA-002 one corner makes no rectangle")
    BananaRegrow.addCorner(-2, 100, 10)
    local r = BananaRegrow.rect
    check(r[1] == -2.5 and r[2] == 5.5 and r[3] == 4.5 and r[4] == 10.5,
        "AREA-002 the rectangle around both corners, grown by 0.5 m: " .. table.concat(r, " "))
    check(BananaRegrow.preview ~= nil, "AREA-010 the second corner counts the area")
    BananaRegrow.addCorner(20, 100, 30)
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == 20, "AREA-001 a third corner starts a new area")
    check(BananaRegrow.rect == nil and BananaRegrow.preview == nil, "AREA-001 the old rectangle and counts are dropped")
    """)


def test_corner_at_player_or_vehicle():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    movePlayer(7, 8)
    BananaRegrow.markCorner()
    check(BananaRegrow.corners[1][1] == 7 and BananaRegrow.corners[1][3] == 8, "AREA-003 on foot the corner is at the player")
    BananaRegrow.clearSelection(true)
    local car = {rootNode = newNode(50, 60)}
    g_localPlayer.getCurrentVehicle = function() return car end
    BananaRegrow.markCorner()
    check(BananaRegrow.corners[1][1] == 50 and BananaRegrow.corners[1][3] == 60, "AREA-003 in a vehicle at the player's vehicle")
    BananaRegrow.clearSelection(true)
    g_localPlayer.getCurrentVehicle = function() return nil end
    g_currentMission.controlledVehicle = {rootNode = newNode(70, 80)}
    BananaRegrow.markCorner()
    check(BananaRegrow.corners[1][1] == 70 and BananaRegrow.corners[1][3] == 80, "AREA-003 else at the mission's controlled vehicle")
    BananaRegrow.clearSelection(true)
    NODES[g_currentMission.controlledVehicle.rootNode] = nil
    BananaRegrow.markCorner()
    eq(#BananaRegrow.corners, 0, "AREA-003 a node that no longer exists marks nothing")
    g_currentMission.controlledVehicle = nil
    local player = g_localPlayer
    g_localPlayer = nil
    BananaRegrow.markCorner()
    eq(#BananaRegrow.corners, 0, "AREA-003 without a player nothing is marked")
    g_localPlayer = player
    """)


def test_second_corner_warnings():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local saved = g_currentMission.vineSystem
    g_currentMission.vineSystem = nil
    NOTES = {}
    BananaRegrow.addCorner(0, 100, 0)
    eq(#NOTES, 0, "AREA-004 the first corner says nothing")
    BananaRegrow.addCorner(5, 100, 5)
    eq(NOTES[1], TEXTS.bananaRegrow_noDlc, "AREA-004 a map without banana plantations: bananaRegrow_noDlc")
    eq(BananaRegrow.lastMessage.isWarning, true, "AREA-004 as a warning")
    g_currentMission.vineSystem = saved
    newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    NOTES = {}
    BananaRegrow.addCorner(100, 100, 100); BananaRegrow.addCorner(105, 100, 105)
    eq(NOTES[1], TEXTS.bananaRegrow_noPlants, "AREA-004 an area without banana plants: bananaRegrow_noPlants")
    eq(BananaRegrow.lastMessage.isWarning, true, "AREA-004 as a warning too")
    NOTES = {}
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    eq(#NOTES, 0, "AREA-004 an area with plants gives no warning")
    """)


def test_take_back_and_clear():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    BananaRegrow.removeLastCorner()
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == -1, "AREA-005 taking back removes the last corner")
    check(BananaRegrow.rect == nil and BananaRegrow.preview == nil, "AREA-005 and with it the rectangle and the counts")
    BananaRegrow.removeLastCorner(); BananaRegrow.removeLastCorner()
    eq(#BananaRegrow.corners, 0, "AREA-005 with nothing marked nothing happens")
    NOTES = {}
    BananaRegrow.clearSelection()
    eq(#NOTES, 0, "AREA-006 clearing with nothing marked says nothing")
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    BananaRegrow.clearSelection(true)
    check(#BananaRegrow.corners == 0 and BananaRegrow.rect == nil and BananaRegrow.preview == nil,
        "AREA-006 clearing removes every corner, the rectangle and the counts")
    eq(#NOTES, 0, "AREA-006 a silent clear says nothing")
    BananaRegrow.addCorner(-1, 100, -1)
    BananaRegrow.clearSelection()
    eq(NOTES[1], TEXTS.bananaRegrow_cleared, "AREA-006 with something marked the player gets bananaRegrow_cleared")
    """)


def test_load_map_clears():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    loadAll()
    check(#BananaRegrow.corners == 0 and BananaRegrow.rect == nil and BananaRegrow.preview == nil,
        "AREA-007 loading a map starts with nothing marked")
    """)


def test_counts():
    lua = new_lua(harvest=True)
    lua.execute(r"""
    loadAll()
    -- 6 plants: 2 to cut, 1 ripe, 1 ripe at its edge only, 1 growing, 1 regrowing
    local A = newOrchard("A.xml", 1, 0, 0, 6, {S.harvested, S.withered, S.harvestReady, S.noFruits, S.greenBig, S.regrowSmall})
    local edge = A.spec_vine.nodes[A.nodes[4]].sections
    PIXELS[sectionKey(edge[1])] = {[S.harvestReady] = 5, [S.noFruits] = 15}
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(17, 100, 1)
    local p = BananaRegrow.preview
    eq(p.numPlants, 6, "AREA-010 how many plants there are")
    eq(p.numNeedCut, 2, "AREA-010 how many need cutting back")
    eq(p.numRipe, 1, "AREA-010 how many are ripe (HARV-002)")
    local byNode = {}
    for _, plant in ipairs(p.plants) do byNode[plant.node] = plant end
    check(byNode[A.nodes[1]].needsCut and not byNode[A.nodes[1]].isRipe and byNode[A.nodes[3]].isRipe
        and not byNode[A.nodes[3]].needsCut and not byNode[A.nodes[4]].isRipe and not byNode[A.nodes[5]].needsCut,
        "AREA-010 each plant knows what it needs")
    -- a plant needs cutting back when any pixel is in a cut state
    PIXELS[sectionKey(A.spec_vine.nodes[A.nodes[5]].sections[2])] = {[S.cutDownHalf] = 1}
    BananaRegrow.refreshPreview()
    eq(BananaRegrow.preview.numNeedCut, 3, "AREA-010 any pixel in a cut state counts")
    CONSOLE.brCutAll()
    eq(BananaRegrow.preview.numNeedCut, 5, "AREA-010 in cut-all mode the cut-all states count (all but the regrowing plant)")
    """)


def test_count_refresh():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.noFruits})
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(5, 100, 1)
    eq(BananaRegrow.preview.numNeedCut, 1, "AREA-011 counted once")
    setPlant(A.spec_vine.nodes[A.nodes[2]].sections, S.withered)
    LISTENER:update(9900)
    eq(BananaRegrow.preview.numNeedCut, 1, "AREA-011 not counted again before 10 seconds")
    LISTENER:update(100)
    eq(BananaRegrow.preview.numNeedCut, 2, "AREA-011 counted again after 10 seconds")
    -- the result of a cut: counted again 1.5 seconds later
    setPlant(A.spec_vine.nodes[A.nodes[1]].sections, S.cutDownFully)
    BananaRegrow.onResult({numCut = 1, numChecked = 2, numDenied = 0})
    LISTENER:update(1400)
    eq(BananaRegrow.preview.numNeedCut, 2, "AREA-012 not yet 1.4 seconds after the result")
    LISTENER:update(100)
    eq(BananaRegrow.preview.numNeedCut, 1, "AREA-012 1.5 seconds after the result the counts are refreshed")
    -- a map without banana plantations isn't counted again
    local saved = g_currentMission.vineSystem
    g_currentMission.vineSystem = nil
    BananaRegrow.addCorner(0, 100, 0); BananaRegrow.addCorner(5, 100, 1)
    check(BananaRegrow.preview.noVineSystem, "AREA-011 a map without banana plantations")
    g_currentMission.vineSystem = saved
    LISTENER:update(20000)
    check(BananaRegrow.preview.noVineSystem, "AREA-011 isn't counted again")
    """)


# ---------------------------------------------------------------------------------------------------------- HUD
HUD_HELPERS = r"""
function linesOfColor(r, g, b)
    local out = {}
    for _, l in ipairs(LINES) do
        if math.abs(l.r - r) < 1e-6 and math.abs(l.g - g) < 1e-6 and math.abs(l.b - b) < 1e-6 then out[#out + 1] = l end
    end
    return out
end
function posts(r, g, b)
    local out = {}
    for _, l in ipairs(linesOfColor(r, g, b)) do if l.x1 == l.x2 and l.z1 == l.z2 then out[#out + 1] = l end end
    return out
end
"""


def test_corner_posts_and_area_lines():
    lua = new_lua(HUD_HELPERS)
    lua.execute(r"""
    loadAll()
    BananaRegrow.addCorner(0, 100, 0)
    LINES = {}
    LISTENER:draw()
    local p = posts(1, 0.85, 0)
    check(#p == 1 and p[1].x1 == 0 and p[1].z1 == 0 and p[1].y1 == 100 and p[1].y2 == 103,
        "HUD-001 a marked corner gets a yellow post 3 m high on the terrain")
    BananaRegrow.addCorner(9, 100, 0)
    LINES = {}
    LISTENER:draw()
    eq(#posts(1, 0.85, 0), 2, "HUD-001 each marked corner gets one")
    local ground = {}
    for _, l in ipairs(linesOfColor(1, 0.85, 0)) do if l.y1 ~= 100 then ground[#ground + 1] = l end end
    -- the rectangle is 10 m by 1 m: 4 pieces on each long side, 1 on each short side
    eq(#ground, 10, "HUD-003 sides are split into pieces of at most 3 m")
    for _, l in ipairs(ground) do
        check(math.abs(l.y1 - 100.3) < 1e-6 and math.abs(l.y2 - 100.3) < 1e-6, "HUD-003 0.3 m above the terrain")
        check(math.sqrt((l.x2 - l.x1) ^ 2 + (l.z2 - l.z1) ^ 2) <= 3 + 1e-6, "HUD-003 no piece longer than 3 m")
    end
    BananaRegrow.clearSelection(true)
    BananaRegrow.addCorner(0, 100, 0); BananaRegrow.addCorner(400, 100, 0)
    LINES = {}
    LISTENER:draw()
    ground = {}
    for _, l in ipairs(linesOfColor(1, 0.85, 0)) do if l.y1 ~= 100 then ground[#ground + 1] = l end end
    eq(#ground, 64 + 1 + 64 + 1, "HUD-003 at most 64 pieces per side")
    """)


def test_corner_post_without_terrain():
    lua = new_lua(HUD_HELPERS)
    lua.execute(r"""
    loadAll()
    g_terrainNode = nil
    g_currentMission.terrainRootNode = nil
    BananaRegrow.addCorner(4, 100, 5)
    LINES = {}
    LISTENER:draw()
    local p = posts(1, 0.85, 0)
    check(#p == 1 and p[1].y1 == 0 and p[1].y2 == 3, "HUD-001 without a terrain the post stands at height 0")
    """)


def test_one_corner_to_cursor():
    lua = new_lua(HUD_HELPERS)
    lua.execute(r"""
    loadAll()
    local brush = ConstructionBrushBananaRegrow.new(nil, CURSOR)
    brush:activate()
    moveCursor(2, 3); brush:onButtonPrimary()
    moveCursor(8, -3)
    LINES = {}
    brush:draw()
    local white = linesOfColor(1, 1, 1)
    check(#white >= 4, "HUD-002 with one corner the tool draws a white rectangle")
    local minX, maxX, minZ, maxZ = math.huge, -math.huge, math.huge, -math.huge
    for _, l in ipairs(white) do
        minX, maxX = math.min(minX, l.x1, l.x2), math.max(maxX, l.x1, l.x2)
        minZ, maxZ = math.min(minZ, l.z1, l.z2), math.max(maxZ, l.z1, l.z2)
    end
    check(minX == 2 and maxX == 8 and minZ == -3 and maxZ == 3, "HUD-002 from the corner to the cursor")
    eq(CURSOR.message, TEXTS.bananaRegrow_hud_oneCorner, "HUD-002 the status is bananaRegrow_hud_oneCorner")
    LINES = {}; RENDERED = {}
    LISTENER:draw()
    eq(#linesOfColor(1, 1, 1), 0, "HUD-002 on foot there is no rectangle to a cursor")
    eq(RENDERED[#RENDERED], TEXTS.bananaRegrow_hud_oneCorner, "HUD-002 on foot the status is bananaRegrow_hud_oneCorner too")
    """)


def test_plant_markers():
    lua = new_lua(HUD_HELPERS)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 3, {S.harvestReady, S.harvested, S.noFruits})
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(9, 100, 1)
    for _, plant in ipairs(BananaRegrow.preview.plants) do plant.isRipe = plant.node == A.nodes[1] end   -- (ripeness itself: run_harvest_spec.py)
    LINES = {}
    LISTENER:draw()
    local ripe, cut, other = posts(1, 0.9, 0), posts(0.2, 1, 0.2), posts(0.6, 0.6, 0.6)
    check(#ripe == 1 and ripe[1].x1 == 1.5 and ripe[1].y2 - ripe[1].y1 == 2, "HUD-004 a ripe plant gets a yellow post of 2 m")
    check(#cut == 1 and cut[1].x1 == 4.5 and math.abs(cut[1].y2 - cut[1].y1 - 1.5) < 1e-6,
        "HUD-004 a plant to cut back gets a green post of 1.5 m")
    eq(#other, 0, "HUD-004 the others get no post without debug logging")
    CONSOLE.brDebug()
    LINES = {}
    LISTENER:draw()
    other = posts(0.6, 0.6, 0.6)
    check(#other == 1 and other[1].x1 == 7.5 and math.abs(other[1].y2 - other[1].y1 - 0.6) < 1e-6,
        "HUD-004 with debug logging the others get a gray post of 0.6 m")
    CONSOLE.brDebug()
    -- at most 2000 plants are drawn
    local many = {}
    for i = 1, 2005 do many[i] = {x = i, z = 0, needsCut = true} end
    BananaRegrow.preview = {numPlants = 2005, numNeedCut = 2005, numRipe = 0, plants = many}
    LINES = {}
    LISTENER:draw()
    eq(#posts(0.2, 1, 0.2), 2000, "HUD-004 at most 2000 plants are drawn")
    """)


def test_status_line():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    eq(BananaRegrow.drawSelection(), nil, "HUD-010 with nothing marked there is no status")
    RENDERED = {}
    LISTENER:draw()
    eq(#RENDERED, 0, "HUD-010 and nothing is written")
    newOrchard("A.xml", 1, 0, 0, 3, {S.harvested, S.harvestReady, S.noFruits})
    BananaRegrow.addCorner(-1, 100, -1); BananaRegrow.addCorner(9.2, 100, 1.4)
    local p = BananaRegrow.preview
    BananaRegrow.preview = nil
    eq(BananaRegrow.drawSelection(), TEXTS.bananaRegrow_hud_counting, "HUD-010 while the counts aren't there: counting")
    BananaRegrow.preview = p
    -- the area is 11.2 x 3.4 m: 11 x 3 in whole meters
    eq(BananaRegrow.drawSelection(), string.format(TEXTS.bananaRegrow_hud_selection, 11, 3, 3, 1) .. string.format(TEXTS.bananaRegrow_hud_ripe, 1),
        "HUD-011 width, length, plants and plants to cut, then the ripe plants")
    p.numRipe = 0
    eq(BananaRegrow.drawSelection(), string.format(TEXTS.bananaRegrow_hud_selection, 11, 3, 3, 1),
        "HUD-011 no ripe part without ripe plants")
    BananaRegrow.cutAll = true
    eq(BananaRegrow.drawSelection(), string.format(TEXTS.bananaRegrow_hud_selection, 11, 3, 3, 1) .. TEXTS.bananaRegrow_hud_cutAll,
        "HUD-011 bananaRegrow_hud_cutAll in cut-all mode")
    """)


def test_nothing_written_when():
    for name, pre in {
        "dedicated server": "g_dedicatedServer = {}",
        "no mission": "MISSION = g_currentMission; g_currentMission = nil",
        "menu open": "g_gui.getIsGuiVisible = function() return true end",
    }.items():
        lua = new_lua()
        lua.execute(r"""
        loadAll()
        BananaRegrow.addCorner(0, 100, 0)
        BananaRegrow.notify("hello")
        """ + pre + r"""
        RENDERED, LINES, DRAWN = {}, {}, 0
        LISTENER:draw()
        eq(#RENDERED, 0, "HUD-020 nothing is written: %s")
        eq(DRAWN, 0, "HUD-020 nothing is drawn: %s")
        """ % (name, name))


def test_screen_lines():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    BananaRegrow.addCorner(0, 100, 0)
    g_time = 10500
    BananaRegrow.notify("old one")
    g_time = 15000
    BananaRegrow.notify("info", false)
    BananaRegrow.notify("problem", true)
    g_time = 16500
    TEXT_CALLS = {}
    LISTENER:draw()
    local renders, colors = {}, {}
    for _, c in ipairs(TEXT_CALLS) do
        if c[1] == "render" then renders[#renders + 1] = c end
        if c[1] == "color" then colors[#colors + 1] = c end
    end
    -- status, then "info" and "problem"; "old one" is 6.5 s old
    eq(#renders, 6, "HUD-021 the status and the messages younger than 6 seconds (each with a shadow)")
    eq(renders[2][5], TEXTS.bananaRegrow_hud_oneCorner, "HUD-021 the status comes first")
    eq(renders[4][5], "info", "HUD-021 then the messages")
    eq(renders[6][5], "problem", "HUD-021 in their order")
    local function isColor(c, r, g, b, a) return math.abs(c[2] - r) < 1e-6 and math.abs(c[3] - g) < 1e-6 and math.abs(c[4] - b) < 1e-6 and math.abs(c[5] - a) < 1e-6 end
    check(isColor(colors[2], 1, 0.9, 0.3, 1), "HUD-021 the status in 1, 0.9, 0.3")
    check(isColor(colors[4], 0.6, 1, 0.5, 1), "HUD-021 others in green 0.6, 1, 0.5")
    check(isColor(colors[6], 1, 0.55, 0.1, 1), "HUD-021 warnings in orange 1, 0.55, 0.1")
    for i = 1, 5, 2 do check(isColor(colors[i], 0, 0, 0, 0.75), "HUD-022 each line over a black shadow (alpha 0.75)") end
    for i = 1, 3 do
        local shadow, line = renders[2 * i - 1], renders[2 * i]
        near(line[2], 0.5, "HUD-022 centered at the middle of the screen")
        near(line[3], 0.92 - (i - 1) * 0.03, "HUD-022 the first at 0.92, each next one 0.03 lower")
        near(line[4], 0.018, "HUD-022 text size 0.018")
        near(shadow[2], 0.5012, "HUD-022 the shadow slightly to the right")
        near(shadow[3], line[3] - 0.0018, "HUD-022 and slightly lower")
    end
    check(TEXT_CALLS[1][1] == "align" and TEXT_CALLS[1][2] == RenderText.ALIGN_CENTER, "HUD-022 centered")
    check(TEXT_CALLS[2][1] == "bold" and TEXT_CALLS[2][2] == true, "HUD-022 bold")
    local n = #TEXT_CALLS
    check(TEXT_CALLS[n - 2][1] == "align" and TEXT_CALLS[n - 2][2] == RenderText.ALIGN_LEFT, "HUD-022 afterward the alignment is left")
    check(TEXT_CALLS[n - 1][1] == "bold" and TEXT_CALLS[n - 1][2] == false, "HUD-022 bold is off")
    check(isColor(TEXT_CALLS[n], 1, 1, 1, 1), "HUD-022 the color is white again")
    -- 6 seconds: a message 5.9 s old still shows, one exactly 6 s old doesn't
    g_time = 20000
    BananaRegrow.messages = {}
    BananaRegrow.notify("young")
    g_time = 25900
    RENDERED = {}
    LISTENER:draw()
    eq(RENDERED[#RENDERED], "young", "HUD-021 a message 5.9 seconds old is still shown")
    g_time = 26000
    RENDERED = {}
    LISTENER:draw()
    eq(RENDERED[#RENDERED], TEXTS.bananaRegrow_hud_oneCorner, "HUD-021 one 6 seconds old isn't")
    -- only the last 3 messages are kept
    for i = 1, 5 do BananaRegrow.notify("m" .. i) end
    eq(#BananaRegrow.messages, 3, "HUD-021 only the last 3 messages are kept")
    eq(BananaRegrow.messages[1].text, "m3", "HUD-021 the oldest are dropped")
    eq(BananaRegrow.lastMessage.text, "m5", "HUD-024 the latest message is kept for the construction tool")
    """)


# ---------------------------------------------------------------------------------------------------------- KEY
def test_keys_registered_in_player_context():
    lua = new_lua()
    lua.execute(r"""
    loadAll(); loadAll()
    local component = {}
    PlayerInputComponent.registerGlobalPlayerActionEvents(component, "PLAYER")
    eq(#REGISTERED, 3, "KEY-001 the three keys register with the player's global action events, once (hook installed once)")
    local names = {}
    for _, e in ipairs(REGISTERED) do names[e.action] = e; check(e.target == component, "KEY-001 in the player's input context") end
    check(names.BANANAREGROW_MARK and names.BANANAREGROW_CUT and names.BANANAREGROW_CLEAR, "KEY-001 mark, cut and clear")
    for _, e in ipairs(REGISTERED) do
        eq(e.text, TEXTS["input_" .. e.action], "KEY-003 each key's help text is input_<action>")
        eq(e.prio, GS_PRIO_LOW, "KEY-003 with low priority")
    end
    eq(names.BANANAREGROW_MARK.visible, true, "KEY-003 the mark key's text is shown")
    eq(names.BANANAREGROW_CLEAR.visible, false, "KEY-003 the clear key's text is hidden with nothing marked")
    press("BANANAREGROW_MARK")
    LISTENER:update(16)
    eq(names.BANANAREGROW_CLEAR.visible, true, "KEY-003 shown while a corner is marked")
    press("BANANAREGROW_CLEAR")
    LISTENER:update(16)
    eq(names.BANANAREGROW_CLEAR.visible, false, "KEY-003 and hidden again, following the corners every frame")
    """)


def test_keys_fallback_hook():
    lua = new_lua(r"""
    MODIFICATIONS = {}
    g_inputBinding.beginActionEventsModification = function(_, ctx) MODIFICATIONS[#MODIFICATIONS + 1] = "begin " .. tostring(ctx) end
    g_inputBinding.endActionEventsModification = function() MODIFICATIONS[#MODIFICATIONS + 1] = "end" end
    PlayerInputComponent = {INPUT_CONTEXT_NAME = "PLAYER", registerActionEvents = function(self) end}
    """)
    lua.execute(r"""
    loadAll()
    PlayerInputComponent.registerActionEvents({player = {isOwner = false}})
    eq(#REGISTERED, 0, "KEY-001 another player's action events register nothing")
    PlayerInputComponent.registerActionEvents({player = {isOwner = true}})
    eq(#REGISTERED, 3, "KEY-001 without registerGlobalPlayerActionEvents the keys come with the owning player's action events")
    check(MODIFICATIONS[1] == "begin PLAYER" and MODIFICATIONS[2] == "end", "KEY-001 inside a modification of the player context")
    """)
    lua = new_lua("PlayerInputComponent = {INPUT_CONTEXT_NAME = 'PLAYER'}")
    lua.execute(r"""
    check(logged("W [BananaRegrow] PlayerInputComponent has no action event registration to hook, keys unavailable"),
        "KEY-001 without either function the log warns that the keys are unavailable")
    """)


def test_no_keys_on_dedicated_server():
    lua = new_lua("g_dedicatedServer = {}")
    lua.execute(r"""
    loadAll()
    PlayerInputComponent.registerGlobalPlayerActionEvents({}, "PLAYER")
    eq(#REGISTERED, 0, "KEY-002 no key on a dedicated server")
    """)
    lua = new_lua("INPUT = g_inputBinding; g_inputBinding = nil")
    lua.execute(r"""
    loadAll()
    PlayerInputComponent.registerGlobalPlayerActionEvents({}, "PLAYER")
    eq(#REGISTERED, 0, "KEY-002 no key without the input system")
    """)


def test_key_actions():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    PlayerInputComponent.registerGlobalPlayerActionEvents({}, "PLAYER")
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    movePlayer(-1, -1); press("BANANAREGROW_MARK")
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == -1, "KEY-010 mark corner adds a corner at the player")
    movePlayer(6, 1); press("BANANAREGROW_MARK")
    press("BANANAREGROW_CUT")
    eq(plantStates(A, 2)[1], S.cutDownFully, "KEY-010 cut back cuts the marked area")
    NOTES = {}
    press("BANANAREGROW_CLEAR")
    check(#BananaRegrow.corners == 0 and NOTES[1] == TEXTS.bananaRegrow_cleared, "KEY-010 clear area clears with a message")
    setPlant(A.spec_vine.nodes[A.nodes[1]].sections, S.withered)
    movePlayer(2, 3)
    press("BANANAREGROW_CUT")
    eq(plantStates(A, 1)[1], S.cutDownFully, "KEY-010 with nothing marked cut back takes the plantation at the player")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
