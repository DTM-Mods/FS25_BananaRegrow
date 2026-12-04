# Harvesting into the washing station (HARV)
Ripe plants are harvested with the player's own machete, the way a swing does it, so the game decides the liters.
The bunch the machete creates is deleted and its liters go straight into the farm's nearest washing station. The
same delivery puts loose bunches lying on the ground into the station (`brCollect`). In multiplayer the server does
all of it.

## Ripe plants
- **HARV-001** The ripe states are `harvestReady`, `harvestReady2`, `harvestReadySick` and `harvestReadySick2`,
  resolved by name. Without resolved banana states, or when none of them is known, nothing counts as ripe.
- **HARV-002** A plant is ripe when it has ripe pixels and at least half of all its banana pixels are ripe, so a
  plant that only touches a ripe neighbor at its edge isn't.

## Starting
- **HARV-010** A harvest doesn't start while another is running (reason "busy"), without ripe states ("noStates"),
  on a map without a vine system ("noVineSystem"), when none of the plants asked for is ripe on land the farm may
  work ("noRipe"), when the player carries no machete ("noMachete") or when the map has no washing station at all
  ("noStation"). For the last two the number of ripe plants is given.
- **HARV-011** The machete is a hand tool the player carries (held or in the backpack) whose type name contains
  `bananaKnife` and that can harvest.
- ~~**HARV-012**~~ Retired in 1.2.5.5, replaced by HARV-013 (the `start:` line was also written when the harvest
  didn't start).
- **HARV-013** Once the plants asked for are found (past the busy, ripe-state and vine-system checks) the log gets
  `start: <n> plants <where>, <r> of them ripe` when the harvest starts, and `not started (<reason>): <n> plants
  <where>, <r> of them ripe` when it doesn't (`noRipe`, `noMachete`, `noStation`).

## Each plant
- **HARV-020** Before a plant is harvested the machete is put into the player's hand when it isn't held. When it
  still doesn't show as held, the harvest waits one frame, twice, then harvests anyway and logs
  `machete not shown as held (server side), harvesting anyway` once.
- **HARV-021** The plant is harvested with the machete's own `executeHarvest` at the plant's position, 1.9 m above
  the plant node, with events sent. When the machete is gone the harvest stops with "the machete is gone".
- **HARV-022** The bunch is the one that turned up in the player's hands (a bunch already held before the harvest
  call doesn't count); else the first banana bunch registered with the mission during the harvest call; else a bunch
  that is new in the banana rail system's list. The mission's registration function is put back after every call, at the end of a harvest and when the map is left.
- **HARV-023** An object is a banana bunch when its class or type name contains `BananaBunch`, or when it has its own
  number `fillLevel`, a `fillType` and a `hook`.
- **HARV-024** A plant that gives no bunch is skipped and logged with its pixels by state. Five plants in a row
  without a bunch stop the harvest with "the machete stopped harvesting"; a bunch resets the count.
- **HARV-025** A bunch in the hands is let go first (the hands' `dropHeldItem(false)`). Its liters (`fillLevel`) go to the farm's
  washing station nearest to the plant that has room for them; the bunch is deleted and the station's storage fill
  level for the bunch's fill type (else the station's banana fill type) grows by the liters.
- **HARV-026** When no station of the farm has room, the harvest stops with "no washing station of your farm has room
  (the last bunch lies on the ground)"; when the bunch can't be deleted, with "could not remove the bunch object (it
  lies on the ground)".
- **HARV-027** Washing stations are placeables with `getIsBananaWashingStation()` and a `bananaWashingStation` spec
  whose storage can set fill levels, and a root node. A station belongs to a farm by `getOwnerFarmId()`, else its
  `ownerFarmId`. Its room is the storage's `getFreeCapacity` for the bunch's fill type (else the station's banana
  fill type); a storage that can't tell has none.
- **HARV-028** Up to 20 plants are harvested per frame. A plant that is no longer ripe when its turn comes is
  skipped.

## Finishing
- **HARV-030** At the end the harvest is cleared, the machete goes back into the hand and the log gets
  `<reason>: <n> plants harvested, <liters> l bananas (<liters> l to <station>, ...)`; `done` when every plant was
  worked through.
- **HARV-031** A harvest started for a cut hands its summary (plants, liters, reason) to the cut (see CUT-012). One
  started from the console tells the player `bananaRegrow_result_harvested`, and when it stopped early
  ` - harvest stopped: <reason>` as a warning.
- **HARV-032** When a harvest step failed with an error, the next frame ends the harvest with the reason
  `error, see log.txt` instead of repeating the step.
- ~~**HARV-033**~~ Retired in 1.2.5.5, replaced by HARV-034 (the start and summary lines didn't reach the requesting
  player's log).
- **HARV-034** The harvest's log lines start with `[BananaRegrow:harvest]`. On a server, every line of a harvest
  started for a requesting player (the `start:` or `not started` line, each plant's lines and the summary line) also
  goes to that player's log (see RES-030).

## Loose bunches (brCollect on the server)
- **HARV-040** Every banana bunch within the radius of the player's position goes into the farm's nearest washing
  station with room, except bunches moving on a rail and bunches of another farm (a set owner that isn't 0 and isn't
  the farm), which stay. The first bunch that can't be delivered stops the collecting.
- **HARV-041** Collecting logs `collect: <n> loose bunches within <radius> m put into the washing station (<liters>
  l), <skipped> left (on a rail or another farm's)`.
