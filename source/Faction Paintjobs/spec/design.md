# Design

## Which paintjobs are distributed

An object mod with no properties is a default finish. A paintjob that an item, a quest or a form list already uses is not redistributed ([specification](specification.md), player story 7), unless the configuration marks it safe to redistribute.

## One paintjob per finish

The player can craft no two paintjobs that look the same on one item ([specification](specification.md), player story 11, modlist author story 10). Two paintjobs look the same on an item when they substitute that item's materials alike, at the same attach point, with the same effects, price aside. On each item one of them stays, and it targets the item's own keyword. No one can craft a paintjob that stays on no item.

## Who gets which

- The game's data decides a faction's NPCs. A name pattern in the configuration decides only where the data says nothing.
- The configuration decides which paintjobs belong to each faction ([specification](specification.md), modlist author story 2).
- The default faction's paintjobs join each item's standard templates, so any NPC's copy can carry them: standard and worn finishes.
- A faction's paintjobs join a faction template on each item the faction uses. Its NPCs draw their items through lists that carry its keyword. A list that other NPCs also draw from never carries it: the faction's NPCs get a list of their own around it.
- The epic faction's paintjobs go to legendary and unique items.

## Power armor

A power armor frame's pieces become one list, so the frame takes a paintjob as a set. A faction's frame takes its faction's set, a unique frame the epic set, and any other frame the default set. A frame that the world shows in one place only is unique.

## Recipes

A paintjob's rarity decides both where it appears and what its recipe asks ([specification](specification.md), player story 10). The patcher writes each craftable paintjob's recipe by that rarity and replaces the recipe its author wrote, so paintjobs from every mod craft alike. Removing a paintjob gives no loose mod ([specification](specification.md), player story 9).

## Materials

An item whose model uses a material that a paintjob's material swap replaces takes that paintjob's attach point, so the paintjob fits it ([specification](specification.md), player story 6). An item's materials are the ones its model names as the game loads it, not the plugin's record of them, which a mesh replacer leaves stale.
