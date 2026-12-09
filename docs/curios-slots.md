# Curios slots

Curios (the accessory slots in the inventory) gives players no slots on its own. Each mod tags its
items for a slot and is supposed to give that slot to players. When a mod forgets, or ships a slot at
size 0, its items show up as curios with nowhere to wear them.

## Fixes in this pack

| Slot | Problem | Fix |
|---|---|---|
| `talisman` | L_Ender's Cataclysm assigns it to players but at size 0, so the Unbreakable Skull can't be worn. | `pack/kubejs/data/cataclysm/curios/slots/talisman.json` overrides Cataclysm's file with size 1. |

Overrides live under `pack/kubejs/data/`. KubeJS loads that folder as a datapack on the server, on top
of the mods' own data, so a file at the same path as a mod's file replaces it. Slot files go in
`data/<namespace>/curios/slots/<slot>.json`; giving a slot to players goes in
`data/<namespace>/curios/entities/<name>.json` with `{"entities": ["player"], "slots": ["<slot>"]}`.

Changes take effect after a server restart (or `/reload`). Players need nothing new on their side.

## Check

The "Mod dependency check" Action runs `scripts/check-curio-slots.py` on the server install. It lists
every slot, who tags items for it, its size and whether players get it, and fails if a mod's items
are tagged for a slot players don't have.
