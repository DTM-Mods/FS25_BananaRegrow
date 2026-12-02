"""Spec tests: the banana states, the density map modifier and the text helper (docs/specs/states.md, STATE-).

Usage: python tests/run_states_spec.py [-v]
"""
import sys

sys.dont_write_bytecode = True
from spec_harness import new_lua, run_tests  # noqa: E402

# records what the density map modifier is asked to do
MODIFIER_SPY = r"""
NEW_ARGS, FILTERS, GETS, SETS, COORDS = {}, {}, 0, {}, {}
local realNew = DensityMapModifier.new
DensityMapModifier.new = function(mapId, first, num, terrain)
    NEW_ARGS[#NEW_ARGS + 1] = {mapId, first, num, terrain}
    return setmetatable({}, DensityMapModifier)
end
local realSetCoords = DensityMapModifier.setParallelogramWorldCoords
DensityMapModifier.setParallelogramWorldCoords = function(self, a, b, c, d, e, f, t)
    COORDS[#COORDS + 1] = {a, b, c, d, e, f, t}
    return realSetCoords(self, a, b, c, d, e, f, t)
end
local realParams = DensityMapFilter.setValueCompareParams
DensityMapFilter.setValueCompareParams = function(self, mode, a, b)
    FILTERS[#FILTERS + 1] = {mode, a, b}
    return realParams(self, mode, a, b)
end
local realGet = DensityMapModifier.executeGet
DensityMapModifier.executeGet = function(self, filter) GETS = GETS + 1; return realGet(self, filter) end
local realSet = DensityMapModifier.executeSet
DensityMapModifier.executeSet = function(self, value, filter)
    SETS[#SETS + 1] = {value, filter.mode, filter.a, filter.b}
    realSet(self, value, filter)
    return 0, 999, 999          -- whatever the engine returns, it is no pixel count the mod may use
end
"""


def test_fruit_type_missing():
    lua = new_lua()
    lua.execute(r"""
    g_fruitTypeManager.getFruitTypeByName = function() return nil end
    loadAll()
    LOG = {}
    check(BananaRegrow.resolveStates() == nil, "STATE-001 without the BANANA fruit type the states stay unresolved")
    check(logged("W [BananaRegrow] fruit type BANANA not found, the mod stays idle"),
        "STATE-001 the log warns that the fruit type BANANA is missing")
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    BananaRegrow.addCorner(-1, 100, -2); BananaRegrow.addCorner(10, 100, 2)
    eq(BananaRegrow.preview.numNeedCut, 0, "STATE-001 without the fruit type nothing is counted")
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_RECT, rect = {-5, -5, 50, 5}, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], S.harvested, "STATE-001 without the fruit type nothing is cut")
    """)


def test_state_names_to_index():
    lua = new_lua()
    lua.execute(r"""
    local byFunction = {getGrowthStateByName = function(self, name) if name == "harvested" then return 13 end end}
    eq(BananaRegrow.getStateIndex(byFunction, "harvested"), 13, "STATE-002 the fruit type's getGrowthStateByName gives the index")
    local byUpper = {nameToGrowthState = {HARVESTED = 4}, getGrowthStateByName = function() return "no number" end}
    eq(BananaRegrow.getStateIndex(byUpper, "harvested"), 4,
        "STATE-002 else nameToGrowthState with the name in capitals gives it")
    local byList = {growthStateToName = {"a", "harvested", "c"}, nameToGrowthState = {}}
    eq(BananaRegrow.getStateIndex(byList, "harvested"), 2, "STATE-002 else a search of growthStateToName gives it")
    check(BananaRegrow.getStateIndex(byList, "cutDownFully") == nil, "STATE-002 a name none of them knows has no index")
    """)


