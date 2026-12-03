# Research tools (RES)
Console tools that showed how the Beans & Alpacas Pack harvests with the machete, so the mod could do the same. They
write to the log and change nothing, except `brRipen` and `brCollect` (see console.md). In multiplayer they run on the
server for admins, and the server's lines come back into the asking player's own log.

## brProbe
- **RES-001** `brProbe` writes to the log: the script environments, the DLC environment `pdlc_beansAndAlpacasPack`
  (or another global whose name contains `beansAndAlpacas`) and its own names, every class whose name has a banana,
  orchard, rail, bunch, worker, knife, machete, washing or vine word with its functions (events marked `[EVENT]`)
  and constants, the live banana rail system with its worker manager, the mission's `bananaCutDownEffectPool`,
  `npcWorkerSystem`, `orchardBuildManager` and vine system when they exist, one placeable of each type whose name has
  one of those words, and the hand tool the player holds (else a carried tool with one of those words, else the line
  `no machete found: hold the machete while running brProbe`); it ends with `probe end`. It answers
  `[BananaRegrow] probe written to log.txt`.
- **RES-002** `brProbe` on a client also asks the server for its probe and adds
  ` (the server's probe follows as [server] lines)` to the answer.
- **RES-003** Probe lines start with `[BananaRegrow:probe]`; at most 3000 lines are written per probe.

## brTrace
- **RES-010** `brTrace` switches the trace on: it wraps the functions of the classes found by the probe (not the
  mod's own), of the live rail system, its worker manager, the vine system, every banana placeable, the banana hand
  tools and the vine functions of `FSDensityMapUtil`; frame functions such as `update` and `draw` are left alone. It
  answers `[BananaRegrow] trace ON (<n> functions). ...`.
- **RES-011** While the trace is on, the first 4 calls of each function are logged with their arguments and their
  results; every call still goes to the original function and returns its results. At most 1500 trace lines are
  written; they start with `[BananaRegrow:trace]`.
- **RES-012** While the trace is on, banana hand tools that appear (a bunch in the hands) are wrapped too, checked
  every 250 ms.
- **RES-013** `brTrace` again switches it off: every wrapped function that is still the wrapper gets its original
  back, the log gets `trace OFF: <n> functions restored. Calls while on: <function> x<count>, ...`, and it answers
  `[BananaRegrow] trace OFF, see log.txt`.
- **RES-014** On a client `brTrace` also switches the server's trace on and off; the server traces for that client.
- **RES-015** Leaving the map switches a running trace off and drops lines not yet relayed.

## Server requests
- **RES-020** The server does a research request only for an admin (the user of the requesting player, or of the
  connection, is a master user). Others get the line `server: <command> refused - log in as admin first (Esc > admin
  login)` and nothing happens. A request without a connection (single player, the host) is always allowed, for the
  local farm.
- **RES-021** The farm of a server request is the requesting connection's player's farm.
- **RES-022** Ripen sets every banana pixel that isn't `harvestReady` to `harvestReady` on the plants whose position
  is within the radius and that the farm may work (see PLANT-030), refreshes the plants that changed, and logs
  `ripen: <changed> of <found> banana plants within <radius> m of <x> <z> made ripe (farm <farm>)`.
- **RES-023** Ripen without its fruit type, density map, ripe state, vine system or position logs `ripen: <reason>`
  and changes nothing. Collect without a position logs `collect: no position given`.

## Server lines back to the client
- **RES-030** Lines the server writes for a request go to the requesting connection: split into pieces of at most
  1000 characters, joined into messages of less than 1800 characters, at most 3 messages per frame. A connection that
  closed in the meantime gets nothing.
- **RES-031** The client writes each received line to its log as `[server] <line>`; empty lines are skipped.

## Research event
- **RES-040** `BananaRegrowResearchEvent` writes the action in 3 bits (probe 1, trace 2, ripen 3, log 4, collect 5),
  then for trace whether it is on, for ripen and collect x, z and radius as 32-bit floats, for log the text.
- **RES-041** A log event prints its lines on the client; every other action is only done on the server, for the
  connection it came from.

## brMenu
- **RES-050** `brMenu` writes the production menu page to the log: the functions and constants of
  `InGameMenuProductionFrame`, the hook chain behind its button functions, every button with its text and input
  action, the buttons now in the bottom bar, the selector state and the selected production point with its
  placeable; it ends with `menu probe end` and answers `[BananaRegrow] menu probe written to log.txt`.
- **RES-051** Without the page class `brMenu` answers `[BananaRegrow] InGameMenuProductionFrame not found`; without
  the page in the in-game menu `[BananaRegrow] menu probe: production page not found, see log.txt`.
