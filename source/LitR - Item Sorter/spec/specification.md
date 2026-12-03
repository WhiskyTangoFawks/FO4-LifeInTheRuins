# LitR - Item Sorter

Every item's name carries the tag of what it is, so FallUI shows its icon and sorts it. Weapon and armor names lead with what the item is, and their descriptors go on FallUI's subtitle line.

## Player stories

As a player, I want:

1. Every item in my inventory, in containers and at a workbench to show the icon of what it is, so I find it at a glance.
2. Items of one kind to sit together when sorted by name.
3. A weapon's or armor's icon to follow what it is now, after I change its mods. A unique weapon does too.
4. A weapon's or armor's name to lead with what it is, with its descriptors on the subtitle line, the same for every kind of weapon and armor.
5. An armor piece to show which body part it covers.
6. Quest items, keys, passwords and holotapes to stand apart from loot.
7. Components to show as resources, items worth much for their weight to show as valuable, and perk magazines to show their number in their series.
8. An item's tag to tell me which perks apply to it, so a weapon tagged as a rifle is one my rifle perks boost.
9. Items to fall into tag groups the way I use them, so a tag group tells me something I act on.

## Modlist author stories

As a modlist author, I want:

1. A mod's items tagged when I add it and rebuild, with no rule to write, when its items follow vanilla's conventions.
2. An item the patcher misjudges fixed by an exception that states its reason, in data, not code.
3. To see what each item got: the patch shows each item's tag, a rebuild's diff shows what changed, and a run lists the items it could not tag.
4. Every tag to have an icon in FIS, from FIS's tag set or mapped by LitR.
5. Another patcher to read an item's classification from its tag, and need nothing else from the sorter.
6. The naming order applied to every naming rule group, the ones other mods change included, and a run to name each group it cannot order.
