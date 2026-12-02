# On-foot keys (KEY)
Three keys work on foot: mark a corner, cut back, clear the area (bindings in PKG-005). They live in the player's
own input context, so they come and go with it.

## Registration
- **KEY-001** The keys are registered when the game registers the player's global action events
  (`PlayerInputComponent.registerGlobalPlayerActionEvents`), in the player's input context. A game without that
  function gets them when the owning player's action events are registered, inside a modification of the player
  context. The hook is installed once; without either function the log warns that the keys are unavailable.
- **KEY-002** No key is registered on a dedicated server or without the input system.
- **KEY-003** Each key's help text is `input_<action>` from the texts, with low priority. The clear key's help text
  is shown only while a corner is marked, and follows the corners every frame.

## Actions
- **KEY-010** Mark corner adds a corner at the player's position (see AREA-003), cut back requests a cut at the
  player's position (see CUT-002, CUT-003), clear area clears the area with a message (see AREA-006).
