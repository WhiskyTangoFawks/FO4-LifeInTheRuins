# Faction Paintjobs

Paintjobs that are only craftable appear on the NPCs who would wear them, through the game's own faction filter keywords and templates. A patcher builds this from the load order, so a new paintjob mod needs a rerun, not a hand patch. Weapons and armor built from other items' meshes take the paintjobs that fit their materials. Paintjobs from every mod follow one set of rules: a recipe matches its paintjob's rarity, and no paintjob leaves a loose mod.

## Player stories

As a player, I want:

1. To see craftable paintjobs on the NPCs who would wear them, not only at my workbench.
2. Each faction to look like itself: its own colours and its own paint, and no other faction's.
3. Common gear to look common: standard and worn finishes on ordinary loot.
4. Rare finishes, such as gold, chrome and Hot Rod, to stay rare: on legendary and unique items and one-off power armor.
5. A power armor suit in the world to wear one paintjob as a set, not a patchwork of pieces.
6. A weapon or armor built from another item's meshes, such as the vanilla laser musket, to take the paintjobs that fit its materials.
7. A paintjob that a mod gives to a specific item or quest to stay where its author put it.
8. To add the mod to a game in progress, knowing that only NPCs who spawn after it carry the new paintjobs.
9. Every paintjob to behave the same, whichever mod it comes from: removing it from an item never leaves a loose mod in my inventory.
10. A plain paintjob to be simple to craft, and a striking one to be rare to find and hard to craft, with perk requirements.
11. Each finish to appear once in an item's paint list, whichever mods offer it, so no paint list repeats itself.

## Modlist author stories

As a modlist author, I want:

1. To install paintjob mods and run the patcher, with no patch to write for each mod.
2. To change which paintjobs a faction uses, and which items and leveled lists it reaches, in configuration, not code.
3. A faction that already distributes paintjobs, such as the Brotherhood of Steel's ranks or Nuka-World's gangs, to keep its distribution: the patcher adds to it and does not duplicate it.
4. To exclude a mod whose items must stay as their author made them.
5. Each paintjob mod cut to its own paintjobs, one per material swap, by a replacer built from its author's plugin by the same cleanup rules as every other, so it edits no other mod's records and its author's update is a rebuild.
6. To run the patcher again after the load order changes, and get a patch that matches the new load order.
7. Paintjob recipes aligned across the modlist: no mod's paintjobs are easier or harder to craft than their rarity says, whatever recipes their author wrote.
8. The patch to override only the records it must change, so it adds no conflict elsewhere.
9. A report of each paintjob that no item can take and each faction with no paintjob, so none drops out unnoticed.
10. Each finish to reach every item it fits through one paintjob, however its author targeted it, so material fit never makes two paintjobs that look the same craftable on one item.
