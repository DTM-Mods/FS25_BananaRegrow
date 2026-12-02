# Menu button slots (SLOT)
The in-game menu's bottom bar has a fixed number of button slots and drops every button past the last one. On a
Beans & Alpacas washing station with another mod's extra button, the DLC's "Manage workers" button was lost. The mod
adds slots so every button shows. This is the player's own screen only; nothing is synced or saved.

## Slots
- **SLOT-001** Before a menu assigns its bottom-bar buttons (`TabbedMenu.assignMenuButtonInfo`), a menu with more
  buttons than slots gets copies of its last slot, in the buttons panel (else the last slot's parent), until there
  is one slot per button, up to 10 slots in all. The panel's layout is refreshed once when slots were added.
- **SLOT-002** A menu with enough slots, without slots, or without a panel or a way to copy a slot is left as it is.
  The slots once added stay, and a later page with fewer buttons hides the spare ones as the game does.
- **SLOT-003** The log notes slots added (once per number of slots reached), more buttons than the limit (once) and
  slots that can't be added (once).
- **SLOT-004** A game without `TabbedMenu.assignMenuButtonInfo` gets a warning in the log and the menus keep their
  slots.
