# Plantations and plants (PLANT)
How the mod finds the banana plants: every plantation registers its plant nodes in the vine system, and each plant
has one or more areas on the banana density layer. Both the base-game vineyard layout and the Beans & Alpacas
orchard layout (plants under fence segments) are read.

## Finding the plants
- **PLANT-001** The plants are the nodes in `g_currentMission.vineSystem.nodes` (node to plantation). Without a vine
  system, or when its `nodes` isn't a table, the map counts as having no banana plantations (see AREA-004, CUT-002,
  CUT-003).
- **PLANT-002** Only plantations that grow bananas count: the plantation's `getVineFruitTypeIndex()`, else its plant
  spec's `fruitType.index`, must be the banana fruit index. The answer is kept per plantation until the next map
  load. Plant nodes that no longer exist are skipped; without the banana fruit type no plant is found.
- **PLANT-003** A plantation's plant spec is its `spec_vine`, else the first `spec_` table whose name contains
  `orchard` or `vine` (either case of the first letter), else a `spec_` table that has a `nodes` table.
- **PLANT-004** A plant's data comes from the plant spec's `nodes` and from the `vineNodes` of every segment of the
  plantation's fence (`getFence()`, else `spec_newFence`, else `spec_fence`); the plant spec wins when both have a
  node. The data is kept per plantation and read again when a node is missing from it.

## Plant areas
- **PLANT-010** A plant's areas are its stored `sections` (each six numbers: start, width and height point), else its
  `areas` or `sectionAreas`, else its single `area`.
- **PLANT-011** Without stored areas, the plantation's `getVineAreaByNode(node)` gives the area.
- **PLANT-012** Failing both, the area is built from the node: it starts at the node, extends along the node's
  forward direction by the length and is centered across it with the width. Width is the plant spec's `width`,
  `rowWidth` or `plantWidth` (default 2 m), length its `length`, `plantLength` or `spacing` (default 3 m).
- **PLANT-013** A plant's position is the mean of its areas' centers (the middle between each area's width and
  height point); its height is the node's.
- **PLANT-014** A plant is inside a marked rectangle when its position lies within the rectangle, edges included.

## Plantation near a point
- **PLANT-020** The plantation next to a point is the banana plantation with a plant less than 15 m from it (the
  closest one wins), together with its number of plant nodes. With none in reach there is no plantation; without a
  vine system the answer says so (see CUT-003).

## Farm access and refresh
- **PLANT-030** A farm may work a plantation when the game's access handler allows it; when the access handler gives
  no yes or no, when the plantation's owner farm is that farm; otherwise not.
- **PLANT-031** After a plant's density changed, the plantation is told to update that plant with the first of
  `updateVineNode`, `updateOrchardNode` and `updateNode` it has, called with the node and false, so the model follows
  at once. A plant node that no longer exists is skipped with a warning; a plantation with none of these functions
  gets the node marked dirty in the vine system.
