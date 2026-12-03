# Drawing and messages (HUD)
The marked area is drawn with debug lines on the ground, its plants get colored markers, and a status line tells
the counts. On foot the status and the latest messages are written at the top of the screen; in the construction
tool they show at the cursor (see BRUSH-030).

## On the ground
- **HUD-001** Each marked corner gets a yellow post (1, 0.85, 0), 3 m high, standing on the terrain (at
  height 0 when there is no terrain).
- **HUD-002** With one corner, the construction tool draws a white rectangle from the corner to the cursor, and the
  status is `bananaRegrow_hud_oneCorner`.
- **HUD-003** The marked area is drawn as a yellow (1, 0.85, 0) rectangle 0.3 m above the terrain; each side is split
  into pieces of at most 3 m (at least 1, at most 64) so it follows the ground.
- **HUD-004** Plant markers: a ripe plant gets a yellow post (1, 0.9, 0) of 2 m, a plant that needs cutting back a
  green one (0.2, 1, 0.2) of 1.5 m; the others get a gray post (0.6) of 0.6 m only with debug logging on. At most
  2000 plants are drawn.
- **HUD-005** The look of the lines and posts in the game. [manual]

## Status line
- **HUD-010** With nothing marked there is no status. While the counts aren't there yet it is
  `bananaRegrow_hud_counting`.
- **HUD-011** With the counts it is `bananaRegrow_hud_selection` with the area's width and length in whole meters, the
  number of plants and the number that need cutting back, followed by `bananaRegrow_hud_ripe` with the ripe plants
  when there are any, and by `bananaRegrow_hud_cutAll` in cut-all mode.

## On foot on the screen
- **HUD-020** Nothing is written on a dedicated server, without a mission, or while a menu or the construction screen
  is open.
- **HUD-021** The lines are the status (color 1, 0.9, 0.3) and then each message younger than 6 seconds: warnings in
  orange (1, 0.55, 0.1), others in green (0.6, 1, 0.5). Only the last 3 messages are kept.
- **HUD-022** The lines are centered at the middle of the screen, the first at height 0.92 and each next one 0.03
  lower, bold, with text size 0.018, each over a black shadow (alpha 0.75) slightly to the lower right. Afterward
  the alignment is left, bold is off and the color is white again.
- **HUD-023** The layout of the lines on screen in the game. [manual]
- **HUD-024** The latest message is also kept for the construction tool's cursor (see BRUSH-030).
