"""Spec tests: the mod package, the store item, the texts and what the docs state (docs/specs/package.md, PKG-).

Usage: python tests/run_package_spec.py [-v]
"""
import fnmatch
import re
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from spec_harness import MOD_DIR, lua51, new_lua, run_tests  # noqa: E402

MODDESC = ET.parse(MOD_DIR / "modDesc.xml").getroot()
STORE = ET.parse(MOD_DIR / "bananaRegrowTool.xml").getroot()
README = (MOD_DIR / "README.md").read_text(encoding="utf-8")
DESC_EN = MODDESC.find("./description/en").text


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def test_moddesc_basics():
    check(MODDESC.get("descVersion") == "116", "PKG-001 descVersion 116")
    check(MODDESC.findtext("author") == "DTM Mods, Fennell", "PKG-001 the author")
    check(MODDESC.findtext("./title/en") == "Banana Regrow", "PKG-001 the English title")
    check(MODDESC.findtext("iconFilename") == "icon_bananaRegrow.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer supported")
    deps = [d.text for d in MODDESC.findall("./dependencies/dependency")]
    check(deps == ["pdlc_beansAndAlpacasPack"], f"PKG-002 the dependency on the Beans & Alpacas Pack: {deps}")


def test_texts_and_scripts():
    check(MODDESC.find("l10n").get("filenamePrefix") == "translations/translation", "PKG-003 the l10n prefix")
    for lang in ("en", "de"):
        check((MOD_DIR / f"translations/translation_{lang}.xml").is_file(), f"PKG-003 translation_{lang}.xml exists")
    scripts = [e.get("filename") for e in MODDESC.findall("./extraSourceFiles/sourceFile")]
    want = ["scripts/events/BananaRegrowCutEvent.lua", "scripts/events/BananaRegrowResultEvent.lua",
            "scripts/events/BananaRegrowResearchEvent.lua", "scripts/BananaRegrow.lua", "scripts/BananaRegrowProbe.lua",
            "scripts/BananaRegrowHarvest.lua", "scripts/BananaRegrowMenuSlots.lua"]
    check(scripts == want, f"PKG-004 the scripts load in this order: {scripts}")
    check("scripts/ConstructionBrushBananaRegrow.lua" not in scripts, "PKG-004 the construction tool's script isn't listed")


def test_actions_and_bindings():
    actions = {a.get("name"): a for a in MODDESC.findall("./actions/action")}
    check(sorted(actions) == ["BANANAREGROW_CLEAR", "BANANAREGROW_CUT", "BANANAREGROW_MARK"], f"PKG-005 three actions: {sorted(actions)}")
    for name, a in actions.items():
        check(a.get("axisType") == "HALF" and a.get("category") == "ONFOOT", f"PKG-005 {name} is HALF in ONFOOT")
    want = {"BANANAREGROW_MARK": "KEY_lalt KEY_k", "BANANAREGROW_CUT": "KEY_lalt KEY_l", "BANANAREGROW_CLEAR": "KEY_lalt KEY_j"}
    for ab in MODDESC.findall("./inputBinding/actionBinding"):
        bindings = ab.findall("binding")
        check(len(bindings) == 1, f"PKG-005 {ab.get('action')} has one default")
        check(bindings[0].get("device") == "KB_MOUSE_DEFAULT", f"PKG-005 {ab.get('action')}: a keyboard default, no controller default")
        check(bindings[0].get("input") == want[ab.get("action")], f"PKG-005 {ab.get('action')} is {want[ab.get('action')]}")
    check(len(MODDESC.findall("./inputBinding/actionBinding")) == 3, "PKG-005 one binding block per action")


def test_construction_tab():
    tab = MODDESC.find("./constructionCategories/tab")
    check(tab.get("categoryName") == "landscaping" and tab.get("name") == "bananaRegrow", "PKG-006 the tab bananaRegrow under landscaping")
    check(tab.get("title") == "$l10n_construction_tab_bananaRegrow", "PKG-006 titled by construction_tab_bananaRegrow")
    check(tab.get("iconFilename") == "store_bananaRegrow.dds", "PKG-006 shown with store_bananaRegrow.dds")