def test_target_cut_and_kept_states():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local st = BananaRegrow.resolveStates()
    eq(st.target, S.cutDownFully, "STATE-003 the target state is cutDownFully")
    local cut = {}
    for _, i in ipairs(st.cut) do cut[i] = true end
    check(cut[S.harvested] and cut[S.cutDownHalf] and cut[S.withered] and #st.cut == 3,
        "STATE-003 the states cut back are harvested, cutDownHalf and withered")
    eq(#st.cutRanges, 1, "STATE-008 harvested, cutDownHalf and withered (12-14) are one range")
    check(st.cutRanges[1][1] == 12 and st.cutRanges[1][2] == 14, "STATE-008 the range is 12 to 14")
    for _, i in ipairs(st.all) do
        check(i ~= S.regrowSmall and i ~= S.regrowMiddle and i ~= S.regrowMiddle2,
            "STATE-003 the regrowing states are never among the states cut, not even in cut-all mode")
    end
    -- a plant in each regrowing state stays as it is, also in cut-all mode
    local R = newOrchard("R.xml", 1, 0, 0, 3, {S.regrowSmall, S.regrowMiddle, S.regrowMiddle2})
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = R, farmId = 1, cutAll = true}, nil)
    check(plantStates(R, 1)[1] == S.regrowSmall and plantStates(R, 2)[1] == S.regrowMiddle
        and plantStates(R, 3)[1] == S.regrowMiddle2, "STATE-003 regrowing plants are never changed")
    """)


def test_number_of_states():
    lua = new_lua()
    lua.execute(r"""
    BANANA.numFoliageStates = nil
    loadAll()
    eq(BananaRegrow.resolveStates().numStates, 15, "STATE-004 without numFoliageStates the length of growthStateToName counts")
    """)
    lua = new_lua()
    lua.execute(r"""
    BANANA.numFoliageStates = 0
    loadAll()
    eq(BananaRegrow.resolveStates().numStates, 15, "STATE-004 a numFoliageStates of 0 isn't used")
    """)
    lua = new_lua()
    lua.execute(r"""
    BANANA.numFoliageStates = 20
    loadAll()
    eq(BananaRegrow.resolveStates().numStates, 20, "STATE-004 the fruit type's numFoliageStates is the number of states")
    """)


def test_unresolved_states():
    cases = {
        "no target": "BANANA.nameToGrowthState.CUTDOWNFULLY = nil; BANANA.growthStateToName[15] = 'x'",
        "no cut state": "for _, n in ipairs({'HARVESTED', 'CUTDOWNHALF', 'WITHERED'}) do BANANA.nameToGrowthState[n] = nil end"
                        "; BANANA.growthStateToName[12] = 'a'; BANANA.growthStateToName[13] = 'b'; BANANA.growthStateToName[14] = 'c'",
        "no states": "BANANA.numFoliageStates = nil; BANANA.growthStateToName = nil",
        "no density map": "BANANA.terrainDataPlaneId = nil",
    }
    for name, pre in cases.items():
        lua = new_lua(pre)
        lua.execute(r"""
        local name = ...
        loadAll()
        LOG = {}
        check(BananaRegrow.resolveStates() == nil, "STATE-005 unresolved with " .. name)
        local line = logged("W [BananaRegrow] banana growth states not resolved")
        check(line and string.find(line, "The mod stays idle.", 1, true), "STATE-005 the log warns with " .. name)
        NOTES = {}
        BananaRegrow.requestCut(0, 0)
        eq(NOTES[1], TEXTS.bananaRegrow_notReady, "CUT-001 with " .. name .. " cutting back only shows bananaRegrow_notReady")
        """.replace("local name = ...", f"local name = {name!r}"))


def test_some_cut_states_missing():
    lua = new_lua(r"""
    BANANA.nameToGrowthState.WITHERED = nil
    BANANA.growthStateToName[12] = "dry"
    """)
    lua.execute(r"""
    loadAll()
    LOG = {}
    local st = BananaRegrow.resolveStates()
    check(st ~= nil, "STATE-006 with some cut states found the states resolve")
    check(logged("W [BananaRegrow] state(s) withered not found in the banana fruit type, cutting only 2 state(s)"),
        "STATE-006 the log warns which cut states are missing")
    local A = newOrchard("A.xml", 1, 0, 0, 2, {12, S.harvested})
    BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
    eq(plantStates(A, 1)[1], 12, "STATE-006 the missing state isn't cut")
    eq(plantStates(A, 2)[1], S.cutDownFully, "STATE-006 the found states are cut")
    """)


def test_cut_all_states():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local st = BananaRegrow.resolveStates()
    local all = {}
    for _, i in ipairs(st.all) do all[i] = true end
    for i = 1, 15 do
        local want = i ~= S.cutDownFully and i ~= S.regrowSmall and i ~= S.regrowMiddle and i ~= S.regrowMiddle2
        eq(all[i] == true, want, "STATE-007 cut-all state " .. i)
    end
    check(BananaRegrow.getStateRanges() == st.cutRanges, "STATE-007 normally the cut states are used")
    BananaRegrow.cutAll = true
    check(BananaRegrow.getStateRanges() == st.allRanges, "STATE-007 in cut-all mode the cut-all states are used")
    eq(#st.allRanges, 1, "STATE-008 4 to 14 is one range")
    """)


