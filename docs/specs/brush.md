# Construction tool (BRUSH)
The tile Landscaping > Banana Regrow in the construction menu (Shift + P) opens a tool on the top-down cursor. It
marks the area with clicks and starts the cut; nothing is ever placed. It shares the marking, counting, drawing and
the cut with the on-foot keys.

## Setup
- **BRUSH-001** When `BananaRegrow.lua` loads, the brush type `bananaRegrow` is registered with the class
  `ConstructionBrushBananaRegrow` from `scripts/ConstructionBrushBananaRegrow.lua`. Without the brush type manager
  the log warns that the tool is unavailable and the keys still work.
- **BRUSH-002** The tool uses the left and the right mouse button and needs the farm's landscaping permission.
- **BRUSH-003** Opening the tool sets a round cursor of size 1, without rotation, on the terrain only, in the
  "success" color, clears the area silently and hides messages from before. Leaving it clears the area silently,
  turns terrain-only off and sets the "select" color.

## Clicks
- **BRUSH-010** Four times a second, with nothing marked, the tool looks up the plantation under the cursor (see
  PLANT-020) and keeps its number of plants.
- **BRUSH-011** Left click: when the finished area has plants to harvest or cut back, it starts the cut (see CUT-002);
  otherwise it sets a corner at the cursor (so a finished area with nothing to do starts a new area).
- **BRUSH-012** The plants a left click works on are the plants that need cutting back plus the ripe ones; in
  cut-all mode only the ones that need cutting back (ripe plants are in that count already).
- **BRUSH-013** Right click takes back the last corner. With nothing marked and a plantation under the cursor it
  harvests and cuts back that whole plantation (see CUT-003); with nothing under the cursor it does nothing.
- **BRUSH-014** Esc can cancel while a corner is marked, and clears the area silently.

## Button texts and cursor color
- **BRUSH-020** The left button text is `bananaRegrow_brush_firstCorner` with no corner,
  `bananaRegrow_brush_secondCorner` with one, `bananaRegrow_brush_harvestCut` (ripe, total) when ripe plants are in the area,
  `bananaRegrow_brush_cut` (total) when there are only plants to cut back, and `bananaRegrow_brush_newArea` when
  there is nothing to do.
- **BRUSH-021** The right button text is `bananaRegrow_brush_removeCorner` while a corner is marked,
  `bananaRegrow_brush_cutPlantation` with the plantation's number of plants when one is under the cursor, and no
  text otherwise.
- **BRUSH-022** The button texts are refreshed when the number of corners, the plants a click works on or the
  plantation under the cursor change, and after each click.
- **BRUSH-023** The cursor shows the "select" color while two corners are set and a left click has plants to work
  on, else the "success" color.

## Cursor message
- **BRUSH-030** The cursor message is the latest message for 4 seconds when it came after the tool was opened (a
  warning as an error message); else the status line (see HUD-010); else with a plantation under the cursor
  `bananaRegrow_brush_hintPlantation` with its number of plants; else `bananaRegrow_brush_hint`.
