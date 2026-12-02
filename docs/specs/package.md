# Mod package (PKG)
What modDesc.xml, the store item `bananaRegrowTool.xml` and the translation files declare, and the numbers the
README and the modDesc description state, tied to the code and XML so the docs can't drift.

## modDesc.xml
- **PKG-001** modDesc.xml has descVersion 116, the author `DTM Mods, Fennell`, the English title `Banana Regrow`,
  the icon `icon_bananaRegrow.dds` and `<multiplayer supported="true"/>`.
- **PKG-002** The mod declares the dependency `pdlc_beansAndAlpacasPack` (the Beans & Alpacas Pack DLC).
- **PKG-003** The texts come from `translations/translation_en.xml` and `translation_de.xml`
  (`<l10n filenamePrefix="translations/translation"/>`).
- **PKG-004** The scripts load in this order: `scripts/events/BananaRegrowCutEvent.lua`,
  `BananaRegrowResultEvent.lua`, `BananaRegrowResearchEvent.lua`, `scripts/BananaRegrow.lua`,
  `BananaRegrowProbe.lua`, `BananaRegrowHarvest.lua`, `BananaRegrowMenuSlots.lua`. The construction tool's script is
  not listed there (see BRUSH-001).
- **PKG-005** Three on-foot actions exist, each of axis type HALF in the ONFOOT category, with one keyboard default
  each and no controller default: `BANANAREGROW_MARK` Left Alt + K, `BANANAREGROW_CUT` Left Alt + L,
  `BANANAREGROW_CLEAR` Left Alt + J.
- **PKG-006** The construction menu gets a tab `bananaRegrow` under the category `landscaping`, titled by the text
  `construction_tab_bananaRegrow` and shown with `store_bananaRegrow.dds`.
- **PKG-007** Every file modDesc.xml and the store item name (icon, store image, scripts, store item) ships with
  the mod.
- **PKG-008** Every shipped Lua script parses as Lua 5.1 and uses no `pcall` or `xpcall`.

## Store item
- **PKG-010** `bananaRegrowTool.xml` is a `simplePlaceable` named by the text `shopItem_bananaRegrowTool`, with the
  function text `function_bananaRegrowTool`, the image `store_bananaRegrow.dds`, brand NONE, category
  `placeableMisc`, lifetime 1000, `canBeSold` false and `showInStore` true.
- **PKG-011** Its price is 0 and its daily upkeep is 0, as the modDesc description says ("Price: $0", "Monthly
  upkeep: none").
- **PKG-012** Its brush is `FS25_BananaRegrow.bananaRegrow` in the category `landscaping`, tab `bananaRegrow`, so the
  tile opens the construction tool (see BRUSH-001).
- **PKG-013** Its base is the game's `constructionCursorSimple.i3d`, it can't be renamed and isn't bought with
  farmland; the placement uses no random and no manual rotation. Nothing is ever placed (see BRUSH-011).

## Texts
- **PKG-020** The English and German files have the same text keys, and every key the scripts and XML use (the
  `bananaRegrow_` keys in Lua, `$l10n_` names in XML, `input_` plus each action name) exists in both.

## What the docs state
- **PKG-030** The hotkeys in the modDesc description and the README (Left Alt + K, L, J) are the bindings in
  modDesc.xml.
- **PKG-031** The README's console defaults are the code's: `brHarvest` 10 m, `brCollect` 30 m; and its "plant +
  1.9 m" is the height the machete aims at (see HARV-021).
- **PKG-032** The console commands the README and the modDesc description list (`brHarvest`, `brCollect`,
  `brCutAll`, `brInfo`, `brMenu`, `brDebug`, `brProbe`, `brTrace`, `brRipen`) are all registered when a map loads.
