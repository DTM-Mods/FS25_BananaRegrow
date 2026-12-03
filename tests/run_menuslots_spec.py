"""Spec tests: extra bottom-bar button slots in the menus (docs/specs/menuslots.md, SLOT-).

Uses the fake TabbedMenu of run_menuslots_stub.py (6 slots, the FS25 slot-filling loop).

Usage: python tests/run_menuslots_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import MOD_DIR, lua51, run_tests  # noqa: E402
import run_menuslots_stub  # noqa: E402

SCRIPT = (MOD_DIR / "scripts" / "BananaRegrowMenuSlots.lua").read_text(encoding="utf-8")


def new_lua(pre=""):
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(run_menuslots_stub.SCENARIO)
    lua.execute(r"""
    function check(c, m) if not c then error("CHECK FAILED: " .. tostring(m), 2) end end
    function eq(a, b, m) if a ~= b then error(string.format("CHECK FAILED: %s: got %s, want %s", m, tostring(a), tostring(b)), 2) end end
    function infoCount(s) local n = 0 for _, l in ipairs(INFO) do if string.find(l, s, 1, true) then n = n + 1 end end return n end
    """)
    if pre:
        lua.execute(pre)
    lua.execute(SCRIPT)
    return lua


def test_slots_added():
    lua = new_lua()
    lua.execute(r"""
    local menu = newMenu()
    menu:assignMenuButtonInfo(buttons(7))
    eq(#menu.menuButton, 7, "SLOT-001 a menu with more buttons than slots gets one slot per button")
    check(menu.menuButton[7].cloned and menu.buttonsPanel.children[7] == menu.menuButton[7], "SLOT-001 a copy of the last slot, in the buttons panel")
    local s = shown(menu)
    check(#s == 7 and s[7] == "Manage workers", "SLOT-001 before the buttons are assigned, so every button shows")
    eq(LAYOUTS, 1, "SLOT-001 the panel's layout is refreshed once")
    local big = newMenu()
    big:assignMenuButtonInfo(buttons(15))
    eq(#big.menuButton, 10, "SLOT-001 up to 10 slots in all")
    eq(LAYOUTS, 2, "SLOT-001 once per menu that got slots")
    -- without a buttons panel the last slot's parent gets the copies
    local parent = Element.new(nil)
    local menu2 = setmetatable({menuButton = {Element.new(parent), Element.new(parent)}}, {__index = TabbedMenu})
    menu2:assignMenuButtonInfo(buttons(3))
    check(#menu2.menuButton == 3 and parent.children[3] == menu2.menuButton[3], "SLOT-001 else in the last slot's parent")
    -- with a buttons panel the copies go there, also when the last slot sits somewhere else
    local other = Element.new(nil)
    local menu3 = setmetatable({buttonsPanel = Element.new(nil), menuButton = {Element.new(other)}}, {__index = TabbedMenu})
    menu3:assignMenuButtonInfo(buttons(2))
    check(menu3.buttonsPanel.children[1] == menu3.menuButton[2] and #other.children == 1,
        "SLOT-001 the buttons panel comes before the last slot's parent")
    """)


def test_left_as_it_is():
    lua = new_lua()
    lua.execute(r"""
    local menu = newMenu()
    menu:assignMenuButtonInfo(buttons(5))
    check(#menu.menuButton == 6 and LAYOUTS == 0, "SLOT-002 a menu with enough slots is left as it is")
    local empty = setmetatable({menuButton = {}, buttonsPanel = Element.new(nil)}, {__index = TabbedMenu})
    empty:assignMenuButtonInfo(buttons(7))
    eq(#empty.menuButton, 0, "SLOT-002 a menu without slots too")
    local orphan = setmetatable({menuButton = {{setVisible = function() end, setText = function() end, clone = function() return {} end}}},
        {__index = TabbedMenu})
    orphan:assignMenuButtonInfo(buttons(3))
    eq(#orphan.menuButton, 1, "SLOT-002 a menu without a panel")
    local noClone = newMenu()
    noClone.menuButton[6].clone = false
    noClone:assignMenuButtonInfo(buttons(8))
    eq(#noClone.menuButton, 6, "SLOT-002 a menu without a way to copy a slot")
    menu:assignMenuButtonInfo(buttons(8))
    eq(#menu.menuButton, 8, "SLOT-002 slots are added")
    menu:assignMenuButtonInfo(buttons(3))
    eq(#menu.menuButton, 8, "SLOT-002 the slots once added stay")
    check(#shown(menu) == 3 and not menu.menuButton[8].visible, "SLOT-002 a later page with fewer buttons hides the spare ones")
    """)


def test_log_once():
    lua = new_lua()
    lua.execute(r"""
    newMenu():assignMenuButtonInfo(buttons(7))
    newMenu():assignMenuButtonInfo(buttons(7))
    eq(infoCount("menu slots: 7 buttons for 6 slots, added 1 (now 7)"), 1, "SLOT-003 slots added: noted once")
    newMenu():assignMenuButtonInfo(buttons(8))
    eq(infoCount("added 2 (now 8)"), 1, "SLOT-003 once per number of slots reached")
    newMenu():assignMenuButtonInfo(buttons(12)); newMenu():assignMenuButtonInfo(buttons(13))
    eq(infoCount("buttons, only 10 shown (limit 10)"), 1, "SLOT-003 more buttons than the limit: once")
    local a, b = newMenu(), newMenu()
    a.menuButton[6].clone = false; b.menuButton[6].clone = false
    a:assignMenuButtonInfo(buttons(7)); b:assignMenuButtonInfo(buttons(9))
    eq(infoCount("cannot add slots (no button panel or clone)"), 1, "SLOT-003 slots that can't be added: once")
    local c = newMenu()
    c.menuButton[6].clone = function() return nil end
    c:assignMenuButtonInfo(buttons(7)); newMenu().menuButton[6].clone = false
    eq(infoCount("cloning a button slot gave no element"), 1, "SLOT-003 a copy that fails: noted")
    """)


def test_no_assign_function():
    lua = new_lua("TabbedMenu = {}")
    lua.execute(r"""
    eq(infoCount("WARNING [BananaRegrow] TabbedMenu.assignMenuButtonInfo not found, menus keep their button slots"), 1,
        "SLOT-004 a game without TabbedMenu.assignMenuButtonInfo gets a warning")
    eq(TabbedMenu.assignMenuButtonInfo, nil, "SLOT-004 and nothing is hooked")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
