"""Spec tests: the construction menu tool (docs/specs/brush.md, BRUSH-).

Usage: python tests/run_brush_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

CURSOR_SPY = r"""
CURSOR_CALLS = {}
for _, name in ipairs({"setRotationEnabled", "setShape", "setShapeSize"}) do
    CURSOR[name] = function(self, v) CURSOR_CALLS[name] = v end
end
"""

TOOL = r"""
loadAll()
brush = ConstructionBrushBananaRegrow.new(nil, CURSOR)
brush:activate()
-- G (farm 1) at z 600: harvested, harvested, ripe, withered, growing; plants at x 1.5 ... 13.5
G = newDlcOrchard("G.xml", 1, 0, 600, 5, {S.harvested, S.harvested, S.harvestReady, S.withered, S.noFruits}, true)
function click(x, z) moveCursor(x, z); brush:update(300); brush:onButtonPrimary() end
"""


def test_brush_type_registered():
    lua = new_lua()
    lua.execute(r"""
    local t = BRUSH_TYPES.bananaRegrow
    check(t ~= nil and t.className == "ConstructionBrushBananaRegrow", "BRUSH-001 the brush type bananaRegrow with its class")
    eq(t.filename, g_currentModDirectory .. "scripts/ConstructionBrushBananaRegrow.lua", "BRUSH-001 from scripts/ConstructionBrushBananaRegrow.lua")
    check(ConstructionBrushBananaRegrow ~= nil, "BRUSH-001 the class is loaded from that file")
    """)
    lua = new_lua("g_constructionBrushTypeManager = nil")
    lua.execute(r"""
    check(logged("W [BananaRegrow] construction brush manager not found, the Shift-P tool is unavailable (keys still work)"),
        "BRUSH-001 without the brush type manager the log warns")
    loadAll()
    PlayerInputComponent.registerGlobalPlayerActionEvents({}, "PLAYER")
    eq(#REGISTERED, 3, "BRUSH-001 and the keys still work")
    """)


def test_buttons_and_permission():
    lua = new_lua()
    lua.execute(TOOL + r"""
    check(brush.supportsPrimaryButton == true and brush.supportsSecondaryButton == true, "BRUSH-002 the left and the right mouse button")
    eq(brush.requiredPermission, Farm.PERMISSION.LANDSCAPING, "BRUSH-002 needs the farm's landscaping permission")
    """)


def test_open_and_leave():
    lua = new_lua(CURSOR_SPY)
    lua.execute(r"""
    loadAll()
    BananaRegrow.addCorner(1, 100, 1)
    BananaRegrow.notify("from on foot")
    NOTES = {}
    local brush = ConstructionBrushBananaRegrow.new(nil, CURSOR)
    brush:activate()
    check(CURSOR_CALLS.setRotationEnabled == false and CURSOR_CALLS.setShape == GuiTopDownCursor.SHAPES.CIRCLE
        and CURSOR_CALLS.setShapeSize == 1, "BRUSH-003 a round cursor of size 1 without rotation")
    check(CURSOR.terrainOnly == true and CURSOR.color == GuiTopDownCursor.SHAPES_COLORS.SUCCESS, "BRUSH-003 on the terrain only, success color")
    check(#BananaRegrow.corners == 0 and #NOTES == 0, "BRUSH-003 opening clears the area silently")
    eq(BananaRegrow.lastMessage, nil, "BRUSH-003 and hides messages from before")
    BananaRegrow.addCorner(1, 100, 1)
    brush:deactivate()
    check(#BananaRegrow.corners == 0 and #NOTES == 0, "BRUSH-003 leaving clears the area silently")
    check(CURSOR.terrainOnly == false and CURSOR.color == GuiTopDownCursor.SHAPES_COLORS.SELECT, "BRUSH-003 terrain-only off, select color")
    """)


def test_plantation_under_cursor():
    lua = new_lua()
    lua.execute(TOOL + r"""
    moveCursor(3, 600)
    brush:update(300)
    eq(brush.hoverCount, 5, "BRUSH-010 the plantation under the cursor and its number of plants")
    moveCursor(900, 900)
    brush:update(200)
    eq(brush.hoverCount, 5, "BRUSH-010 looked up only four times a second")
    brush:update(50)
    eq(brush.hoverCount, nil, "BRUSH-010 after 250 ms again")
    moveCursor(3, 600)
    BananaRegrow.addCorner(0, 100, 0)
    brush:update(300)
    eq(brush.hoverCount, nil, "BRUSH-010 only with nothing marked")
    """)


def test_left_click():
    lua = new_lua()
    lua.execute(TOOL + r"""
    click(-1, 599)
    eq(#BananaRegrow.corners, 1, "BRUSH-011 the first click sets a corner at the cursor")
    check(BananaRegrow.corners[1][1] == -1 and BananaRegrow.corners[1][3] == 599, "BRUSH-011 at the cursor")
    click(14, 601)
    eq(#BananaRegrow.corners, 2, "BRUSH-011 the second click sets the opposite corner")
    click(14, 601)
    eq(dlcPlantStates(G, 1)[1], S.cutDownFully, "BRUSH-011 with plants to work on a left click starts the cut")
    eq(#BananaRegrow.corners, 2, "BRUSH-011 and sets no corner")
    setPlant(G.sectionsByPlant[3], S.cutDownFully)
    BananaRegrow.refreshPreview()
    click(50, 50)
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == 50, "BRUSH-011 a finished area with nothing to do: a new area")
    moveCursor(nil, nil)
    CURSOR.x = nil
    brush:onButtonPrimary()
    eq(#BananaRegrow.corners, 1, "BRUSH-011 without a cursor position nothing happens")
    """)


def test_plants_a_click_works_on():
    lua = new_lua()
    lua.execute(TOOL + r"""
    click(-1, 599); click(14, 601)
    brush:update(300)
    -- 3 to cut back, 1 ripe
    eq(brush:getButtonPrimaryText(), string.format(TEXTS.bananaRegrow_brush_harvestCut, 1, 4),
        "BRUSH-012 the plants to cut back plus the ripe ones")
    CONSOLE.brCutAll()
    brush:update(300)
    eq(brush:getButtonPrimaryText(), string.format(TEXTS.bananaRegrow_brush_harvestCut, 1, 5),
        "BRUSH-012 in cut-all mode only the ones that need cutting back (the ripe one is in that count)")
    """)


def test_right_click():
    lua = new_lua()
    lua.execute(TOOL + r"""
    click(-1, 599); click(14, 601)
    brush:onButtonSecondary()
    check(#BananaRegrow.corners == 1 and BananaRegrow.corners[1][1] == -1, "BRUSH-013 right click takes back the last corner")
    brush:onButtonSecondary()
    eq(#BananaRegrow.corners, 0, "BRUSH-013 and the one before")
    moveCursor(900, 900); brush:update(300)
    brush:onButtonSecondary()
    eq(dlcPlantStates(G, 1)[1], S.harvested, "BRUSH-013 nothing under the cursor: nothing happens")
    moveCursor(5, 600); brush:update(300)
    NOTES = {}
    brush:onButtonSecondary()
    eq(NOTES[1], string.format(TEXTS.bananaRegrow_wholeOrchard, 5), "BRUSH-013 a plantation under the cursor: the whole plantation")
    eq(dlcPlantStates(G, 1)[1], S.cutDownFully, "BRUSH-013 is cut back")
    eq(dlcPlantStates(G, 5)[1], S.noFruits, "BRUSH-013 (growing plants stay)")
    """)


def test_escape():
    lua = new_lua()
    lua.execute(TOOL + r"""
    eq(brush:canCancel(), false, "BRUSH-014 nothing to cancel with nothing marked")
    click(-1, 599)
    eq(brush:canCancel(), true, "BRUSH-014 Esc can cancel while a corner is marked")
    NOTES = {}
    brush:cancel()
    check(#BananaRegrow.corners == 0 and #NOTES == 0, "BRUSH-014 and clears the area silently")
    """)


def test_left_button_text():
    lua = new_lua()
    lua.execute(TOOL + r"""
    eq(brush:getButtonPrimaryText(), TEXTS.bananaRegrow_brush_firstCorner, "BRUSH-020 no corner: first corner")
    click(-1, 599)
    eq(brush:getButtonPrimaryText(), TEXTS.bananaRegrow_brush_secondCorner, "BRUSH-020 one corner: second corner")
    click(14, 601)
    eq(brush:getButtonPrimaryText(), string.format(TEXTS.bananaRegrow_brush_harvestCut, 1, 4), "BRUSH-020 ripe plants: harvest and cut (ripe, total)")
    setPlant(G.sectionsByPlant[3], S.harvested)
    BananaRegrow.refreshPreview()
    eq(brush:getButtonPrimaryText(), string.format(TEXTS.bananaRegrow_brush_cut, 4), "BRUSH-020 only plants to cut back: cut (total)")
    for i = 1, 4 do setPlant(G.sectionsByPlant[i], S.cutDownFully) end
    BananaRegrow.refreshPreview()
    eq(brush:getButtonPrimaryText(), TEXTS.bananaRegrow_brush_newArea, "BRUSH-020 nothing to do: new area")
    """)


def test_right_button_text():
    lua = new_lua()
    lua.execute(TOOL + r"""
    moveCursor(900, 900); brush:update(300)
    eq(brush:getButtonSecondaryText(), nil, "BRUSH-021 no text with nothing marked and nothing under the cursor")
    moveCursor(3, 600); brush:update(300)
    eq(brush:getButtonSecondaryText(), string.format(TEXTS.bananaRegrow_brush_cutPlantation, 5), "BRUSH-021 a plantation under the cursor")
    brush:onButtonPrimary()
    eq(brush:getButtonSecondaryText(), TEXTS.bananaRegrow_brush_removeCorner, "BRUSH-021 while a corner is marked: remove corner")
    """)


def test_texts_refreshed():
    lua = new_lua()
    lua.execute(TOOL + r"""
    moveCursor(900, 900)
    brush:update(300)
    local d = brush.textDirty
    brush:update(300)
    eq(brush.textDirty, d, "BRUSH-022 nothing changed: no refresh")
    moveCursor(3, 600); brush:update(300)
    eq(brush.textDirty, d + 1, "BRUSH-022 the plantation under the cursor changed")
    brush:onButtonPrimary()
    eq(brush.textDirty, d + 2, "BRUSH-022 after a click")
    brush:update(300)
    eq(brush.textDirty, d + 3, "BRUSH-022 the number of corners changed")
    moveCursor(14, 601); brush:onButtonPrimary(); brush:update(300)
    d = brush.textDirty
    setPlant(G.sectionsByPlant[2], S.cutDownFully)
    BananaRegrow.refreshPreview()
    brush:update(300)
    eq(brush.textDirty, d + 1, "BRUSH-022 the plants a click works on changed")
    brush:onButtonSecondary()
    eq(brush.textDirty, d + 2, "BRUSH-022 after a right click")
    """)


def test_cursor_color():
    lua = new_lua()
    lua.execute(TOOL + r"""
    click(-1, 599)
    eq(CURSOR.color, GuiTopDownCursor.SHAPES_COLORS.SUCCESS, "BRUSH-023 one corner: success color")
    click(14, 601)
    brush:update(300)
    eq(CURSOR.color, GuiTopDownCursor.SHAPES_COLORS.SELECT, "BRUSH-023 two corners with plants to work on: select color")
    for i = 1, 4 do setPlant(G.sectionsByPlant[i], S.cutDownFully) end
    BananaRegrow.refreshPreview()
    brush:update(300)
    eq(CURSOR.color, GuiTopDownCursor.SHAPES_COLORS.SUCCESS, "BRUSH-023 nothing to work on: success color")
    """)


def test_cursor_message():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    BananaRegrow.notify("before the tool")
    g_time = 2000
    brush = ConstructionBrushBananaRegrow.new(nil, CURSOR)
    brush:activate()
    G = newDlcOrchard("G.xml", 1, 0, 600, 5, {S.harvested, S.harvested, S.harvestReady, S.withered, S.noFruits}, true)
    BananaRegrow.lastMessage = {text = "before the tool", isWarning = false, time = 1999}
    moveCursor(900, 900); brush:update(300); brush:draw()
    eq(CURSOR.message, TEXTS.bananaRegrow_brush_hint, "BRUSH-030 a message from before the tool was opened isn't shown; else the hint")
    moveCursor(3, 600); brush:update(300); brush:draw()
    eq(CURSOR.message, string.format(TEXTS.bananaRegrow_brush_hintPlantation, 5), "BRUSH-030 a plantation under the cursor: its hint")
    brush:onButtonPrimary(); brush:draw()
    eq(CURSOR.message, TEXTS.bananaRegrow_hud_oneCorner, "BRUSH-030 else the status line")
    BananaRegrow.notify("all good", false)
    brush:draw()
    check(CURSOR.message == "all good" and CURSOR.isError == false, "BRUSH-030 the latest message")
    BananaRegrow.notify("careful", true)
    brush:draw()
    check(CURSOR.message == "careful" and CURSOR.isError == true, "BRUSH-030 a warning as an error message")
    g_time = g_time + 3999
    brush:draw()
    eq(CURSOR.message, "careful", "BRUSH-030 for 4 seconds")
    g_time = g_time + 1
    brush:draw()
    check(CURSOR.message == TEXTS.bananaRegrow_hud_oneCorner and CURSOR.isError == false, "BRUSH-030 then the status line again")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
