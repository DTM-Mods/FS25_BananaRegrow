"""Shared stand-in for the game for the spec tests (tests/run_*_spec.py).

Every test gets a fresh Lua 5.1 state (lupa) with the engine stubs of run_stub.py, a few recorders on top (drawn
lines, rendered texts, stream writes, console commands, printed lines) and the mod's real scripts loaded in modDesc
order. A test is a Python function named test_*; its Lua checks raise on failure, and the check messages name the
requirement IDs of docs/specs they check.
"""
import re
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the repo

try:
    from lupa import lua51
except ImportError:  # lupa 1.x: its default runtime
    import lupa as lua51

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_stub  # noqa: E402

MOD_DIR = run_stub.MOD_DIR


def moddesc_scripts():
    """The extraSourceFiles of modDesc.xml, in their order"""
    root = ET.parse(MOD_DIR / "modDesc.xml").getroot()
    return [e.get("filename") for e in root.findall("./extraSourceFiles/sourceFile")]


def lua_source(rel):
    code = (MOD_DIR / rel).read_text(encoding="utf-8")
    # GIANTS Lua knows `continue`; plain Lua 5.1 doesn't (fs25_mod.py does the same in its Lua check)
    return re.sub(r"\bcontinue\b", "do end", code)


SETUP = r"""
LISTENERS = {}
function addModEventListener(l) LISTENERS[#LISTENERS + 1] = l; LISTENER = LISTENER or l end
CONSOLE, CONSOLE_DESC = {}, {}
function addConsoleCommand(name, desc, fn, target)
    CONSOLE_DESC[name] = desc
    CONSOLE[name] = function(...) return target[fn](target, ...) end
end
function removeConsoleCommand(name) CONSOLE[name] = nil; CONSOLE_DESC[name] = nil end
PRINTED = {}
print = function(s) PRINTED[#PRINTED + 1] = tostring(s) end
Utils.prependedFunction = function(oldFunc, newFunc) return function(...) newFunc(...); return oldFunc(...) end end

-- typed stream recorder: every write is also kept as {kind, value, bits}
WRITES = {}
local function q(id) STREAMS[id] = STREAMS[id] or {}; return STREAMS[id] end
function streamWriteUIntN(id, v, bits) WRITES[#WRITES + 1] = {"uint", v, bits}; table.insert(q(id), v) end
function streamReadUIntN(id, bits) return table.remove(q(id), 1) end
function streamWriteBool(id, v) WRITES[#WRITES + 1] = {"bool", v}; table.insert(q(id), v) end
function streamReadBool(id) return table.remove(q(id), 1) end
function streamWriteFloat32(id, v) WRITES[#WRITES + 1] = {"float", v}; table.insert(q(id), v) end
function streamReadFloat32(id) return table.remove(q(id), 1) end
function streamWriteString(id, v) WRITES[#WRITES + 1] = {"string", v}; table.insert(q(id), v) end
function streamReadString(id) return table.remove(q(id), 1) end
NetworkUtil.writeNodeObject = function(id, obj) WRITES[#WRITES + 1] = {"object", obj}; table.insert(q(id), OBJECT_IDS[obj]) end

-- draw recorders
LINES = {}
function drawDebugLine(x1, y1, z1, r1, g1, b1, x2, y2, z2, r2, g2, b2)
    DRAWN = DRAWN + 1
    LINES[#LINES + 1] = {x1 = x1, y1 = y1, z1 = z1, x2 = x2, y2 = y2, z2 = z2, r = r1, g = g1, b = b1}
end
TEXT_CALLS = {}
function renderText(x, y, size, t) RENDERED[#RENDERED + 1] = t; TEXT_CALLS[#TEXT_CALLS + 1] = {"render", x, y, size, t} end
function setTextColor(r, g, b, a) TEXT_CALLS[#TEXT_CALLS + 1] = {"color", r, g, b, a} end
function setTextAlignment(a) TEXT_CALLS[#TEXT_CALLS + 1] = {"align", a} end
function setTextBold(b) TEXT_CALLS[#TEXT_CALLS + 1] = {"bold", b} end

-- the in-game menu's bottom bar (BananaRegrowMenuSlots hooks it)
TabbedMenu = {assignMenuButtonInfo = function(self, info) self.assigned = info end}

function check(c, m) if not c then error("CHECK FAILED: " .. tostring(m), 2) end end
function eq(a, b, m)
    if a ~= b then error(string.format("CHECK FAILED: %s: got %s, want %s", tostring(m), tostring(a), tostring(b)), 2) end
end
function near(a, b, m, eps)
    if type(a) ~= "number" or math.abs(a - b) > (eps or 1e-6) then
        error(string.format("CHECK FAILED: %s: got %s, want %s", tostring(m), tostring(a), tostring(b)), 2)
    end
end
function printed(s) for _, l in ipairs(PRINTED) do if string.find(l, s, 1, true) then return l end end end
function logged(s) for _, l in ipairs(LOG) do if string.find(l, s, 1, true) then return l end end end
function noted(s) for _, l in ipairs(NOTES) do if l == s then return l end end end
function countKeys(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
function fmt(key, ...) return string.format(TEXTS[key], ...) end
function loadAll() for _, l in ipairs(LISTENERS) do if l.loadMap then l:loadMap("map") end end end
function frame(dt) for _, l in ipairs(LISTENERS) do if l.update then l:update(dt or 16) end end end
function setPlant(sections, state) for _, s in ipairs(sections) do PIXELS[sectionKey(s)] = {[state] = 20} end end
"""

