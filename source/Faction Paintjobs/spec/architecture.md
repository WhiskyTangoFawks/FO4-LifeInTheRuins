# Architecture

## Shipped files

`Faction Paintjobs.esp` is required. The build writes the whole plugin from the load order, so it has no plugin source. Its masters are the plugins it overrides. It loads in the LitR - Patches separator, as it edits no cells. It replaces the Faction Paintjob Distributor Patch.

A replacer ships for each paint mod that deviates from the Creation Club model ([algorithm](algorithm.md), Principles 1), and wins that mod's plugin's file name.

## Code modules

Each module owns stages of the framework in `algorithm.md`.

| Module | Stages | Gives | Owns |
|---|---|---|---|
| `world.py` | Read | The world: paintjobs, items, leveled lists, NPCs, outfits, power armor furniture, and the configuration | All reads of the load order. What a paintjob and an item are. Each item's slots, keywords and materials. The patch's FormKeys. `config.toml`. |
| `table.py` | Match, Choose | For each item, its paintjobs per slot | Fit, slots, the "no paint" each slot needs, and choosing by effect. |
| `claims.py` | Classify | Each paintjob's tier or factions, each leveled list's and furniture's faction, and the lists each faction's NPCs borrow | Faction membership and tiers. |
| `patch.py` | Key, Distribute, Write | The patch's records | Keywords, templates, mod collections, faction copies of borrowed lists and power armor sets. Its entry point writes the plugin and logs the craft-only paintjobs. |

## Rules between modules

- Only `world.py` reads the load order. The other modules are pure, and their tests build a world directly.
- The world holds domain values. A paintjob is its slot, target keywords, swaps by material, colour remap, other effects and load rank. An item is its slots, keywords, materials and object templates. `table.py` and `claims.py` read no record body. `patch.py` edits the winning bodies the world carries for the records it overrides.
- `world.py` fetches records, then resolves them to the world in a pure step. Its tests feed that step records captured from the load order.
- A material is one value: its folder and name, ignoring case. Comparison follows from the value.
- The example tests read the live load order, so they need Modbench serving.