def test_named_files_ship():
    ignored = [l.strip() for l in (MOD_DIR / ".modignore").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    names = [MODDESC.findtext("iconFilename"), MODDESC.find("./constructionCategories/tab").get("iconFilename"),
             STORE.findtext("./storeData/image"), "scripts/ConstructionBrushBananaRegrow.lua"]
    names += [e.get("xmlFilename") for e in MODDESC.findall("./storeItems/storeItem")]
    names += [e.get("filename") for e in MODDESC.findall("./extraSourceFiles/sourceFile")]
    for name in names:
        check((MOD_DIR / name).is_file(), f"PKG-007 {name} exists")
        check(not any(fnmatch.fnmatch(name, pat) for pat in ignored), f"PKG-007 {name} isn't left out of the zip")


def test_lua_parses():
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    parse = lua.eval("function(code, name) local f, err = loadstring(code, name); return f ~= nil, tostring(err) end")
    scripts = sorted((MOD_DIR / "scripts").rglob("*.lua"))
    check(len(scripts) == 8, f"PKG-008 eight shipped scripts: {len(scripts)}")
    for path in scripts:
        code = path.read_text(encoding="utf-8")
        ok, err = parse(code, path.name)
        check(ok, f"PKG-008 {path.name} parses as Lua 5.1: {err}")
        no_comments = re.sub(r"--\[\[.*?\]\]", "", code, flags=re.S)
        no_comments = re.sub(r"--[^\n]*", "", no_comments)
        check(not re.search(r"\bx?pcall\b", no_comments), f"PKG-008 {path.name} uses no pcall or xpcall")


def test_store_item():
    sd = STORE.find("storeData")
    check(STORE.get("type") == "simplePlaceable", "PKG-010 a simplePlaceable")
    check(sd.findtext("name") == "$l10n_shopItem_bananaRegrowTool", "PKG-010 named by shopItem_bananaRegrowTool")
    check([f.text for f in sd.findall("./functions/function")] == ["$l10n_function_bananaRegrowTool"], "PKG-010 the function text")
    check(sd.findtext("image") == "store_bananaRegrow.dds", "PKG-010 the image")
    check(sd.findtext("brand") == "NONE" and sd.findtext("category") == "placeableMisc", "PKG-010 brand NONE, category placeableMisc")
    check(sd.findtext("lifetime") == "1000", "PKG-010 lifetime 1000")
    check(sd.findtext("canBeSold") == "false" and sd.findtext("showInStore") == "true", "PKG-010 can't be sold, shown in the store")
    check(sd.findtext("price") == "0" and sd.findtext("dailyUpkeep") == "0", "PKG-011 price 0, daily upkeep 0")
    check("Price: $0" in DESC_EN and "Monthly upkeep: none" in DESC_EN, "PKG-011 as the modDesc description says")
    brush = sd.find("brush")
    check(brush.findtext("type") == "FS25_BananaRegrow.bananaRegrow", "PKG-012 the brush FS25_BananaRegrow.bananaRegrow")
    check(brush.findtext("category") == "landscaping" and brush.findtext("tab") == "bananaRegrow", "PKG-012 in landscaping, tab bananaRegrow")
    base = STORE.find("base")
    check(base.findtext("filename") == "$data/shared/assets/constructionCursorSimple.i3d", "PKG-013 the base is constructionCursorSimple.i3d")
    check(base.findtext("canBeRenamed") == "false" and base.findtext("boughtWithFarmland") == "false", "PKG-013 can't be renamed, not bought with farmland")
    placement = STORE.find("placement")
    check(placement.get("useRandomYRotation") == "false" and placement.get("useManualYRotation") == "false", "PKG-013 no random, no manual rotation")


def test_brush_type_matches_store_item():
    lua = new_lua()
    name = lua.eval("g_currentModName") + "." + next(iter(lua.eval("BRUSH_TYPES").keys()))
    check(name == STORE.findtext("./storeData/brush/type"), f"PKG-012 the registered brush type is the store item's brush: {name}")


def test_texts():
    def keys(path):
        return re.findall(r'<text name="([^"]+)"', path.read_text(encoding="utf-8"))
    en = keys(MOD_DIR / "translations/translation_en.xml")
    de = keys(MOD_DIR / "translations/translation_de.xml")
    check(len(en) == len(set(en)) and len(de) == len(set(de)), "PKG-020 no key twice")
    check(set(en) == set(de), f"PKG-020 English and German have the same keys: {set(en) ^ set(de)}")
    lua = "".join(p.read_text(encoding="utf-8") for p in (MOD_DIR / "scripts").rglob("*.lua"))
    xml = (MOD_DIR / "modDesc.xml").read_text(encoding="utf-8") + (MOD_DIR / "bananaRegrowTool.xml").read_text(encoding="utf-8")
    used = set(re.findall(r'"(bananaRegrow_\w+)"', lua)) | set(re.findall(r"\$l10n_(\w+)", xml))
    used |= {"input_" + a for a in re.findall(r'<action name="(\w+)"', xml)}
    check(len(used) >= 30, f"PKG-020 the keys in use are found ({len(used)})")
    check(not (used - set(en)), f"PKG-020 every key in use exists in English: {used - set(en)}")
    check(not (used - set(de)), f"PKG-020 every key in use exists in German: {used - set(de)}")


def test_docs_hotkeys():
    bindings = {ab.get("action"): ab.find("binding").get("input") for ab in MODDESC.findall("./inputBinding/actionBinding")}
    verbs = {"mark": "BANANAREGROW_MARK", "cut": "BANANAREGROW_CUT", "harvest": "BANANAREGROW_CUT", "clear": "BANANAREGROW_CLEAR"}
    desc = dict((verbs[v.lower().rstrip("s")], k.lower()) for k, v in re.findall(r"Left Alt \+ (\w) (marks|cuts|clears)", DESC_EN))
    rows = dict((verbs[v.lower().rstrip("s")], k.lower()) for k, v in re.findall(r"\| On foot \| Left Alt \+ (\w) \| (\w+)", README))
    for source, found in (("modDesc description", desc), ("README", rows)):
        check(len(found) == 3, f"PKG-030 the {source} names three hotkeys: {found}")
        for action, key in found.items():
            check(bindings[action] == f"KEY_lalt KEY_{key}", f"PKG-030 the {source}'s Left Alt + {key.upper()} is the binding of {action}")


def test_docs_numbers():
    lua = new_lua()
    lua.execute("loadAll()")
    harvest_default = int(re.search(r"`brHarvest \[radius\\\|all\]` \| [^|]*default (\d+) m", README).group(1))
    check(harvest_default == lua.eval("BananaRegrowHarvest.DEFAULT_RADIUS"), f"PKG-031 brHarvest's default {harvest_default} m is the code's")
    collect_default = int(re.search(r"`brCollect \[radius\]` \| [^|]*default (\d+) m", README).group(1))
    lua.execute(r"""
    SENT = {}
    g_server = nil
    g_client = {getServerConnection = function() return {sendEvent = function(_, e) SENT[#SENT + 1] = e end} end}
    CONSOLE.brCollect()
    g_server = {}
    PRINTED = {}
    BananaRegrowProbe.serverAction(BananaRegrowResearchEvent.ACTION_COLLECT, {x = 0, z = 0}, nil)
    """)
    check(lua.eval("SENT[1].data.radius") == collect_default, f"PKG-031 brCollect's default {collect_default} m is the code's (client)")
    check(lua.eval("printed('within %d m')" % collect_default) is not None, f"PKG-031 and the server's default {collect_default} m")
    height = float(re.search(r"plant \+ ([\d.]+) m", README).group(1))
    check(height == lua.eval("BananaRegrowHarvest.BUNCH_HEIGHT"), f"PKG-031 the README's plant + {height} m is the height the machete aims at")


def test_docs_commands():
    lua = new_lua()
    lua.execute("loadAll()")
    named = set(re.findall(r"\b(br[A-Z]\w+)", DESC_EN)) | set(re.findall(r"`(br[A-Z]\w+)", README))
    check({"brHarvest", "brCollect", "brCutAll", "brInfo", "brMenu", "brDebug", "brProbe", "brTrace", "brRipen"} <= named,
        f"PKG-032 the docs name the commands: {sorted(named)}")
    for name in sorted(named):
        check(lua.eval(f"CONSOLE.{name}") is not None, f"PKG-032 {name}, named in the docs, is registered when a map loads")


if __name__ == "__main__":
    sys.exit(run_tests(dict(globals())))
