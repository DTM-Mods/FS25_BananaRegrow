# Marking an area (AREA)
The player marks two opposite corners, on foot with a key or in the construction tool with a click. The rectangle
between them is the area to harvest and cut back. Marking, counting and drawing happen only on the player's own
game; nothing is sent until the cut.

## Corners and the rectangle
- **AREA-001** A corner is added at the given position. A third corner starts a new area: the old corners, rectangle
  and counts are dropped and the new corner is the first one.
- **AREA-002** With two corners the area is the rectangle around them, grown by 0.5 m on every side.
- **AREA-003** On foot, a corner is marked at the player's position, or at the vehicle's when the player sits in one
  (the player's current vehicle, else the mission's controlled vehicle). Without a player, or when that node no
  longer exists, nothing is marked.
- **AREA-004** When the second corner is set on a map without banana plantations (see PLANT-001) the player gets the
  warning `bananaRegrow_noDlc`; when the area holds no banana plant, the warning `bananaRegrow_noPlants`.
- **AREA-005** Taking back the last corner removes it, and with it the rectangle and the counts.
- **AREA-006** Clearing the area removes every corner, the rectangle and the counts; the player gets
  `bananaRegrow_cleared` only when something was marked and the clearing isn't silent (the construction tool clears
  silently).
- **AREA-007** Loading a map starts with nothing marked.

## Counts
- **AREA-010** With the area set, its plants are counted: how many there are, how many need cutting back (any pixel
  in the states that are cut, or in cut-all mode in the cut-all states, see STATE-007), and how many are ripe (see
  HARV-002).
- **AREA-011** The counts are refreshed every 10 seconds while an area is marked, except on a map without banana
  plantations.
- **AREA-012** 1.5 seconds after the result of a cut arrives, the counts of a marked area are refreshed, so the
  markers show what is left.
