# Banana states and the density map (STATE)
The banana plants are the base-game fruit type `BANANA` on a foliage density layer. The mod resolves the states it
needs by name, never by number, and reads and writes the layer with one density map modifier. When anything is
missing the mod stays idle instead of failing. A small text helper formats every log line and message.

## Fruit type and state names
- **STATE-001** The fruit type is looked up as `BANANA` in the fruit type manager. Without it the states stay
  unresolved, the log warns `fruit type BANANA not found, the mod stays idle`, and nothing is counted or cut.
- **STATE-002** A state name is turned into its index by the fruit type's `getGrowthStateByName`, else by
  `nameToGrowthState[<NAME IN CAPITALS>]`, else by searching `growthStateToName`; a name none of them knows has no
  index.
- **STATE-003** The target state is `cutDownFully`. The states that are cut back are `harvested`, `cutDownHalf` and
  `withered`. The regrowing states `regrowSmall`, `regrowMiddle` and `regrowMiddle2` are never changed.
- **STATE-004** The number of states is the fruit type's `numFoliageStates`, or the length of `growthStateToName`
  when that isn't a positive number.
- **STATE-005** Without the target state, without any of the cut states, with no states at all or without the fruit
  type's density map (`terrainDataPlaneId`), the states stay unresolved and the log warns
  `banana growth states not resolved ... The mod stays idle.`
- **STATE-006** When only some cut states are found, the log warns which are missing and only the found ones are cut.
- **STATE-007** In cut-all mode (see CMD-011) the states cut back are every state from 1 to the number of states
  except the target and the regrowing states.
- **STATE-008** States are grouped into ranges of consecutive indices (a repeated index counts once). A range of one
  state is matched with an EQUAL filter, a longer one with a BETWEEN filter.
- **STATE-009** The resolved states are kept until the map is left; loading a map and `brInfo` resolve them again.

## The density map modifier
- **STATE-010** The modifier is created once per map on the fruit type's density map, with its first state channel
  (0 when not given), its number of state channels (4 when not given) and the terrain node (`g_terrainNode`, else
  the mission's `terrainRootNode`).
- **STATE-011** A density map id that is no number or is 0, a channel count of 0 or less, a missing terrain or an
  engine that refuses the modifier or its filter leave the mod without a modifier: the log warns (for a bad map or a
  refused modifier or filter), counts are 0 and nothing is cut. The refusal is kept until the next map load.
- **STATE-012** Counting a plant area sets the area as a parallelogram of three points and, per state range, counts
  the matching pixels with `executeGet`. When a target state is given and pixels match, `executeSet` sets them to the
  target. The result is the sum of the pixels counted before setting (the return value of `executeSet` isn't used).

## Text helper
- **STATE-020** Log lines and texts with values are formatted so that a wrong value never fails: `%s` takes any
  value as text, a number format given something that isn't a number writes it as text, `%d` cuts a fraction toward
  zero, a format without a value stays as written, `%%` gives `%`, and a format that isn't text is written as text.
- **STATE-021** A text with values is the l10n text formatted with them; a text without values is the l10n text as
  it is.