def test_ranges_and_filters():
    # harvested 3, cutDownHalf 4, withered 9: two ranges; one EQUAL filter, one BETWEEN filter
    lua = new_lua(r"""
    BANANA.nameToGrowthState = {CUTDOWNFULLY = 15, HARVESTED = 4, CUTDOWNHALF = 3, WITHERED = 9}
    BANANA.getGrowthStateByName = nil
    """ + MODIFIER_SPY)
    lua.execute(r"""
    loadAll()
    local st = BananaRegrow.resolveStates()
    eq(#st.cutRanges, 2, "STATE-008 3, 4 and 9 make two ranges")
    check(st.cutRanges[1][1] == 3 and st.cutRanges[1][2] == 4 and st.cutRanges[2][1] == 9 and st.cutRanges[2][2] == 9,
        "STATE-008 the ranges are 3-4 and 9-9")
    BananaRegrow.applyRanges({0, 0, 0, 1, 1, 0}, st.cutRanges, nil)
    eq(FILTERS[1][1], DensityValueCompareType.BETWEEN, "STATE-008 a longer range uses a BETWEEN filter")
    check(FILTERS[1][2] == 3 and FILTERS[1][3] == 4, "STATE-008 BETWEEN 3 and 4")
    eq(FILTERS[2][1], DensityValueCompareType.EQUAL, "STATE-008 a range of one state uses an EQUAL filter")
    eq(FILTERS[2][2], 9, "STATE-008 EQUAL 9")
    """)
    lua = new_lua(r"""
    BANANA.nameToGrowthState = {CUTDOWNFULLY = 15, HARVESTED = 4, CUTDOWNHALF = 4, WITHERED = 5}
    BANANA.getGrowthStateByName = nil
    """)
    lua.execute(r"""
    loadAll()
    local st = BananaRegrow.resolveStates()
    eq(#st.cutRanges, 1, "STATE-008 a repeated index counts once")
    check(st.cutRanges[1][1] == 4 and st.cutRanges[1][2] == 5, "STATE-008 4, 4, 5 is the range 4-5")
    """)


def test_states_kept_until_map_left():
    lua = new_lua()
    lua.execute(r"""
    loadAll()
    local first = BananaRegrow.resolveStates()
    BANANA.numFoliageStates = 20
    check(BananaRegrow.resolveStates() == first, "STATE-009 the resolved states are kept")
    LISTENER:deleteMap()
    check(BananaRegrow.states == nil, "STATE-009 leaving the map drops them")
    loadAll()
    check(BananaRegrow.states == nil, "STATE-009 loading a map starts unresolved")
    local second = BananaRegrow.resolveStates()
    check(second ~= first and second.numStates == 20, "STATE-009 after a map load they are resolved again")
    BANANA.numFoliageStates = 15
    CONSOLE.brInfo()
    check(BananaRegrow.states ~= second and BananaRegrow.states.numStates == 15, "STATE-009 brInfo resolves them again")
    """)


