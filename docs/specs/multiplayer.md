# Multiplayer (MP)
Density map changes only reach every player when the server makes them, so the server does the cutting and the
harvest. Two events carry a cut: the request from the client and the result back to that client. The research tools
have a third event (see RES-040).

## Cut request (client to server)
- **MP-001** `BananaRegrowCutEvent` writes, in this order: the farm (with the game's farm id bit count, 4 bits when
  the game doesn't give one; 0 when the request has none), cut-all, harvest, whether it is a rectangle, then the
  rectangle's four coordinates as 32-bit floats (min x, min z, max x, max z) or the plantation as a network object.
  Reading gives back the same request, with the mode rectangle or plantation.
- **MP-002** The request only does something on the server, which works on it for the connection it came from (see
  CUT-010).

## Result (server to the requesting client)
- **MP-010** `BananaRegrowResultEvent` writes, in this order: plants cut, checked and denied (16 bits each), the mode
  (2 bits), plants harvested (16 bits), liters (32-bit float), the harvest reason (3 bits) and the ripe plants (16
  bits). Counts are whole numbers kept within 0 to 65535, the mode within 0 to 3, the reason within 0 to 7.
- **MP-011** On arrival the client shows the result's messages (see CUT-020).

## Messages
- **MP-020** Messages only appear on the requesting player's own screen, never in the game's notification list; on a
  dedicated server, or without a mission, a message only goes to the log.

## Role
- **MP-030** Loading a map logs `[BananaRegrow] loaded (dedicated server)`, `(server)` (a single player game or the
  host) or `(client)`, whichever the game runs as.
