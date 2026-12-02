# Specs

What Banana Regrow must do, as numbered requirements. The offline tests in `tests/` name the IDs they check;
`spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github, `ci/README.md`, section "Specs").
Run everything with `python tests/run_all.py` from the mod's root; the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**CUT-012**~~ Retired in 1.3.0.0, replaced by CUT-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | The mod package: modDesc.xml, the store item, the key bindings, the texts, what the docs state | `PKG-` |
| [states.md](states.md) | The banana growth states, the density map access and the text formatting helper | `STATE-` |
| [plants.md](plants.md) | Finding the banana plantations and their plants, plant areas, farm access, refreshing a plant | `PLANT-` |
| [area.md](area.md) | Marking an area: corners, the rectangle, the plant counts and their refresh | `AREA-` |
| [cut.md](cut.md) | Cutting back: the request, the server's work, the result and its messages | `CUT-` |
| [harvest.md](harvest.md) | Harvesting the ripe plants with the machete into the washing station, and collecting loose bunches | `HARV-` |
| [multiplayer.md](multiplayer.md) | The network events and what is sent where | `MP-` |
| [input.md](input.md) | The on-foot keys | `KEY-` |
| [hud.md](hud.md) | What is drawn on the ground and on the screen, and the messages | `HUD-` |
| [brush.md](brush.md) | The construction menu tool (Shift + P > Landscaping > Banana Regrow) | `BRUSH-` |
| [console.md](console.md) | The console commands `brDebug`, `brCutAll`, `brInfo`, `brHarvest`, `brCollect`, `brRipen` | `CMD-` |
| [research.md](research.md) | The research tools `brProbe`, `brTrace`, `brMenu`, admin checks and relaying server lines | `RES-` |
| [menuslots.md](menuslots.md) | Extra bottom-bar button slots in the menus | `SLOT-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, plow; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