def test_modifier_creation():
    lua = new_lua(MODIFIER_SPY)
    lua.execute(r"""
    loadAll()
    local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
    BananaRegrow.addCorner(-1, 100, -2); BananaRegrow.addCorner(10, 100, 2)
    BananaRegrow.refreshPreview()
    eq(#NEW_ARGS, 1, "STATE-010 the modifier is created once per map")
    check(NEW_ARGS[1][1] == 42 and NEW_ARGS[1][2] == 0 and NEW_ARGS[1][3] == 4 and NEW_ARGS[1][4] == 1,
        "STATE-010 on the fruit type's density map, its channels and g_terrainNode")
    LISTENER:deleteMap(); loadAll()
    BANANA.startStateChannel, BANANA.numStateChannels, BANANA.terrainDataPlaneId = nil, nil, 77
    g_terrainNode = nil
    g_currentMission.terrainRootNode = 5
    BananaRegrow.getModifier()
    eq(#NEW_ARGS, 2, "STATE-010 a new map gets a new modifier")
    check(NEW_ARGS[2][1] == 77 and NEW_ARGS[2][2] == 0 and NEW_ARGS[2][3] == 4 and NEW_ARGS[2][4] == 5,
        "STATE-010 first channel 0 and 4 channels when not given, the mission's terrainRootNode without g_terrainNode")
    """)


def test_modifier_refused():
    cases = {
        "map 0": ("BANANA.terrainDataPlaneId = 0", "no usable banana density map"),
        "map no number": ("BANANA.terrainDataPlaneId = 'x'", "no usable banana density map"),
        "0 channels": ("BANANA.numStateChannels = 0", "no usable banana density map"),
        "no terrain": ("g_terrainNode = nil; g_currentMission.terrainRootNode = nil", None),
        "modifier refused": ("DensityMapModifier.new = function() return nil end",
                             "DensityMapModifier for the banana layer could not be created"),
        "filter refused": ("DensityMapFilter.new = function() return nil end", "DensityMapFilter could not be created"),
    }
    for name, (pre, warning) in cases.items():
        lua = new_lua(MODIFIER_SPY + pre)
        lua.execute(r"""
        local name, warning = %r, %s
        loadAll()
        LOG = {}
        local A = newOrchard("A.xml", 1, 0, 0, 2, {S.harvested, S.harvested})
        check(BananaRegrow.getModifier() == nil, "STATE-011 no modifier with " .. name)
        if warning ~= nil then
            check(logged("W [BananaRegrow] " .. warning), "STATE-011 the log warns with " .. name)
        else
            for _, l in ipairs(LOG) do check(string.sub(l, 1, 1) ~= "W", "STATE-011 a missing terrain gives no warning: " .. l) end
        end
        eq(BananaRegrow.applyRanges(A.spec_vine.nodes[A.nodes[1]].sections[1], {{1, 15}}, nil), 0,
            "STATE-011 counts are 0 with " .. name)
        BananaRegrow.serverCut({mode = BananaRegrowCutEvent.MODE_ORCHARD, placeable = A, farmId = 1}, nil)
        eq(plantStates(A, 1)[1], S.harvested, "STATE-011 nothing is cut with " .. name)
        """ % (name, "nil" if warning is None else repr(warning)))
    # the refusal is kept until the next map load
    lua = new_lua("local realNew = DensityMapModifier.new; DensityMapModifier.new = function() return nil end; REAL_NEW = realNew")
    lua.execute(r"""
    loadAll()
    check(BananaRegrow.getModifier() == nil, "STATE-011 the engine refuses the modifier")
    DensityMapModifier.new = REAL_NEW
    check(BananaRegrow.getModifier() == nil, "STATE-011 the refusal is kept")
    LISTENER:deleteMap(); loadAll()
    check(BananaRegrow.getModifier() ~= nil, "STATE-011 the next map load tries again")
    """)