# Machete, hands, washing stations: the Beans & Alpacas side of a harvest (as seen with brTrace in the game)
HARVEST_FIXTURES = r"""
BUNCHES, DELETED, CALLS = {}, 0, {}
function newKnife(player)
    local knife = {typeName = "pdlc_beansAndAlpacasPack.bananaKnife", isHeld = true}
    function knife:getCarryingPlayer() return player end
    function knife:getIsHeld() return self.isHeld end
    return knife
end
function newHands(player)
    local hands = {typeName = "hands", isHeld = false, spec_hands = {}}
    function hands:getCarryingPlayer() return player end
    function hands:getIsHeld() return self.isHeld end
    function hands:dropHeldItem(noEventSend) self.dropped = (self.dropped or 0) + 1; self.dropArg = noEventSend; self.spec_hands.heldItemNode = nil end
    return hands
end
-- the machete harvest: the plant under (x, z) turns "harvested", a bunch of `liters` appears in the hands
function setupHarvest(player, orchards, liters)
    KNIFE, HANDS = newKnife(player), newHands(player)
    local function hold(tool) KNIFE.isHeld = tool == KNIFE; HANDS.isHeld = tool == HANDS end
    HOLD = hold
    player.setCurrentHandTool = function(self, tool, noEventSend) EQUIP_ARGS = {tool, noEventSend}; hold(tool) end
    function KNIFE:executeHarvest(x, y, z, noEventSend)
        CALLS[#CALLS + 1] = {x = x, y = y, z = z, noEventSend = noEventSend, held = self.isHeld}
        for _, o in ipairs(orchards) do
            for _, sections in ipairs(o.sectionsByPlant) do
                local s = sections[1]
                if x >= s[1] and x <= s[1] + 3 and math.abs(z - (s[2] + 1)) < 0.01 then setPlant(sections, S.harvested) end
            end
        end
        local node = newNode(x, z)
        BUNCHES[node] = {fillLevel = liters or 25, fillType = 222, delete = function(b) DELETED = DELETED + 1; b.deleted = true end}
        HANDS.spec_hands.heldItemNode = node
        hold(HANDS)
    end
    g_currentMission.getNodeObject = function(_, node) return BUNCHES[node] end
    g_currentMission.handToolSystem = {handTools = {KNIFE, HANDS}}
end
function newStorage(capacity)
    local st = {fillLevels = {[222] = 0}, capacity = capacity, sets = {}}
    function st:getFillLevel(ft) return self.fillLevels[ft] or 0 end
    function st:getFreeCapacity(ft) return self.capacity - (self.fillLevels[ft] or 0) end
    function st:setFillLevel(level, ft) self.sets[#self.sets + 1] = {level, ft}; self.fillLevels[ft] = level end
    return st
end
function newStation(name, farmId, x, z, capacity)
    local st = {typeName = "pdlc_beansAndAlpacasPack.bananaWashingStation", ownerFarmId = farmId, rootNode = newNode(x, z)}
    st["spec_pdlc_beansAndAlpacasPack.bananaWashingStation"] = {storage = newStorage(capacity or 10000), bananaFillTypeIndex = 222}
    function st:getIsBananaWashingStation() return true end
    function st:getName() return name end
    function st:getOwnerFarmId() return self.ownerFarmId end
    return st
end
function storageOf(st) return st["spec_pdlc_beansAndAlpacasPack.bananaWashingStation"].storage end
function harvestFrames(n) for _ = 1, n do BananaRegrowHarvest:update(16) end end
"""


def new_lua(pre="", scripts=None, harvest=False):
    """A fresh game: stubs, `pre` (Lua run before the scripts), the mod's scripts in modDesc order"""
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.globals().TEXTS = lua.table_from(run_stub.load_texts())
    lua.globals().g_currentModDirectory = str(MOD_DIR).replace("\\", "/") + "/"
    lua.execute(run_stub.PRELUDE)
    lua.execute(SETUP)
    if harvest:
        lua.execute(HARVEST_FIXTURES)
    if pre:
        lua.execute(pre)
    for rel in (scripts if scripts is not None else moddesc_scripts()):
        lua.execute(lua_source(rel))
    if lua.eval("BananaRegrow") is not None:
        lua.execute(run_stub.NOTIFY_SPY)
    return lua


def run_tests(namespace):
    """Runs every test_* function of a module; returns the exit code"""
    tests = [(name, fn) for name, fn in namespace.items() if name.startswith("test_") and callable(fn)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Exception as e:  # a Lua error in the mod is a failed test too
            failed += 1
            print(f"FAIL  {name}: {e}")
            if "-v" in sys.argv:
                traceback.print_exc()
    print(f"{len(tests) - failed} of {len(tests)} passed")
    return 1 if failed else 0
