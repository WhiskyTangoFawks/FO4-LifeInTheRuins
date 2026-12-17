# Architecture

Each responsibility has one owner. A system owned by LitR is one mod per responsibility, under the modlist policy in [CLAUDE.md](../../CLAUDE.md), with a spec of its own.

## Responsibilities

| Responsibility | Owner |
|---|---|
| Enemy scaling, encounter zones, combat styles, armor, general loot | Lunar Fallout Overhaul, as shipped |
| Weapons: ammo, classes, eras, modifications, weapon and ammo distribution | Lunar Arsenal ([spec](../../source/Lunar%20Arsenal/spec/specification.md)) |
| Perks | True Perks |
| Health and healing | Radfall's segmented health |
| Food and water | Radfall's Feast and Famine |
| Economy | Radfall's trade |
| Carry weight, settlements, combat tweaks | Open ([9.0](../9.0-manifesto.md)) |

## Rules

- Lunar Fallout Overhaul stays installed as shipped, and stays the master of the Lunar patches for other mods.
- When LitR takes a responsibility from Lunar Fallout Overhaul, a script step removes Lunar Fallout Overhaul's records for it into a replacer, and LitR's mod for it supplies its own. An update to Lunar Fallout Overhaul is a rebuild.
- Radfall's systems return as LitR mods, one per responsibility. Its patcher's rules become build steps.
- No receiver adds damage. A weapon's damage comes from its round, and the perks add the player's skill.
