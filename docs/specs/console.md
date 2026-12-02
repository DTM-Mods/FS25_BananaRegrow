# Console commands (CMD)
The player's console commands: debug logging, cut-all mode, the plantation dump, harvesting without cutting, and
two helpers that change the game (`brCollect`, `brRipen`). The research commands `brProbe`, `brTrace` and `brMenu`
are in research.md.

## Registration
- **CMD-001** When a map loads, `brDebug`, `brCutAll`, `brInfo`, `brHarvest`, `brProbe`, `brMenu`, `brTrace`,
  `brCollect` and `brRipen` are added to the console, each with a description starting with `Banana Regrow`; leaving
  the map removes all of them.

## Settings and dump
- **CMD-010** `brDebug` switches debug logging on or off and answers `[BananaRegrow] debug ON` or `OFF`.
- **CMD-011** `brCutAll` switches cut-all mode on or off (see STATE-007), counts a marked area again and answers
  `[BananaRegrow] cut ALL plants (also ripe and growing): ON` or `OFF (only harvested, half-cut and withered)`. Requests
  made in cut-all mode cut the cut-all states.
- **CMD-012** `brInfo` writes the banana fruit type (index, density map, channels, every state with its name) to the
  log, resolves the states again, counts the vine and banana plant nodes on the map, and writes the details of the
  plantation with the plant nearest to the player. It answers `[BananaRegrow] details written to log.txt`;
  `fruit type BANANA not found`, `no vine system on this map` or `no banana plantation found, see log` when there is
  nothing to write.

## brHarvest
- **CMD-020** `brHarvest` with a number harvests the ripe plants whose position is at most that many meters from the
  player (default 10, kept between 1 and 100); `brHarvest all` (any case) harvests the plantation next to the player
  (see PLANT-020). It doesn't cut back.
- **CMD-021** It answers `[BananaRegrow] harvesting <n> ripe plants`, or why not: `no ripe plants found`, `carry the
  machete first`, `no washing station on the map`, `banana states not available`, `no vine system on this map`,
  `no banana plantation next to you` (for `all`) or `no player position`.
- **CMD-022** `brHarvest` while a harvest runs stops it (`stopped by brHarvest`) and answers
  `[BananaRegrow] harvest stopped`.

## Commands that change the game
- **CMD-030** `brCollect [radius]` puts the loose banana bunches around the player into the washing station (see
  HARV-040); the radius is 30 m by default and kept between 1 and 100 m. On the server or in single player it runs at
  once and answers `[BananaRegrow] collect done, see log.txt`; on a client it asks the server (admins only, see
  RES-020) and answers `collect sent to the server (admins only); ...`.
- **CMD-031** `brRipen [radius]` makes the player's own banana plants around them ripe (see RES-022); the radius is 3 m
  by default and kept between 0.5 and 10 m. On the server or in single player it answers `[BananaRegrow] ripen done,
  see log.txt ...`; on a client it asks the server and answers `ripen sent to the server (admins only); ...`.
- **CMD-032** Both answer `[BananaRegrow] no player position` without a player position and `[BananaRegrow] could not
  reach the server` when a client has no server connection.
