# Cutting back (CUT)
"Cut back" harvests the ripe plants first (see harvest.md) and then sets the plants that need the machete to the
cut-down state, so they regrow. The player's game builds a request; the server (or the host, or the single player
game) does the work and answers with the result, which the player sees as messages.

## The request
- **CUT-001** When the banana states can't be resolved (see STATE-005), cutting back only shows the warning
  `bananaRegrow_notReady` and sends nothing.
- **CUT-002** With an area marked, the request is for that rectangle. If its counts say the map has no banana
  plantations the player gets `bananaRegrow_noDlc`, if they say it holds no plant `bananaRegrow_noPlants`, and
  nothing is sent.
- **CUT-003** Without an area, the request is for the whole plantation next to the given position (the construction
  tool's cursor) or else the player's position (see PLANT-020), and the player is told
  `bananaRegrow_wholeOrchard` with its number of plants. A map without banana plantations gives `bananaRegrow_noDlc`,
  no plantation in reach `bananaRegrow_noOrchard`, and without a position nothing happens.
- **CUT-004** The request carries the player's farm (the local player's farm, else the mission's farm, else farm
  1), whether cut-all mode is on, and the wish to harvest first.
- **CUT-005** On the server or in single player the request is worked on at once; on a client it goes to the server
  as a `BananaRegrowCutEvent` (see MP-001).

## The server's work
- **CUT-010** The farm is taken from the requesting connection's player, not from the farm the request names; that
  player's machete is used for the harvest. For the local player the request's farm and the local player are used.
  When the server finds no player for the connection, or that player has no farm, the farm the request names is used.
- **CUT-011** Without resolved states or a density map modifier, or with a request that has neither a rectangle nor
  a plantation, the answer is an empty result (nothing checked, nothing cut).
- **CUT-012** When the request asks to harvest, the ripe plants are harvested first and the cut follows when the
  harvest has finished; the result then carries the plants harvested, the liters and whether the harvest finished
  (1) or stopped early (2). When the harvest can't start, the result carries why (no machete 3, no washing station 4,
  another harvest running 5, otherwise 0) and how many plants were ripe, and the cut follows at once.
- **CUT-013** Every plant of the request counts as checked. Plants on plantations the farm may not work (see
  PLANT-030) count as denied and stay as they are. On the others, the pixels in the states that are cut (in cut-all
  mode the cut-all states) are set to the target state; a plant with any changed pixel counts as cut.
- **CUT-014** Each plant that was cut is refreshed once (see PLANT-031); plants that didn't change aren't.
- ~~**CUT-015**~~ Retired in 1.2.5.5, replaced by CUT-018 (it could describe a plant on another farm's land, and
  ran only once per game session).
- **CUT-016** The server logs `cut back <cut> of <checked> banana plants for farm <farm> (<denied> on other farms'
  land, ...)`.
- **CUT-017** The result goes back to the requesting connection only, as a `BananaRegrowResultEvent` (see MP-010);
  for the local player it is shown directly.
- **CUT-018** When plants were found that the farm may work but none was cut, the log gets a warning and the
  details of the plantation of the first plant the farm may work, once per loaded map (a map load starts over).

## The result
- **CUT-020** With plants harvested, the player reads `bananaRegrow_result_harvested` with the number of plants and
  the liters rounded to whole liters; when the harvest stopped early ` - ` and `bananaRegrow_result_harvestStopped`
  follow (shown as a warning), and with plants cut `; ` and `bananaRegrow_result_cutShort` with their number.
- **CUT-021** Without a harvest, plants cut give `bananaRegrow_result_cut` with their number; nothing cut gives the
  warning `bananaRegrow_result_none` with the number of plants checked.
- **CUT-022** A harvest that couldn't start adds a warning with the number of ripe plants: no machete
  `bananaRegrow_harvest_needMachete`, no washing station `bananaRegrow_harvest_noStation`, another harvest running
  `bananaRegrow_harvest_busy`. A harvest that stopped before the first plant adds `bananaRegrow_result_harvestStopped`.
- **CUT-023** Plants on other farms' land add the warning `bananaRegrow_result_denied` with their number.