def test_apply_ranges():
    lua = new_lua(MODIFIER_SPY)
    lua.execute(r"""
    loadAll()
    local section = {1, 2, 1, 4, 3, 2}
    PIXELS[sectionKey(section)] = {[S.harvested] = 5, [S.withered] = 7, [S.noFruits] = 11}
    local counted = BananaRegrow.applyRanges(section, {{S.withered, S.withered}, {S.harvested, S.harvested}, {S.greenBig, S.greenBig}}, nil)
    check(COORDS[1][1] == 1 and COORDS[1][2] == 2 and COORDS[1][3] == 1 and COORDS[1][4] == 4 and COORDS[1][5] == 3
        and COORDS[1][6] == 2 and COORDS[1][7] == DensityCoordType.POINT_POINT_POINT,
        "STATE-012 the area is set as a parallelogram of three points")
    eq(GETS, 3, "STATE-012 each state range is counted with executeGet")
    eq(counted, 12, "STATE-012 the result is the sum of the matching pixels")
    eq(#SETS, 0, "STATE-012 without a target state nothing is set")
    counted = BananaRegrow.applyRanges(section, {{S.withered, S.harvested}, {S.greenBig, S.greenBig}}, S.cutDownFully)
    eq(counted, 12, "STATE-012 with a target the pixels counted before setting are the result (executeSet's return isn't used)")
    eq(#SETS, 1, "STATE-012 executeSet only for a range with matching pixels")
    check(SETS[1][1] == S.cutDownFully and SETS[1][3] == S.withered and SETS[1][4] == S.harvested,
        "STATE-012 executeSet sets the matching pixels to the target")
    eq(PIXELS[sectionKey(section)][S.cutDownFully], 12, "STATE-012 the pixels are now in the target state")
    """)


def test_format_helper():
    lua = new_lua()
    lua.execute(r"""
    local f = BananaRegrow.format
    eq(f("%s and %s", nil, {}) ~= nil, true, "STATE-020 %s takes any value")
    eq(f("a %s b", nil), "a nil b", "STATE-020 %s writes nil as text")
    eq(f("%d plants", "many"), "many plants", "STATE-020 a number format given text writes it as text")
    eq(f("%d plants", 7.9), "7 plants", "STATE-020 %d cuts a fraction toward zero")
    eq(f("%d plants", -7.9), "-7 plants", "STATE-020 %d cuts toward zero for negative numbers too")
    eq(f("%.1f l", 2.25), "2.2 l", "STATE-020 float formats keep their precision")
    eq(f("%d of %d", 3), "3 of %d", "STATE-020 a format without a value stays as written")
    eq(f("100%% ripe %d", 1), "100% ripe 1", "STATE-020 %% gives %")
    eq(f(42), "42", "STATE-020 a format that isn't text is written as text")
    eq(f("%5.2f|%-3d|", "3.14159", 4), " 3.14|4  |", "STATE-020 flags and widths are kept")
    """)


def test_text_helper():
    lua = new_lua()
    lua.execute(r"""
    eq(BananaRegrow.text("bananaRegrow_result_cut"), TEXTS.bananaRegrow_result_cut,
        "STATE-021 a text without values is the l10n text as it is")
    eq(BananaRegrow.text("bananaRegrow_result_cut", 5), string.format(TEXTS.bananaRegrow_result_cut, 5),
        "STATE-021 a text with values is the l10n text formatted with them")
    eq(BananaRegrow.text("bananaRegrow_result_cut", "x"), (string.gsub(TEXTS.bananaRegrow_result_cut, "%%d", "x")),
        "STATE-021 formatted with the safe helper (STATE-020)")
    """)


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
